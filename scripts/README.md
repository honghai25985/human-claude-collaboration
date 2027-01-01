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
- For `--draft` only: a signed-in `claude`, version 2.1.248 or later ([CLI reference](https://code.claude.com/docs/en/cli-reference)).

## Assumptions

- The project directory already exists.
- You run the commands on Linux. Other systems are not tested.

## What deploy.sh does

The script copies these items into your project:

- `.claude/`: rules, the lint hook, the review agent, the document checker and the settings.
- `CLAUDE.md` and `AGENTS.md`: the project instructions that Claude reads.
- `.markdownlint.json`: the Markdown lint settings.

Files with your content are never overwritten. The script lists each file it keeps, so you can merge it by hand. It stops without copying if a folder it writes into is a symbolic link.

With `--draft`, `claude` also fills in `AGENTS.md` from your project's files. This happens only when `AGENTS.md` is missing or still the template.

> [!WARNING]
> `claude` may read any file in your project, including files that hold secrets such as `.env`. What it reads goes to the model, and the run costs tokens.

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
- Tests for the script: `test_deploy.py`. Run `python3 -m unittest discover scripts`.
