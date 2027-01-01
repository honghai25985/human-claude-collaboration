# Development workflow

Active plugins: Superpowers, Ponytail, CodeGraph, code-review.

## One owner per phase
| Phase | Owner | Rule |
|---|---|---|
| Impact | CodeGraph | Before editing, run `codegraph_explore` on every symbol you will change, or search for its callers when CodeGraph is not installed. State callers and blast radius. |
| Design | Superpowers brainstorming | Features or unclear requirements only. New designs go in docs/superpowers/specs/. Once their content is in docs/requirements.md, docs/architecture.md and docs/verification.md, those files are the single source of truth. |
| Plan | Superpowers writing-plans | Small, testable tasks. Include an explicit "Not doing" list. |
| Build | Superpowers TDD + worktree | Failing test first. Delete code written before its test. Work in an isolated worktree. |
| Restraint | Ponytail (always on) | Smallest change that meets the spec. Reuse before writing. Mark deferred shortcuts with `shortcut:` comments. |
| Task review | Superpowers code-reviewer | After each task, before the next starts. Fix blocking findings first. |
| PR review | /code-review | Once per pull request, never per task. Level `medium`; `high` for security or core modules. |

## Task sizing
- Bug fix or small change: skip brainstorming. Impact check -> failing test -> fix -> task review.
- Feature: full flow, in the order above.

## Do not
- Run `/ponytail-review` as a separate gate. Ponytail applies while writing.
- Create a second spec or plan file for the same change.
- Run `/code-review` per task.
- Skip tests to save tokens.

## Stop and ask the user when
- Requirements conflict with the spec.
- Impact analysis shows changes outside the planned scope.
- A shortcut touches safety, security or a public API.

## Documents
Vision `docs/vision.md`, requirements `docs/requirements.md`, design `docs/architecture.md` and `docs/adr/`, verification `docs/verification.md`, traceability `docs/traceability.md`.

## Subagent models
Use `haiku` for search and log triage, `sonnet` for build and review, and `opus` for architecture, plans and high-risk review.
