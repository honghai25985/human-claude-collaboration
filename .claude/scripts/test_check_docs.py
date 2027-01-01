"""Tests for check_docs.py: run with `python3 -m unittest discover .claude/scripts`.

Builds throwaway Markdown files and runs the checker as a subprocess, so the
exit status and messages are tested as a user sees them.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Final

SCRIPT: Final = Path(__file__).with_name("check_docs.py")


def stub(folder: str, name: str, body: str = "exit 0") -> None:
    """Put a fake tool in a folder, so results do not depend on what is installed.

    Args:
        folder: Existing folder for the tool.
        name: Program name.
        body: Shell commands the tool runs.
    """
    tool = Path(folder, name)
    tool.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    tool.chmod(0o755)


def run(
    files: dict[str, str], mmdc: str = "exit 0"
) -> subprocess.CompletedProcess[str]:
    """Write the files to a temporary folder and check all of them.

    Args:
        files: File name to Markdown content.
        mmdc: Shell commands of the fake diagram renderer.

    Returns:
        The finished checker process.
    """
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as bin_:
        stub(bin_, "mmdc", mmdc)
        stub(bin_, "markdownlint-cli2")
        for name, text in files.items():
            Path(folder, name).write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), *files],
            cwd=folder,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "PATH": f"{bin_}{os.pathsep}{os.environ['PATH']}"},
        )


class CheckDocsTest(unittest.TestCase):
    """Behavior of the document checker."""

    def test_valid_links_pass(self) -> None:
        """Test case: TC-001. Verifies: docs.md "Document review"."""
        a = (
            "# A\n\n## Gate 1 (Human)\n\n## Twice\n\n## Twice\n\n"
            "[x](#gate-1-human) [y](#twice-1) [z](b.md#the-code-name) "
            "[w](https://example.com/nope) `[not](missing.md)`\n"
        )
        done = run({"a.md": a, "b.md": "## The `code` name\n"})
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_missing_file_fails(self) -> None:
        """Test case: TC-002. Verifies: docs.md "Document review"."""
        done = run({"a.md": "# A\n\n[x](gone.md)\n"})
        self.assertEqual(done.returncode, 1)
        self.assertIn("a.md:3: missing file: gone.md", done.stdout)

    def test_missing_anchor_fails(self) -> None:
        """Test case: TC-003. Verifies: docs.md "Document review"."""
        done = run({"a.md": "# A\n\n[x](#nowhere)\n"})
        self.assertEqual(done.returncode, 1)
        self.assertIn("a.md:3: missing anchor: #nowhere", done.stdout)

    def test_fenced_text_is_ignored(self) -> None:
        """Test case: TC-004. Verifies: docs.md "Document review"."""
        a = "# A\n\n````md\n```\n[x](gone.md)\n## Hidden\n````\n\n[y](#hidden)\n"
        done = run({"a.md": a})
        self.assertNotIn("gone.md", done.stdout)
        self.assertIn("missing anchor: #hidden", done.stdout)

    def test_broken_diagram_fails(self) -> None:
        """Test case: TC-005. Verifies: docs.md "Document review"."""
        renderer = "echo bad syntax >&2; exit 1"
        done = run({"a.md": "# A\n\n```mermaid\nnope\n```\n"}, renderer)
        self.assertEqual(done.returncode, 1)
        self.assertIn("a.md:3: diagram does not render: bad syntax", done.stdout)

    def test_list_fence_and_inline_backticks_hide_nothing(self) -> None:
        """Test case: TC-006. Verifies: docs.md "Document review"."""
        a = "# A\n\n- ```text\n  x\n  ```\n\n```a ` inline```\n\n[x](gone.md)\n"
        done = run({"a.md": a})
        self.assertIn("missing file: gone.md", done.stdout)

    def test_encoded_query_and_root_links_pass(self) -> None:
        """Test case: TC-007. Verifies: docs.md "Document review"."""
        a = "[x](b%20c.md) [y](/b%20c.md) [z](b%20c.md?plain=1)\n"
        done = run({"a.md": a, "b c.md": "# B\n"})
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_unreadable_argument_is_reported(self) -> None:
        """Test case: TC-008. Verifies: docs.md "Document review"."""
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run(
                [sys.executable, str(SCRIPT), "gone.md"],
                cwd=folder,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertIn("gone.md: no such file", done.stdout)
        self.assertEqual(done.stderr, "")

    def test_repository_run_covers_all_files(self) -> None:
        """Test case: TC-009. Verifies: docs.md "Document review"."""
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["git", "init", "-q", folder], check=True)
            Path(folder, "é.md").write_text("[x](gone.md)\n", encoding="utf-8")
            Path(folder, "sub").mkdir()
            done = subprocess.run(
                [sys.executable, str(SCRIPT)],
                cwd=Path(folder, "sub"),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertIn("é.md:1: missing file: gone.md", done.stdout)

    def test_root_link_from_subfolder_passes(self) -> None:
        """Test case: TC-010. Verifies: docs.md "Document review"."""
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["git", "init", "-q", folder], check=True)
            Path(folder, "root.md").write_text("# R\n", encoding="utf-8")
            Path(folder, "sub").mkdir()
            Path(folder, "sub", "s.md").write_text("[x](/root.md)\n", encoding="utf-8")
            done = subprocess.run(
                [sys.executable, str(SCRIPT), "s.md"],
                cwd=Path(folder, "sub"),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotIn("missing file", done.stdout)

    def test_encoded_anchor_passes(self) -> None:
        """Test case: TC-011. Verifies: docs.md "Document review"."""
        done = run({"a.md": "## Café\n\n[x](#caf%C3%A9)\n"})
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_unclosed_diagram_is_rendered(self) -> None:
        """Test case: TC-012. Verifies: docs.md "Document review"."""
        done = run({"a.md": "```mermaid\nnope\n"}, "exit 1")
        self.assertIn("a.md:1: diagram does not render", done.stdout)


if __name__ == "__main__":
    unittest.main()
