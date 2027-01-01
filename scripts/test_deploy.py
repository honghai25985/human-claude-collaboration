"""Tests for deploy.sh: run with `python3 -m unittest discover scripts`.

Deploys into throwaway folders with a fake `claude`, so no model is called.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Final

SCRIPT: Final = Path(__file__).with_name("deploy.sh")


class DeployTest(unittest.TestCase):
    """Behavior of the deploy script."""

    def setUp(self) -> None:
        """Create an empty target project and a folder for the fake tool."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.target = Path(folder.name, "project")
        self.bin = Path(folder.name, "bin")
        self.target.mkdir()
        self.bin.mkdir()
        self.fake_claude("exit 9")

    def fake_claude(self, body: str) -> None:
        """Replace `claude` with a shell script.

        Args:
            body: Shell commands the fake runs.
        """
        tool = self.bin / "claude"
        tool.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        tool.chmod(0o755)

    def deploy(
        self, *args: str, cwd: Path | None = None, **extra: str
    ) -> subprocess.CompletedProcess[str]:
        """Run the script.

        Args:
            *args: Command line arguments.
            cwd: Folder to run in.
            **extra: Additional environment variables.

        Returns:
            The finished process.
        """
        path = f"{self.bin}{os.pathsep}{os.environ['PATH']}"
        return subprocess.run(
            [str(SCRIPT), *args],
            capture_output=True,
            text=True,
            check=False,
            cwd=cwd,
            env={**os.environ, "PATH": path, **extra},
        )

    def test_copies_the_bundle(self) -> None:
        """Test case: TC-101. Verifies: README "Phase 0"."""
        done = self.deploy(str(self.target))
        self.assertEqual(done.returncode, 0, done.stderr)
        for name in (".claude/rules/git.md", "CLAUDE.md", "AGENTS.md"):
            self.assertTrue((self.target / name).is_file(), name)
        hook = self.target / ".claude/hooks/lint-changed.sh"
        self.assertTrue(os.access(hook, os.X_OK))
        self.assertFalse((self.target / "README.md").exists())

    def test_keeps_existing_files(self) -> None:
        """Test case: TC-102. Verifies: README "Phase 0"."""
        (self.target / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
        done = self.deploy(str(self.target))
        self.assertEqual((self.target / "CLAUDE.md").read_text("utf-8"), "mine\n")
        self.assertIn("kept existing CLAUDE.md", done.stdout)

    def test_bad_target_fails(self) -> None:
        """Test case: TC-103. Verifies: README "Phase 0"."""
        for args in ([], [str(self.target / "gone")], [str(SCRIPT.parent.parent)]):
            self.assertNotEqual(self.deploy(*args).returncode, 0, args)

    def test_draft_writes_agents_file(self) -> None:
        """Test case: TC-104. Verifies: README "Phase 0"."""
        self.fake_claude("pwd >cwd.txt; echo '# Project: demo'")
        done = self.deploy("--draft", str(self.target))
        self.assertEqual(done.returncode, 0, done.stderr)
        text = (self.target / "AGENTS.md").read_text("utf-8")
        self.assertEqual(text, "# Project: demo\n")
        self.assertTrue((self.target / "cwd.txt").is_file())

    def test_failed_draft_keeps_the_template(self) -> None:
        """Test case: TC-105. Verifies: README "Phase 0"."""
        template = (SCRIPT.parent.parent / "AGENTS.md").read_text("utf-8")
        for body in ("echo boom; exit 1", "echo 'I cannot do that'"):
            self.fake_claude(body)
            (self.target / "AGENTS.md").unlink(missing_ok=True)
            done = self.deploy("--draft", str(self.target))
            self.assertNotEqual(done.returncode, 0, body)
            self.assertEqual((self.target / "AGENTS.md").read_text("utf-8"), template)

    def test_draft_never_replaces_an_agents_file(self) -> None:
        """Test case: TC-106. Verifies: README "Phase 0"."""
        (self.target / "AGENTS.md").write_text("mine\n", encoding="utf-8")
        self.fake_claude("echo '# Project: demo'")
        self.assertEqual(self.deploy("--draft", str(self.target)).returncode, 0)
        self.assertEqual((self.target / "AGENTS.md").read_text("utf-8"), "mine\n")

    def test_draft_ignores_the_project_settings(self) -> None:
        """Test case: TC-107. Verifies: README "Phase 0"."""
        self.fake_claude('echo "$@" >args.txt; echo "# Project: demo"')
        self.assertEqual(self.deploy("--draft", str(self.target)).returncode, 0)
        flags = (self.target / "args.txt").read_text("utf-8")
        for flag in ("--restricted", "--strict-mcp-config", "--safe-mode"):
            self.assertIn(flag, flags)

    def test_relative_target_ignores_cdpath(self) -> None:
        """Test case: TC-108. Verifies: README "Phase 0"."""
        parent = self.target.parent
        Path(parent, "other", "project").mkdir(parents=True)
        done = self.deploy("project", cwd=parent, CDPATH=str(parent / "other"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.target / "CLAUDE.md").is_file())

    def test_linked_folder_is_not_written_through(self) -> None:
        """Test case: TC-109. Verifies: README "Phase 0"."""
        outside = self.target.parent / "outside"
        outside.mkdir()
        (self.target / ".claude").symlink_to(outside)
        done = self.deploy(str(self.target))
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertFalse((self.target / "CLAUDE.md").exists())

    def test_draft_can_be_retried(self) -> None:
        """Test case: TC-110. Verifies: README "Phase 0"."""
        self.fake_claude("exit 1")
        self.assertNotEqual(self.deploy("--draft", str(self.target)).returncode, 0)
        self.fake_claude("echo '# Project: demo'")
        self.assertEqual(self.deploy("--draft", str(self.target)).returncode, 0)
        text = (self.target / "AGENTS.md").read_text("utf-8")
        self.assertEqual(text, "# Project: demo\n")

    def test_temporary_copy_overwrites_nothing(self) -> None:
        """Test case: TC-111. Verifies: README "Phase 0"."""
        victim = self.target.parent / "victim"
        victim.write_text("keep\n", encoding="utf-8")
        (self.target / "CLAUDE.md.deploy-tmp").symlink_to(victim)
        mine = self.target / "AGENTS.md.deploy-tmp"
        mine.write_text("mine\n", encoding="utf-8")
        self.assertEqual(self.deploy(str(self.target)).returncode, 0)
        self.assertEqual(victim.read_text("utf-8"), "keep\n")
        self.assertEqual(mine.read_text("utf-8"), "mine\n")
        self.assertFalse((self.target / "CLAUDE.md").is_symlink())

    def test_help_explains_the_options(self) -> None:
        """Test case: TC-112. Verifies: README "Phase 0"."""
        for flag in ("-h", "--help"):
            done = self.deploy(flag)
            self.assertEqual(done.returncode, 0, done.stderr)
            for word in ("Usage:", "--draft", "--help", "never overwritten"):
                self.assertIn(word, done.stdout)

    def test_unknown_option_points_to_help(self) -> None:
        """Test case: TC-113. Verifies: README "Phase 0"."""
        done = self.deploy("--force", str(self.target))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("unknown option: --force", done.stderr)
        self.assertIn("--help", done.stderr)
        self.assertFalse((self.target / "CLAUDE.md").exists())


if __name__ == "__main__":
    unittest.main()
