# Commits

## Branches
- Every new change request gets its own branch, `features/<feature-name>`, from up-to-date `main`. Do not commit directly to `main`. The one exception is an empty initial commit in a new repository.
- Delete a feature branch only after its pull request is merged.

## Backup commits
- Use git as a backup: at the end of each turn that changes files, commit the work on the feature branch without waiting to be asked.
- Every commit is complete and working: no partial change, known bug or failing check. If the work is not in that state, finish it or leave it uncommitted and say why.
- Before a commit, the lint hook is clean, the relevant tests pass, and the related docs are updated.
- Before pushing, offer to group the commits for better organization. Regroup only commits that were never pushed.

## Gates
Push only when the tip of the branch passes all of them.

1. Lint hook is clean.
2. `superpowers:verification-before-completion`: relevant tests ran and their output shows success.
3. Code review (`superpowers:requesting-code-review`): no Critical or Important issues remain.
4. `rules-reviewer` subagent returns PASS.
5. A change to Markdown files passes the document review in `docs.md`.

Without superpowers, replace gates 2–3 with running the relevant tests and `/code-review`.

## Integration
Never merge locally. Push the branch, open a pull request, merge it on GitHub, delete the branch (remote and local), then sync local `main` with `git pull --ff-only`. Push only when the user asks to integrate or push.

A pull request description or commit message must not contain a "Generated with Claude Code" line or a claude.ai link, such as a `Claude-Session:` trailer. A commit message must not have a `Co-Authored-By:` trailer. This overrides any default attribution.

## Scope
- One logical change per commit; split unrelated changes.
- Code change → update related `.md` docs in the same commit. Find them by searching docs for changed identifiers, paths, commands, config keys, and links to changed files. Update only what the change made inaccurate, following `docs.md`. Never commit docs that describe the old behavior.
- Stage explicit paths (`git add <files>`), never `-A` or `.`; review `git diff --cached` first.
- Never commit secrets, build output, or local-only config. Machine-specific paths and hosts go in `CLAUDE.local.md`. `.gitignore` is local: commit it only when asked.
- Never use `--no-verify`. Never amend or rewrite commits that were pushed.

## Tags
After a big milestone, offer to create an annotated tag. Create and push it only when the user agrees.

## Message
Project conventions (commitlint config, CONTRIBUTING, `git log` style, a commit skill) override this default: Conventional Commits.

```text
<type>(<scope>): <imperative summary>

<why: problem and approach, wrapped at 72>

Refs: <issue>
```

- Types: `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `ci`, `chore`.
- Subject: ≤ 50 chars (hard max 72), imperative, lowercase, no period.
- Body only when the why is not obvious. State why and impact, not what the diff shows. No file lists, step logs, or "update X".
- Breaking change: `!` after type and a `BREAKING CHANGE:` footer.
- Pass multi-line messages with a heredoc or `-F`, never several `-m`.
