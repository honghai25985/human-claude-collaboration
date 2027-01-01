"""Tests for lint-changed.sh: the PHP and Ruby branches, with fake tools.

Not covered: the real linters and the branches for other languages.
Dependencies: bash and python3. Run from the repository root:
``python3 -m unittest discover .claude/hooks``.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Final

HOOK: Final = Path(__file__).with_name("lint-changed.sh")
# Real programs the hook itself needs; everything else on PATH is a fake.
HOST_TOOLS: Final = ("bash", "dirname", "grep")
# Exit code the hook uses to send findings back to Claude.
EXIT_FEEDBACK: Final = 2


class LintHookTest(unittest.TestCase):
    """Runs the hook in a throwaway project."""

    def setUp(self) -> None:
        """Create a project with a PATH that holds only the host tools."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "path").mkdir()
        for name in HOST_TOOLS:
            found = shutil.which(name)
            assert found, name
            (self.root / "path" / name).symlink_to(found)
        (self.root / "path" / "python3").symlink_to(sys.executable)

    def fake(self, path: str, body: str = 'echo "$0 $*"; exit 1') -> None:
        """Write an executable shell script at ``path`` inside the project."""
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"#!/bin/sh\n{body}\n")
        target.chmod(0o755)

    def run_hook(self, name: str) -> "subprocess.CompletedProcess[str]":
        """Create the file ``name`` and run the hook as if it was just edited."""
        file = self.root / name
        file.touch()
        return subprocess.run(
            ["bash", str(HOOK)],
            input=json.dumps({"tool_input": {"file_path": str(file)}}),
            env={"PATH": f"{self.root}/path", "CLAUDE_PROJECT_DIR": os.fspath(self.root)},
            capture_output=True,
            text=True,
            check=False,
        )

    def assert_clean(self, name: str) -> None:
        """Assert that the hook passes or skips ``name``."""
        result = self.run_hook(name)
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def assert_finding(self, name: str, text: str) -> None:
        """Assert that the hook reports ``text`` for ``name``."""
        result = self.run_hook(name)
        self.assertEqual(result.returncode, EXIT_FEEDBACK, result.stderr)
        self.assertIn(text, result.stderr)

    def test_php_syntax_error_is_shown(self) -> None:
        """Test case: TC-201."""
        self.fake("path/php", 'echo "Parse error"; exit 255')
        self.assert_finding("a.php", "Parse error")

    def test_phpstan_findings_are_shown(self) -> None:
        """Test case: TC-202."""
        self.fake("path/php", "exit 0")
        self.fake("vendor/bin/phpstan")
        self.assert_finding("a.php", "phpstan analyse")

    def test_phpstan_needs_php(self) -> None:
        """Test case: TC-203. PHP may live only in a container."""
        self.fake("vendor/bin/phpstan", "exit 127")
        self.assert_clean("a.php")

    def test_phpstan_excluded_file_is_clean(self) -> None:
        """Test case: TC-204."""
        self.fake("path/php", "exit 0")
        self.fake("vendor/bin/phpstan", 'echo "[ERROR] No files found to analyse."; exit 1')
        self.assert_clean("a.php")

    def test_rubocop_without_project_setup_is_skipped(self) -> None:
        """Test case: TC-205."""
        self.fake("path/rubocop")
        self.assert_clean("a.rb")

    def test_rubocop_with_project_config(self) -> None:
        """Test case: TC-206."""
        self.fake("path/rubocop", '[ "$1" = --version ] && exit 0; echo "global $*"; exit 1')
        (self.root / ".rubocop.yml").touch()
        self.assert_finding("a.rb", "global --force-exclusion")

    def test_bundled_rubocop_wins_over_global(self) -> None:
        """Test case: TC-207."""
        self.fake("path/rubocop", "echo global; exit 1")
        self.fake("path/bundle", '[ "$3" = --version ] && exit 0; echo "bundle $*"; exit 1')
        (self.root / ".rubocop.yml").touch()
        (self.root / "Gemfile.lock").write_text("DEPENDENCIES\n  rubocop (~> 1.0)\n")
        self.assert_finding("a.rb", "bundle exec rubocop --force-exclusion")

    def test_rubocop_plugin_dependency_uses_bundle(self) -> None:
        """Test case: TC-211. A Gemfile may list only a plugin."""
        self.fake("path/bundle", '[ "$3" = --version ] && exit 0; echo "bundle $*"; exit 1')
        (self.root / "Gemfile.lock").write_text("DEPENDENCIES\n  rubocop-rails\n")
        self.assert_finding("a.rb", "bundle exec rubocop")

    def test_indirect_rubocop_dependency_is_ignored(self) -> None:
        """Test case: TC-208. ``standard`` depends on rubocop itself."""
        self.fake("path/bundle")
        (self.root / "Gemfile.lock").write_text("    rubocop (1.0)\n      rubocop (1.0)\n")
        self.assert_clean("a.rb")

    def test_binstub_is_used(self) -> None:
        """Test case: TC-209."""
        self.fake("bin/rubocop", '[ "$1" = --version ] && exit 0; echo binstub; exit 1')
        self.assert_finding("a.rb", "binstub")

    def test_rubocop_that_cannot_run_is_skipped(self) -> None:
        """Test case: TC-210. A shim without the gem, or gems not installed."""
        self.fake("bin/rubocop", "exit 127")
        self.assert_clean("a.rb")


if __name__ == "__main__":
    unittest.main()
