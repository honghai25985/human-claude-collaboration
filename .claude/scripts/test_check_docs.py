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


def run(files: dict[str, str], path: str = "") -> subprocess.CompletedProcess[str]:
    """Write the files to a temporary folder and check all of them.

    Args:
        files: File name to Markdown content.
        path: Folder searched for tools before the normal `PATH`.

    Returns:
        The finished checker process.
    """
    with tempfile.TemporaryDirectory() as folder:
        for name, text in files.items():
            Path(folder, name).write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), *files],
            cwd=folder,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "PATH": f"{path}{os.pathsep}{os.environ['PATH']}"},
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
        with tempfile.TemporaryDirectory() as tools:
            stub = Path(tools, "mmdc")
            stub.write_text(
                "#!/bin/sh\necho bad syntax >&2\nexit 1\n", encoding="utf-8"
            )
            stub.chmod(0o755)
            done = run({"a.md": "# A\n\n```mermaid\nnope\n```\n"}, tools)
        self.assertEqual(done.returncode, 1)
        self.assertIn("a.md:3: diagram does not render: bad syntax", done.stdout)


if __name__ == "__main__":
    unittest.main()
