#!/usr/bin/env python3
"""Check Markdown files: relative links, anchors, Mermaid blocks and lint.

Usage: check_docs.py [FILE...]   (default: every Markdown file git does not ignore)

Satisfies: docs.md "Document review".
Does not check that a document is correct; the review does that.
Uses `mmdc` and `markdownlint-cli2` when installed and reports SKIPPED otherwise.
Exit status: 0 no problem found, 1 problems found.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Final
from urllib.parse import unquote

# A fence may open on a list marker line; backticks later on the line make it inline.
FENCE: Final = re.compile(
    r"^\s*(?:(?:[-*+]|\d+\.)\s+)?(`{3,}(?=[^`]*$)|~{3,})\s*([\w-]*)"
)
# shortcut(#7): inline links only, add reference-style links when a document uses them
LINK: Final = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
CODE_SPAN: Final = re.compile(r"`[^`]*`")
# Per tool run: a headless browser can take tens of seconds to start.
TOOL_TIMEOUT_S: Final = 120


def split(text: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Separate prose lines from Mermaid blocks; other fenced text is dropped.

    Args:
        text: Markdown source.

    Returns:
        Prose lines and Mermaid block bodies, each with its 1-based line number.
    """
    prose: list[tuple[int, str]] = []
    mermaid: list[tuple[int, str]] = []
    fence, language, start = "", "", 0
    body: list[str] = []
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if not fence:
            if match:
                fence, language, start, body = match[1], match[2], number, []
            else:
                prose.append((number, line))
        elif line.strip().startswith(fence) and not line.strip().strip(fence[0]):
            if language == "mermaid":
                mermaid.append((start, "\n".join(body)))
            fence = ""
        else:
            body.append(line)
    if fence and language == "mermaid":  # an unclosed block runs to the end
        mermaid.append((start, "\n".join(body)))
    return prose, mermaid


def anchors(path: Path) -> set[str]:
    """Return the GitHub anchors of a Markdown file's headings.

    Follows "Section links" in GitHub's "Basic writing and formatting syntax"
    documentation; not verified against GitHub's renderer.

    Args:
        path: Existing Markdown file.

    Returns:
        Anchor names without `#`; repeated headings get `-1`, `-2`, ...
    """
    seen: dict[str, int] = {}
    found: set[str] = set()
    for _, line in split(path.read_text(encoding="utf-8"))[0]:
        if not re.match(r"#{1,6} ", line):
            continue
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line.lstrip("#").strip())
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        found.add(f"{slug}-{count}" if count else slug)
    return found


def repository_root() -> Path:
    """Return the top folder of the git repository, or the current folder outside one.

    Returns:
        Folder that a link with a leading slash starts from.
    """
    command = ["git", "rev-parse", "--show-toplevel"]
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    return Path(done.stdout.rstrip("\n")) if done.returncode == 0 else Path()


def link_problems(path: Path) -> Iterator[str]:
    """Yield one message for each relative link that leads nowhere.

    Args:
        path: Existing Markdown file.

    Yields:
        `file:line: problem` text.
    """
    for number, line in split(path.read_text(encoding="utf-8"))[0]:
        for target in LINK.findall(CODE_SPAN.sub("", line)):
            if re.match(r"[a-z][a-z0-9+.-]*:", target, re.IGNORECASE):
                continue  # external link: not checked
            name, _, anchor = target.partition("#")
            file = unquote(name.partition("?")[0])
            base = repository_root() if file.startswith("/") else path.parent
            other = base / file.lstrip("/") if file else path
            if not other.exists():
                yield f"{path}:{number}: missing file: {name}"
            elif (
                anchor
                and other.suffix == ".md"
                and unquote(anchor) not in anchors(other)
            ):
                yield f"{path}:{number}: missing anchor: {target}"


def tool_output(command: list[str]) -> str:
    """Run an external checker.

    Args:
        command: Program and arguments.

    Returns:
        Its combined output if it failed, else an empty string.

    Raises:
        subprocess.TimeoutExpired: The tool ran longer than `TOOL_TIMEOUT_S`.
    """
    done = subprocess.run(
        command, capture_output=True, text=True, check=False, timeout=TOOL_TIMEOUT_S
    )
    if not done.returncode:
        return ""
    return (done.stdout + done.stderr).strip() or f"exit status {done.returncode}"


def mermaid_problems(path: Path, renderer: str) -> Iterator[str]:
    """Yield one message for each Mermaid block that does not render.

    Args:
        path: Existing Markdown file.
        renderer: Path of the `mmdc` program.

    Yields:
        `file:line: problem` text.
    """
    for number, body in split(path.read_text(encoding="utf-8"))[1]:
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "diagram.mmd")
            source.write_text(body, encoding="utf-8")
            target = str(Path(folder, "diagram.svg"))
            error = tool_output([renderer, "-i", str(source), "-o", target])
        if error:
            yield f"{path}:{number}: diagram does not render: {error}"


def markdown_files() -> list[Path]:
    """Return the Markdown files in the current repository that git does not ignore.

    Returns:
        Paths relative to the current folder.

    Raises:
        subprocess.CalledProcessError: The folder is not a git repository.
    """
    command = ["git", "ls-files", "-zco", "--exclude-standard", "*.md"]
    done = subprocess.run(command, capture_output=True, text=True, check=True)
    return [Path(name) for name in done.stdout.split("\0") if Path(name).is_file()]


def main(names: list[str]) -> int:
    """Check the named files, or all of them, and print the result.

    Args:
        names: Markdown file paths; empty means every file git does not ignore.

    Returns:
        Process exit status.
    """
    if not names:
        os.chdir(repository_root())
    wanted = [Path(name) for name in names] or markdown_files()
    files = [path for path in wanted if path.is_file()]
    problems = [f"{path}: no such file" for path in wanted if path not in files]
    problems += [problem for path in files for problem in link_problems(path)]
    renderer = shutil.which("mmdc")
    if renderer:
        for path in files:
            problems += mermaid_problems(path, renderer)
    else:
        print("SKIPPED diagrams: mmdc is not installed")
    linter = shutil.which("markdownlint-cli2")
    if linter and files:
        error = tool_output([linter, *map(str, files)])
        problems += [error] if error else []
    elif not linter:
        print("SKIPPED lint: markdownlint-cli2 is not installed")
    for problem in problems:
        print(problem)
    print(f"{len(files)} file(s) checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
