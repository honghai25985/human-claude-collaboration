# Scripts

`deploy.sh` adds this collaboration bundle to one of your own projects. It saves you from copying the files by hand, and it protects the content your project already has. This page is for anyone who adopts the bundle.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Assumptions](#assumptions)
- [What deploy.sh does](#what-deploysh-does)
- [How to run it](#how-to-run-it)
- [Before you run it again](#before-you-run-it-again)
- [Related documents](#related-documents)

## Prerequisites

- A git clone of this repository. The script copies only the files that git tracks.
- `bash` and `git`.
- For `--draft` only: the Claude Code command-line tool (`claude`), signed in, version 2.1.248 or later ([command-line reference](https://code.claude.com/docs/en/cli-reference)).
  - The draft run ignores your settings files, so sign-in configured only there does not apply.

## Assumptions

- The project directory already exists.
- You run the commands on Linux. Other systems are not tested; see [issue #1](https://github.com/honghai25985/human-claude-collaboration/issues/1).
- The rules in the bundle expect a git repository on GitHub and a signed-in GitHub command-line tool (`gh`). See the [guide's assumptions](../README.md#assumptions).

## What deploy.sh does

The script copies these items into your project:

- `.claude/`: rules, the lint hook, the review agent, the document checker and the settings.
- `CLAUDE.md` and `AGENTS.md`: the project instructions that Claude reads.
- `.markdownlint.json`: the Markdown lint settings.

Files with your content are never overwritten. The script lists each file it keeps, so you can merge it by hand. It stops without copying if a folder it writes into is a symbolic link.

Merge the kept files, or the bundle stays incomplete:

- In a kept `CLAUDE.md`, add the line `@AGENTS.md`.
- In a kept `.claude/settings.json`, add the `hooks`, `attribution`, `extraKnownMarketplaces` and `enabledPlugins` entries from [this repository's settings](../.claude/settings.json).
- Compare any other kept file with the copy in this repository.

With `--draft`, `claude` also fills in `AGENTS.md` from your project's files. This happens only when `AGENTS.md` is missing or still the template.

> [!WARNING]
> `claude` may read any file in your project, including files that hold secrets such as `.env`. What it reads goes to the model, and the run costs tokens. If it must not read them, run without `--draft`.

## How to run it

Run these commands from the root of this repository. Replace `<project>` with the path of your project.

```bash
scripts/deploy.sh --help             # show the options
scripts/deploy.sh <project>          # copy the bundle
scripts/deploy.sh --draft <project>  # copy, then draft AGENTS.md
```

The script ends by printing your next steps. Check every line of a drafted `AGENTS.md` before you commit it.

If the draft fails, the `AGENTS.md` template stays in place. Fix the reported problem and run the same command again.

## Before you run it again

A second run restores bundle files that you deleted. Use `--draft` before you delete the rules you do not need.

## Related documents

- [Project setup in the guide](../README.md#phase-0-project-setup-human-primary)
- [Plugin installation](../README.md#prerequisites): install the plugins that the settings enable.
- Tests for the script: `test_deploy.py`. From the repository root, run `python3 -m unittest discover scripts`.
