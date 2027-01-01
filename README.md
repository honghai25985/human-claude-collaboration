# AI-Human Workflow for Building Large Software with Claude Code

This guide defines how a human lead and Claude Code build a large system from scratch, from ideation to deployment. For each phase it names who does what, which tools run, what file is produced, and which quality gate must pass.

> [!NOTE]
> It aims to keep token cost low while keeping a human accountable for every decision that matters.

The guide uses three short forms: continuous integration (CI), pull request (PR) and architecture decision record (ADR).

## Table of Contents

- [Principles](#principles)
- [Skills and workflow](#skills-and-workflow)
- [Phases](#phases)
  - [Phase 0: Project setup (Human primary)](#phase-0-project-setup-human-primary)
  - [Phase 1: Ideation (Human primary)](#phase-1-ideation-human-primary)
  - [Phase 2: Requirements (AI primary)](#phase-2-requirements-ai-primary)
  - [Phase 3: Architecture (Human primary)](#phase-3-architecture-human-primary)
  - [Phase 4: Planning (AI primary)](#phase-4-planning-ai-primary)
  - [Phase 5: Implementation (AI primary)](#phase-5-implementation-ai-primary)
  - [Phase 6: Testing (AI primary)](#phase-6-testing-ai-primary)
  - [Phase 7: Review (Human primary)](#phase-7-review-human-primary)
  - [Phase 8: Deployment (Human primary)](#phase-8-deployment-human-primary)
- [Traceability: Requirement, Design, Implementation, Test](#traceability-requirement-design-implementation-test)
- [Claude memory model: what is loaded, when, and what it costs](#claude-memory-model-what-is-loaded-when-and-what-it-costs)
- [Coding rules bundle](#coding-rules-bundle)
- [AI model selection strategy](#ai-model-selection-strategy)
- [Subagent catalog](#subagent-catalog)
- [Token-saving tips](#token-saving-tips)
- [Rule conflicts and how to resolve them](#rule-conflicts-and-how-to-resolve-them)

## Principles

| Principle | Description |
|---|---|
| AI proposes, Human decides | The human approves every artifact that fixes direction. |
| Files carry state, not Chat | Each phase ends in a committed file. |
| Cheapest sufficient tool first | Let tools do what is predictable. |
| Smallest change that fully works | Ponytail governs scope, and the rules govern form. |
| Evidence before claims | Nothing is "done" until a command proves it (`superpowers:verification-before-completion`). |
| Isolate noise | Searches, log reading, and reviews run in subagents so only a short result returns to the main context. |
| Right model for the risk | See [AI model selection strategy](#ai-model-selection-strategy). |

In practice:

- The human approves the vision, requirements, architecture, plan, merge and release.
- The next phase starts in a fresh context and reads only the committed file.
- Use CodeGraph before file searches, linters before AI review, and AI review before human review.
- Spend human attention last, on what machines cannot judge.

### Levels of collaboration

| Level | Meaning |
|-------|---------|
| **AI-led** | AI does most of the work, and the human approves at the gate |
| **Shared** | AI drafts, and the human reads and decides on the content |
| **Human-required** | The human does it, and AI only prepares input |

> [!NOTE]
> In sequence diagrams, columns are actors and arrows are pieces of work.
> An arrow from Human to Human is work only a person can do. `Gate N` marks the approval that closes a phase.
> The document review in the diagrams applies only when Markdown files changed.

## Skills and workflow

### Prerequisites

> [!NOTE]
> Some install steps and token figures are not verified yet. See [the open issue](https://github.com/honghai25985/human-claude-collaboration/issues/1).

| Item | Purpose | Install guide |
|------|---------|---------------|
| Claude Code | Host CLI for everything below | <https://docs.claude.com/en/docs/claude-code/setup> |
| Superpowers plugin | Process skills (brainstorming, plans, test-driven development (TDD), debugging, review) | <https://github.com/obra/superpowers> |
| Ponytail plugin | Smallest-change discipline, `shortcut:` debt markers | <https://github.com/DietrichGebert/ponytail> |
| Code review plugin | `/code-review` correctness review | <https://github.com/anthropics/claude-plugins-official> (plugin `code-review`) |
| CodeGraph | Symbol and call-path index; `codegraph_explore` tool over the Model Context Protocol (MCP) | <https://github.com/colbymchenry/codegraph> |
| RTK | CLI proxy that shrinks command output before Claude reads it; works through a hook | <https://github.com/rtk-ai/rtk> |
| Caveman plugin (optional) | Terse reply style to save output tokens | <https://github.com/JuliusBrussee/caveman> |
| `markdownlint-cli2` and `mmdc` | Lint and diagram checks in `check_docs.py` | <https://github.com/DavidAnson/markdownlint-cli2> and <https://github.com/mermaid-js/mermaid-cli> |
| Rules bundle | `.claude/rules`, agents, lint hook, `settings.json` | This repository (see [Coding rules bundle](#coding-rules-bundle)) |

> [!TIP]
> `.claude/settings.json` enables three plugins, but each person installs them once per clone, after trusting the folder:
>
> ```bash
> claude plugin install superpowers@claude-plugins-official --scope project
> claude plugin install code-review@claude-plugins-official --scope project
> claude plugin install ponytail@ponytail --scope project
> ```

### Assumptions

- You work in a git repository on GitHub, and the GitHub CLI (`gh`) is signed in.
- The lint hook has `bash` and either `jq` or `python3`.
- `check_docs.py` needs `python3`.

### Tool roles

| Tool | Purpose | Token effect | Use it when | Phases |
|------|---------|--------------|-------------|--------|
| Superpowers | Working habits: ask, plan, test, prove | Costs | Features, planning, debugging, review | 1 to 8 |
| Ponytail | A brake on over-building | Saves output | Always on while coding | 5, periodic |
| Code review (`/code-review`) | A second reader that hunts for bugs | Costs | Once per pull request | 7 |
| CodeGraph | A map of symbols and their callers | Saves input | Before editing a symbol | 3 to 7 |
| RTK | Shortens command output | Saves input | Always on, through a hook | all |
| Caveman (optional) | Terse reply style | Saves output | Chat-heavy phases | 5 to 7 |
| Rules bundle | Standards for code, documents and commits | Costs input | Always loaded | all |
| `lint-changed.sh` hook | Lints each edited file | Near zero when clean | Runs by itself | 5 |
| Task review (`superpowers:requesting-code-review`) | A fresh reader checks the task | Costs a subagent run | After each task | 5, 7 |

What the cost buys, and what to watch:

- **Superpowers** avoids rework: wrong direction, untested code and guesswork fixes. Skip brainstorming for small tasks.
- **Ponytail** makes smaller changes. Run `ponytail-audit` and `ponytail-debt` per milestone only, because they read the whole repository.
- **Code review** runs several reviewer passes. Use the lowest level that fits the risk.
- **CodeGraph** replaces many search and read calls. The saving is largest on big repositories.
- **RTK** states a 60 to 90% saving and Caveman about 75%. These figures are not measured here, so check RTK with `rtk gain`.
- **Rules without `paths:` front matter** cost tokens every turn. Adapt them first.
- **The hook** runs outside the model, and skips linters that are not installed.

### Skill collaboration

Several plugins overlap:

- Superpowers has design, planning and review skills.
- Ponytail also limits scope.
- `/code-review` also reviews.
- CodeGraph also finds code.

Without a contract, Claude may plan twice, review the same code three times, or skip the impact check. The rule `.claude/rules/workflow.md` is that contract.

Its one idea is **one owner per job**. It states only order, cadence and stop rules, because the skills already know how to do their jobs.

| Skill or tool | It already carries (do not repeat in `workflow.md`) | `workflow.md` adds (Claude cannot know) |
|---------------|-----------------------------------------------------|----------------------------------------|
| CodeGraph | How `codegraph_explore` works | Call it before editing a symbol and state the blast radius |
| `brainstorming` | The interview method | Features only; spec goes in `docs/superpowers/specs/`; one spec per change |
| `writing-plans` | The task format | A "Not doing" list |
| `test-driven-development`, `using-git-worktrees` | Failing test first, delete untested code, isolation | Work in an isolated worktree |
| Ponytail | Smallest change, reuse first | Marker name `shortcut:`; no separate `/ponytail-review` |
| `requesting-code-review` | How to dispatch a reviewer | After each task, against `.claude/rules` |
| `/code-review` | How to review a PR | Once per PR, never per task, level `medium` or `high` |
| Subagent model policy | | Which model for which job |
| Stop-and-ask | | Triggers that need a human decision |

The diagram shows how the skills hand over work for each task type.

```mermaid
flowchart TB
  T{Task type} -- bug or small change --> I1[Impact: codegraph_explore]
  I1 --> TT1[Failing test: TDD]
  TT1 --> FX[Fix: Ponytail keeps it minimal]
  FX --> RV1[Task review: requesting-code-review]
  RV1 -- blocking findings --> FX
  RV1 -- no blockers --> HU{Human reads diff and asks to push?}
  T -- feature --> I2[Impact: codegraph_explore]
  I2 --> BS[Design: brainstorming, one spec]
  BS --> AS{Human approves spec?}
  AS -- no --> BS
  AS -- yes --> PL[Plan: writing-plans with Not doing list]
  PL --> AP{Human approves plan?}
  AP -- no --> PL
  AP -- yes --> LP[Per task: worktree, TDD, Ponytail]
  LP --> RV2[Task review: requesting-code-review]
  RV2 -- blocking findings --> LP
  RV2 -- next task --> LP
  RV2 -- all tasks done --> HU
  HU -- changes --> RW[Claude: fix, test and review again]
  RW --> HU
  HU -- push --> RR{Verification, rules-reviewer and document review pass?}
  RR -- no --> RW
  RR -- yes --> PR[Claude: push and open PR]
  PR --> CR[PR review: /code-review once]
  CR --> MG[Human review and merge]
```

Why each rule exists:

| Rule | Problem it prevents |
|------|---------------------|
| One owner per job | Duplicate work and conflicting instructions between plugins |
| Impact first | Editing a symbol without knowing its callers; regressions that surface in Phase 6 or 7 |
| Brainstorm only for features | Paying for an interview on a one-line fix |
| One spec, one plan | Two documents that drift apart |
| "Not doing" list | Scope creep; reviewers can point to it |
| Task review per task, `/code-review` once per PR | Review cost growing with the number of tasks |
| No separate `/ponytail-review` | A second pass over code Ponytail already kept small |
| Stop-and-ask list | The AI deciding silently on conflicts, scope growth, or safety, security, and public-API shortcuts |

Code review has two owners: Superpowers `requesting-code-review` per task and `/code-review` per PR. The `rules-reviewer` agent is a separate rules check before each push (see `git.md`).

### Lifecycle overview

The diagram shows the order of the nine phases and where work returns to an earlier one.

```mermaid
flowchart TB
  P0["0 Setup"] --> P1["1 Ideation"] --> P2["2 Requirements"]
  P2 --> P3["3 Architecture"] --> P4["4 Planning"] --> P5["5 Implementation"]
  P5 --> P6["6 Testing"] --> P7["7 Review"] --> P8["8 Deployment"]
  P6 -- defects --> P5
  P7 -- findings --> P5
  P8 -- change request --> P2
```

> [!TIP]
> Between phases run `/clear` (or start a new session) and begin the next phase by pointing Claude at the previous phase's file.

#### Phases 0 to 4: set direction

This sequence shows who does what while the direction is set. A rejected gate repeats its phase.

```mermaid
sequenceDiagram
  actor H as Human
  participant A as Claude and subagents

  Note over H,A: Phase 0 Setup - Human primary
  H->>H: copy rules, install linters, init CodeGraph
  H->>A: draft AGENTS.md from repo facts
  A-->>H: AGENTS.md draft
  H->>H: adapt rules to project, wire CI
  Note over H,A: Gate 0 - Human

  Note over H,A: Phase 1 Ideation - Human primary
  H->>A: problem, users, success measure in own words
  A->>H: interview questions, one at a time
  H->>A: answers
  A->>A: prior-art research in subagent
  A-->>H: docs/vision.md draft
  H->>A: edit, set non-goals, approve
  Note over H,A: Gate 1 - Human

  Note over H,A: Phase 2 Requirements - AI primary
  H->>A: write requirements from the vision
  A->>A: draft REQ IDs with acceptance checks
  A->>A: fresh-context challenger subagent finds gaps
  A-->>H: requirements.md plus open points
  H->>A: set priorities, cut scope, sign off
  Note over H,A: Gate 2 - Human

  Note over H,A: Phase 3 Architecture - Human primary
  H->>A: constraints, ask for 2 or 3 candidates
  A->>A: parallel Plan subagents
  A-->>H: comparison table with risk and cost
  H->>A: chosen option and reason
  A-->>H: architecture.md and ADRs citing REQ IDs
  H->>A: approve, accept risks
  Note over H,A: Gate 3 - Human

  Note over H,A: Phase 4 Planning - AI primary
  H->>A: write the task plan
  A-->>H: plan with tasks, REQ IDs, Not doing list
  H->>A: approve order, size, scope
  Note over H,A: Gate 4 - Human
```

#### Phases 5 to 8: build and ship

This sequence shows who does what from code to release.

```mermaid
sequenceDiagram
  actor H as Human
  participant A as Claude and subagents
  participant CI as CI

  Note over H,CI: Phase 5 Implementation - AI primary
  H->>A: implement the approved plan
  A->>A: create features/name branch and worktree
  loop each task
    A->>A: CodeGraph blast radius
    opt spec conflict, scope growth or risky shortcut
      A-->>H: stop and ask
      H->>A: decision
    end
    A->>A: failing test, smallest change, docs, hook, tests
    A->>A: commit, task review, fix blocking findings
  end
  loop until the human approves and the gates pass
    A-->>H: diff, receipt, review results
    H->>A: changes, or approval to push
    A->>A: fix and review, then verification, rules-reviewer, document review
  end
  A->>CI: push and open the pull request
  Note over H,CI: Gate 5 - Machine plus Human

  Note over H,CI: Phase 6 Testing - AI primary
  A->>A: write integration tests from acceptance checks, commit
  A->>A: task review, verification, rules-reviewer, document review
  H->>A: push
  A->>CI: push, CI runs the full suite
  loop until CI is green and no defects remain
    CI-->>A: results
    alt CI red
      A->>A: subagent triages failures, fix as in Phase 5
    else CI green
      A-->>H: coverage of must requirements
      H->>H: exploratory, hardware, UX testing
      H->>A: findings to fix, if any
    end
    opt something was fixed
      A->>A: task review, verification, rules-reviewer, document review
      H->>A: push
      A->>CI: push the fixes
    end
  end
  Note over H,CI: Gate 6 - Machine plus Human

  Note over H,CI: Phase 7 Review - Human primary
  H->>A: /code-review once for the pull request
  A-->>H: verified findings
  H->>H: review intent and architecture fit
  loop until no open findings
    H->>A: fix, decline with a reason, or file an issue
    A->>A: verify, fix, test, task review, verification, rules-reviewer, document review
    A-->>H: result
    H->>A: push
    A->>CI: push the fixes
  end
  H->>H: merge on GitHub and accept ownership
  A->>A: delete the branch, sync main
  Note over H,CI: Gate 7 - Human

  Note over H,CI: Phase 8 Deployment - Human primary
  CI->>CI: build and package from clean checkout
  A-->>H: release notes and runbook draft
  H->>H: write rollback plan
  H->>CI: deploy to staging and smoke test
  H->>H: verify behavior
  alt staging fails
    H->>A: return to Phase 5
  else staging verified
    H->>CI: approve and deploy to production
    alt production unhealthy
      H->>CI: roll back
      H->>A: return to Phase 5
    else healthy
      A-->>H: post-release summary, proposed rule updates
      H->>A: approve or reject updates
      Note over H,CI: Gate 8 - Human
    end
  end
```

> [!TIP]
> AI-led work is cheap to redo. Human-required work is expensive to undo (direction, scope, security, release). Match attention to the cost of being wrong.

#### Suggested layout of phase artifacts

```text
AGENTS.md                   project facts, committed (see memory model)
CLAUDE.md                   one line: @AGENTS.md
CLAUDE.local.md             private setup, not committed
docs/
  vision.md                 Phase 1
  requirements.md           Phase 2
  architecture.md           Phase 3
  adr/NNNN-<decision>.md    Phase 3, one per decision
  superpowers/specs/        Phase 1 to 2, written by brainstorming
  plans/<feature>.md        Phase 4
.claude/                    rules, agents, hook, settings
```

## Phases

> [!TIP]
> Name the skill in your prompt. It is the most reliable way to trigger it.

### Phase 0: Project setup (Human primary)

| Step | Level | Detail |
|------|-------|--------|
| Deploy the bundle into your repo | Human-required | `scripts/deploy.sh <repo>`, explained below |
| Merge by hand the files the script reports as kept | Human-required | Usually `.claude/settings.json` or `CLAUDE.md` |
| Create the backlog labels | Human-required | `gh label create debt` and `gh label create blocked` |
| **Adapt the rules to your project** | Human-required | Delete unused language rules, as [Coding rules bundle](#coding-rules-bundle) explains |
| Install linters the hook uses | Human-required | The hook skips missing linters silently; a missing linter means no check |
| Fill in `AGENTS.md` and write `CLAUDE.local.md` | Shared | See [AGENTS.md skeleton](#agentsmd-skeleton) |
| Run `codegraph init` after the first skeleton commit | Human-required | Re-sync as code grows |
| Configure CI for full build, tests, linters | Human-required | The hook is fast feedback; CI is the real gate |

Run the script from a clone of this repository:

```bash
scripts/deploy.sh <repo>          # copy the bundle
scripts/deploy.sh --draft <repo>  # also draft AGENTS.md with claude
scripts/deploy.sh --help          # show the options
```

- The script copies `.claude/`, `CLAUDE.md`, `AGENTS.md` and `.markdownlint.json`. It never overwrites your content.
- Running it again restores bundle files you deleted. Use `--draft` before you delete unused rules.
- The script stops if a folder it writes into is a symbolic link.
- `--draft` needs a signed-in `claude`, version 2.1.248 or later ([CLI reference](https://code.claude.com/docs/en/cli-reference)).
- It ignores your settings files, so sign-in configured only there does not apply.
- `--draft` applies only when `AGENTS.md` is missing or still the template.
- The draft sends the files that `claude` reads to the model and costs tokens. Check every line before you commit it.
- If the draft fails, the template stays in place.

> [!IMPORTANT]
> **Gate 0 (Human)**
>
> - a trivial edit fires the lint hook,
> - a task review runs,
> - (optional) CI is green on the skeleton.

### Phase 1: Ideation (Human primary)

Goal: turn a vague idea into a one-page vision.

| Step | Level | Tool |
|------|-------|------|
| State the problem, users, success measure | Human-required | none |
| Run the interview | AI-led | `superpowers:brainstorming` |
| Research prior art | AI-led | Subagent, answer under 300 words |
| Write `docs/vision.md`: problem, users, goals, non-goals, anti-goals, constraints | AI-led, human edits | |

> [!IMPORTANT]
> **Gate 1 (Human)**
>
> - vision approved and committed;
> - non-goals listed explicitly.

**Example prompts**

*Initial*

```text
Use `superpowers:brainstorming` to design [idea]. Strictly no implementation or planning yet. Interview me one question at a time - preferring multiple-choice options where helpful with pros, cons and your recommendation - until you have sufficient context to propose approaches.
```

*Middle 1*

Use when: Claude's questions wander or repeat, or you suspect it misread you.

```text
Stop. Summarize what you understood in 200 words, list your guesses separately, and ask what is wrong or missing.
```

*Middle 2*

Use when: The interview covered problem, users and success, but nothing was said about what is out of scope. Before you ask for the vision.

```text
List what we could leave out of the first version, and what would make this a failure even if it technically works. I will decide which become non-goals and anti-goals.
```

*Final*

```text
Write `docs/vision.md` from our discussion: problem, users, goals, non-goals, anti-goals, constraints. List open points as GitHub Issues, not in the document. Do prior-art research in a subagent, under 300 words.
```

### Phase 2: Requirements (AI primary)

Goal: testable requirements that later phases trace to.

| Step | Level | Detail |
|------|-------|--------|
| Draft requirements with IDs (e.g., `REQ-012`): actor, observable behavior, acceptance check | AI-led | |
| Challenge the draft in a fresh-context read-only subagent | AI-led | At most 10 findings |
| Priorities (must, should, may), scope cuts, sign-off | Human-required | |
| Record open points | AI-led | Open a GitHub Issue; never guess in text |

> [!IMPORTANT]
> **Gate 2 (Human)**
>
> - every `must` has an acceptance check;
> - no unresolved conflicts.

**Example prompts**

*Initial*

```text
Read `docs/vision.md`. Draft `docs/requirements.md`: IDs `REQ-001` and up, each with actor, observable behavior, acceptance check, proposed priority. No design.
```

*Middle 1*

Use when: The requirements are all features, with no performance, security or operability items.

```text
Add non-functional requirements (performance, security, operability), each with a measurable acceptance check. Flag any REQ you cannot test.
```

*Middle 2*

Use when: One requirement holds two behaviors, or its acceptance check needs the word "and".

```text
Split `REQ-007`: it holds two behaviors. Keep both IDs traceable and re-run the challenger on the result.
```

*Final*

```text
Spawn a fresh read-only subagent to challenge `docs/requirements.md` for ambiguity, untestable items, and conflicts. Apply the fixes I approve. Open a GitHub Issue for each unresolved item.
```

### Phase 3: Architecture (Human primary)

Goal: few, expensive-to-change decisions, written with reasons.

| Step | Level | Detail |
|------|-------|--------|
| Propose 2 or 3 candidates in parallel | AI-led | `Plan` subagents via `superpowers:dispatching-parallel-agents`; each under 400 words |
| Compare against requirements: table of risk and cost | AI-led | |
| Choose and record the reason | Human-required | |
| Write `docs/architecture.md` and one ADR per decision | AI-led, human reads all | Mermaid diagrams; patterns only for present forces |
| Throwaway spike for the riskiest assumption | Shared | Label throwaway; keeping it is a new task |

> [!IMPORTANT]
> **Gate 3 (Human)**
>
> - architecture and ADRs approved;
> - every `must` requirement has a design;
> - module boundaries named;
> - risks have owners.

> [!TIP]
> Spend the most tokens and attention here; a wrong architecture multiplies later cost.

**Example prompts**

*Initial*

```text
Read `docs/requirements.md`. Use `superpowers:dispatching-parallel-agents`: three Plan subagents, one candidate architecture each (A: [x], B: [y], C: [z]). Return a table against the `must` requirements, under 400 words each.
```

*Middle 1*

Use when: A candidate depends on something you cannot verify by reading: new technology, load, an integration.

```text
For candidate `B`, name the riskiest assumption and propose a throwaway spike to test it. Label the spike throwaway.
```

*Middle 2*

Use when: Several candidates look equal and you need one deciding factor.

```text
Compare `A` and `B` on [constraint] only. One table, no prose.
```

*Final*

```text
I choose `B` because [reason]. Write `docs/architecture.md` and one ADR per decision. Give each ADR a `Satisfies: REQ-...` line and add Mermaid diagrams.
```

### Phase 4: Planning (AI primary)

Goal: tasks small enough for one subagent to finish in a short context.

| Step | Level | Detail |
|------|-------|--------|
| Write `docs/plans/<feature>.md` with `superpowers:writing-plans` | AI-led | Each task has one commit, and the plan has a "Not doing" list |
| Mark independent tasks for parallel worktrees | AI-led | `superpowers:using-git-worktrees` |
| Approve order, size, scope | Human-required | |

Each task states its goal, files, requirement IDs, first test and done check.

> [!IMPORTANT]
> **Gate 4 (Human)**
>
> - plan approved;
> - every `must` requirement is in a task;
> - no coding before this gate.

**Example prompts**

*Initial*

```text
Use `superpowers:writing-plans` on `docs/architecture.md` and `docs/requirements.md`. Per task: goal, files, REQ IDs, first failing test, done check. Add a Not doing list. Apply `Ponytail`: no task adds unrequested scope.
```

*Middle 1*

Use when: A task touches many files, or needs more than one failing test or commit.

```text
Task `T4` is too large. Split it so each task is one commit with one failing test. Keep the REQ IDs.
```

*Middle 2*

Use when: The plan is approved and you want to run tasks in parallel to save time.

```text
Mark which tasks are independent so they can run in parallel worktrees. List shared files as conflicts.
```

*Final*

```text
Check the plan: every must REQ appears in a task, no task exceeds one commit, nothing is outside the Not doing list. List gaps only.
```

### Phase 5: Implementation (AI primary)

The diagram shows the loop for the tasks of one change.

```mermaid
flowchart TB
  S[Claude: create features/name branch and worktree] --> B[Claude: state callers and blast radius]
  B --> Q{Stop-and-ask trigger?}
  Q -- yes --> H1[Human: decide]
  H1 --> C
  Q -- no --> C[Claude: write failing test]
  C --> D[Claude: smallest change and docs]
  D --> E{Hook and tests clean?}
  E -- no --> D
  E -- yes --> CM[Claude: commit]
  CM --> G{Task review has blocking findings?}
  G -- yes --> D
  G -- no --> N{More tasks?}
  N -- yes --> B
  N -- no --> H{Human reads diff and approves push?}
  H -- changes --> D
  H -- yes --> RR{Verification, rules-reviewer and document review pass?}
  RR -- no --> D
  RR -- yes --> P[Claude: push and open PR]
```

| Step | Level | Tool |
|------|-------|------|
| Load only the task, its requirement IDs, the relevant ADR | AI-led | file reads |
| Check callers and blast radius before editing a symbol; state it | AI-led | `codegraph_explore` |
| Failing test first | AI-led | `superpowers:test-driven-development`; trivial changes need one small check (Ponytail) |
| Implement the smallest change | AI-led | Ponytail plus rules |
| Fix hook findings at once | AI-led | `.claude/hooks/lint-changed.sh` |
| Update related `.md` docs in the same change | AI-led | `.claude/rules/git.md` |
| Task review | AI-led | `superpowers:requesting-code-review`, against `.claude/rules` |
| Stop and ask on conflicts with the spec, scope growth, or shortcuts touching safety, security, public API | Human-required | `.claude/rules/workflow.md` |
| Read the diff, approve the push | Human-required | `.claude/rules/git.md`: explicit paths, offer to group commits first |

For large plans, use `superpowers:subagent-driven-development`: a builder subagent implements one task and returns a receipt (files, tests run, verdict). Failures go through `superpowers:systematic-debugging`: find the root cause before editing; do not retry the same fix.

> [!IMPORTANT]
> **Gate 5 (Machine plus Human)**
>
> - hook clean;
> - tests pass;
> - no blocking review findings, human read the diff;
> - before the push, every gate in `.claude/rules/git.md` passes.

**Example prompts**

*Initial*

```text
Implement task `T3` of `docs/plans/[feature].md`. First `codegraph_explore` the symbols you will change and state the blast radius. Then `superpowers:using-git-worktrees` and `superpowers:test-driven-development`. `Ponytail`: smallest change.
```

*Middle 1*

Use when: A test or lint error stays after one fix attempt, or the same error returns.

```text
The test fails with [error]. Use `superpowers:systematic-debugging`: find the root cause before editing. Do not retry the same fix.
```

*Middle 2*

Use when: CodeGraph shows callers or modules outside the files the plan lists.

```text
Impact is larger than the plan. Stop and tell me before editing. Do not widen scope.
```

*Middle 3*

Use when: The context is nearly full but the goal is unchanged. At a task boundary use `/clear` instead.

```text
/compact keep: goal of T3, failing test names, files changed, decisions and why, next step. Drop: dead ends.
```

*Final*

```text
Use `superpowers:verification-before-completion`: run the tests and commit with a Conventional Commit message ending in `Refs: REQ-012`. Then use `superpowers:requesting-code-review`, fix blocking findings and commit again. Do not push until I say so.
```

### Phase 6: Testing (AI primary)
 
Tests move from units to human exploration, and a failure returns to Phase 5.

```mermaid
flowchart TB
  U[Unit tests written in Phase 5] --> I[Integration and end-to-end tests from acceptance checks]
  I --> CI[CI: full suite, static analysis, security scan]
  CI -- red --> T[Claude: subagent triage of failing test, cause, file and line]
  T --> FIX[Claude: fix as in Phase 5]
  FIX -- gates pass, human asks, push --> CI
  CI -- green --> M{Every must REQ has a test?}
  M -- no --> W[Claude: write the missing test]
  W --> CI
  M -- yes --> X[Human: exploratory, hardware, UX, performance]
  X --> D{Defects?}
  D -- yes --> FIX
  D -- no --> G6[Human: pass Gate 6]
```

> [!IMPORTANT]
> Human confirms the tests check behavior, not implementation. **Never skip tests to save tokens**.

> [!IMPORTANT]
> **Gate 6 (Machine plus Human)**
>
> - CI green; 
> - every `must` requirement traced to a test; 
> - risky areas explored by a human.

**Example prompts**

*Initial*

```text
For each `must` REQ in `docs/requirements.md` find the test tagged with its ID. Write missing integration tests from the acceptance checks with `superpowers:test-driven-development`. Regenerate `docs/traceability.md`.
```

*Middle 1*

Use when: The traceability check shows a test that names a REQ but does not exercise its acceptance check.

```text
The test for `REQ-012` only mentions the ID in a comment. Rewrite it to exercise the acceptance check.
```

*Middle 2*

Use when: CI fails and the log is long; you do not want it in the main session.

```text
CI fails on [job]. Use a subagent to read the log and return cause and file:line, under 150 words.
```

*Final*

```text
Run the full suite. If anything fails, use `superpowers:systematic-debugging` and a subagent to triage: failing test, likely cause, file:line, under 200 words.
```

### Phase 7: Review (Human primary)

Review runs in layers, from the cheapest to the most costly.

```mermaid
flowchart TB
  L1[1 Lint hook: style, types, strict mode] --> L2["2 Task review after each task: over-engineering, dead code, doc rules, stale docs"]
  L2 --> PR[Claude: push and open the PR if not open, when the human asks]
  PR --> L3[3 /code-review once per PR: logic bugs, edge cases]
  L3 --> L4[4 Human review: intent, architecture fit, requirement match]
  L4 --> D{Open findings?}
  D -- yes --> FIX[Claude: verify each, then fix, decline with a reason, or file an issue]
  FIX --> RV[Claude: test and review any fix, then push when asked]
  RV --> L4
  D -- no --> MG[Human: merge on GitHub and own the change]
```

> [!TIP]
> Cheapest layer first. Use `/code-review medium`, and `high` for security or core modules.

Do not run `/code-review` per task, and do not add a separate `ponytail-review` to every PR; both duplicate layers 2 and 3. 

Use `ponytail-review` only on code you suspect is bloated. Handle feedback with `superpowers:receiving-code-review`: verify each finding in the code before fixing.

Periodic, per milestone: `ponytail-audit` for the whole repo and `ponytail-debt` to list `shortcut:` items. The human decides which debt to pay.

At the end of each milestone, resolve its open issues, or move or close them with a reason (`.claude/rules/backlog.md`).

> [!IMPORTANT]
> **Gate 7 (Human)**
>
> - findings fixed, declined with a reason, or filed as GitHub Issues;
> - the merger accepts accountability.

**Example prompts**

*Initial*

```text
Push the branch and open a pull request. Run the gates in `git.md` first.
```

Skip this prompt if the pull request is already open. Then run the review:

```text
/code-review medium
```

Type this slash command yourself, then ask: report only findings you verified in the code.

*Middle 1*

Use when: A review finding contradicts what you know about the code or the intent.

```text
Verify finding 2 in the code. If it is false, say why. Do not change code yet.
```

*Middle 2*

Use when: The PR touches security, money, concurrency or core modules, where `medium` is not enough.

```text
This diff touches security. Run `/code-review high` on [module] only.
```

*Final*

```text
Use `superpowers:receiving-code-review`. Fix findings 1 and 3. Decline 2 because `[reason]`. Rerun the tests and the task review, then regenerate `docs/traceability.md`.
```

### Phase 8: Deployment (Human primary)

A release moves from a merged pull request to production, with human approval before deployment.

```mermaid
flowchart TB
  F[Merged pull request from Phase 7] --> B[CI: build and package from clean checkout]
  B --> N[Claude: draft release notes and runbook]
  N --> W[Human: write rollback plan]
  W --> S[CI: staging deploy and smoke test]
  S --> V{Human: behavior verified?}
  V -- no --> FIX[Return to Phase 5]
  V -- yes --> P[Human approves, CI deploys to production]
  P --> H{Healthy?}
  H -- no --> RB[Human: roll back]
  RB --> FIX
  H -- yes --> PM[Claude proposes rule and doc updates, human approves]
```

> [!IMPORTANT]
> **Gate 8 (Human)** release approved, rollback ready, monitoring in place.

**Example prompts**

*Initial*

```text
Draft release notes from commits since the last tag and a runbook with rollback steps. Cite only implemented behavior. Open a GitHub Issue for each unknown.
```

*Middle 1*

Use when: Before tagging, when you doubt the release notes are complete.

```text
Check that every user-visible change since the last tag appears in the release notes with its REQ ID.
```

*Middle 2*

Use when: Before production deploy, when no tested rollback exists or a step is irreversible (for example a migration).

```text
Write the rollback steps as numbered commands with the expected result of each. Flag anything irreversible.
```

*Final*

```text
Propose updates to rules, AGENTS.md, and ADRs from what we learned. Propose only; do not apply.
```

## Traceability: Requirement, Design, Implementation, Test

Goal: for any requirement, find its design, code, and tests in one hop. For any code or test, find the requirement that justifies it. A change to a requirement shows its full impact.

### The chain

Each requirement links to design, task, code and test.

```mermaid
flowchart TB
  V[Vision goal] --> R[REQ-012 requirement with acceptance check]
  R --> D[ADR-0003 and architecture component: Satisfies REQ-012]
  D --> T[Plan task T3: Implements REQ-012, ADR-0003]
  T --> C[Code tagged Satisfies: REQ-012]
  R --> TS[Test TC-007 tagged Verifies: REQ-012]
  C --- TS
  T --> CM[Commit footer: Refs REQ-012]
  C --> M[docs/traceability.md matrix]
  TS --> M
  CM --> M
  M --> RN[Release notes cite REQ IDs]
```

### Conventions

| Artifact | ID | Where the link lives |
|----------|----|----------------------|
| Requirement | `REQ-NNN`, never reused | `docs/requirements.md`, with acceptance check and priority |
| Design | `ADR-NNNN` and named components | Each ADR has a `Satisfies: REQ-...` line |
| Task | `Tn` in the plan | Each task has `Implements: REQ-..., ADR-...` |
| Test | `TC-nnn`, never reused | The test carries `Test case: TC-nnn` and `Verifies: REQ-...` |
| Commit | `Refs:` footer (already in `git.md`) | `Refs: REQ-012` |
| Code | `Satisfies: ID` | A comment on the code that meets the requirement |

### Matrix

`docs/traceability.md` is the single index. Generate it with the project's trace command when one exists, and never edit generated output by hand. CI checks it.

| REQ | Priority | Design | Task | Test | Status |
|-----|----------|--------|------|------|--------|
| REQ-012 | must | ADR-0003 | T3 | `TC-007` | passing |

### Who checks what, and when

> [!NOTE]
> The traceability check below is a pattern, not a finished script. See [the open issue](https://github.com/honghai25985/human-claude-collaboration/issues/2).

This sequence shows who maintains and checks each link.

```mermaid
sequenceDiagram
  actor H as Human
  participant A as Claude
  participant CI as CI

  Note over H,CI: Phase 2 Requirements
  A->>A: assign REQ IDs and acceptance checks
  Note over H,CI: Phase 3 Architecture
  A->>A: add Satisfies line to each ADR
  H->>H: gate: every must REQ has a design
  Note over H,CI: Phase 4 Planning
  A->>A: add Implements line to each task
  H->>H: gate: every must REQ is in a task
  Note over H,CI: Phase 5 Implementation
  A->>A: tag code and test, cite REQ in the commit, regenerate the matrix
  A->>A: task review request asks to flag a diff with no REQ link
  Note over H,CI: Phase 6 Testing
  CI->>CI: fail if a must REQ has no test or a test cites an unknown REQ
  CI-->>A: failures to fix, if any
  H->>H: gate: matrix has no gaps
  Note over H,CI: Change request
  A->>A: CodeGraph impact from changed symbols, list affected REQ, tests, ADRs
  H->>H: decide: update the chain or reject the change
```

Example check (pattern, not run): list requirements with no test.

```bash
grep -oE 'REQ-[0-9]+' docs/requirements.md | sort -u |
  while read -r id; do grep -rqF "$id" tests/ || echo "NO TEST: $id"; done
```

> [!IMPORTANT]
> Code or tests that cite no requirement are scope creep. Remove them or write the requirement first.

Pitfalls to avoid:

- IDs renumbered after edits. Never reuse or renumber them.
- A matrix updated by hand, which drifts. Generate it and let CI verify it.
- Tests that only mention an ID. The reviewer checks that each test exercises the acceptance check.

## Claude memory model: what is loaded, when, and what it costs

Claude starts every session with no memory of the last one. Everything it knows about your project comes from files and tools loaded into its context window. Each layer loads at a different time and costs a different amount of tokens.

### Principle: write only what Claude cannot know

Claude already knows languages, frameworks, common patterns and what each installed skill does. Repeating that costs tokens on every turn and adds nothing.

Leaving out project facts also costs tokens. Claude then guesses, reads many files, tries the wrong thing or asks you.

| Write | Do not write |
|-------------------------------|-----------------------------------------------|
| Your internal concepts, terms, and architecture rules | How a language, framework, or library works |
| Your workflow: which tool owns which phase, review cadence, when to stop and ask | What a skill does, because the skill carries its own steps |
| Commands and paths specific to this repo: the venv, how to run one test, special access | Standard commands that work by default |
| Deviations from common convention, such as "no enums here" | General best practice: small functions, clear names |
| Where each kind of fact belongs in your layers | Directory listings and symbol lists, which CodeGraph finds |
| Decisions and their reasons, as a link to the ADR | The full text of the decision |
| Gotchas that cost you time before | Anything the code or tests already show clearly |

> [!TIP]
> Test for every line: **if this line were missing, would Claude guess wrong or spend tokens exploring?** If not, delete it.

### Layers

> [!NOTE]
> This behavior is not verified yet. See [the open issue](https://github.com/honghai25985/human-claude-collaboration/issues/1).

| Layer | Location | Loaded | Cost | Put here |
|-------|----------|--------|------|----------|
| User `CLAUDE.md` | `~/.claude/CLAUDE.md` | Every session, every project | Every turn | Personal habits that apply everywhere (for example `@RTK.md`) |
| Project `AGENTS.md`, imported by `CLAUDE.md` | repo root, committed | Every session in this repo | Every turn | Short list of project concepts, commands and architecture rules |
| `CLAUDE.local.md` | repo root, not committed | Every session on this machine | Every turn | Private paths, hosts, preferences |
| Rules | `.claude/rules/*.md` | Every session, or with `paths:` only for matching files | Every turn, or only when relevant | Coding standards by file type |
| Skills | plugins or `.claude/skills/` | Description every session, full text when invoked | Small always, large on use | Reusable procedures: brainstorm, plan, TDD, review |
| Agents (subagents) | `.claude/agents/*.md` | Description listed, prompt runs in a separate context | Small, and the work stays out of the main context | Isolated, noisy, or read-only jobs that return a short result |
| Hooks and `settings.json` | `.claude/settings.json` | Run by the program, not the model | Zero, unless output is sent back | Guarantees (lint after edit) and defaults such as the model |
| Project files | `docs/` | Only when read | Only when read | Specs, plans, ADRs, traceability matrix: state between phases |
| Auto memory | `~/.claude/projects/<project>/memory/` | Index (`MEMORY.md`) every session, entries when relevant | Small | Facts Claude learned about you and the project that the repo does not record |

Two facts drive the design of this workflow:

1. **Always-loaded content is paid every turn.** A 200-line `AGENTS.md` plus several large rule files cost tokens on every message.
2. **Skills and agents are cheap until used.** Put procedures in skills and noisy work in subagents, not in `AGENTS.md`.

The decision tree shows where a new piece of knowledge belongs.

```mermaid
flowchart TB
  Q[New piece of knowledge or behavior] --> K{Would Claude get it wrong without it?}
  K -- no --> X[Do not write it]
  K -- yes --> A{Must happen every time, with no exceptions?}
  A -- yes --> HK["Hook in settings.json, or settings.local.json if private"]
  A -- no --> C{Private to this machine?}
  C -- yes --> LOC[CLAUDE.local.md]
  C -- no --> D{Only for some file types?}
  D -- yes --> RU[Rule with paths front matter]
  D -- no --> B{Needed in every session?}
  B -- yes --> CM[AGENTS.md, a few lines]
  B -- no --> E{A procedure used sometimes?}
  E -- yes --> SK[Skill]
  E -- no --> F{Noisy job with a short answer?}
  F -- yes --> AG[Subagent]
  F -- no --> G{Project state or reference?}
  G -- yes --> DOC[File in docs/, linked from AGENTS.md]
  G -- no --> MEM[Auto memory: preferences and feedback]
```

How skills and agents get triggered:
- **Explicit:** name the skill in the prompt (`Use superpowers:brainstorming`) or type its slash command (`/code-review medium`). This is the most reliable way.
- **Implicit:** Claude matches your request to a skill description. It works but can miss, so the example prompts in each phase name the skills.
- **Agents:** Claude spawns them when the description matches, or when you ask.

### AGENTS.md skeleton

`CLAUDE.md` holds one line, `@AGENTS.md`, so other coding agents can share the same project file. Start from [AGENTS.md](AGENTS.md) and replace every `<placeholder>`. The workflow is a rule in [.claude/rules/workflow.md](.claude/rules/workflow.md), so do not repeat it there.

The file grows by one fact at a time, when a phase produces a fact Claude would otherwise guess. Keep it to about 60 lines.

#### What each phase adds

| Phase | Adds to `AGENTS.md` | Why Claude cannot know it before |
|-------|---------------------|----------------------------------|
| 0 Setup | The skeleton | Project name, purpose and rule deviations |
| 1 Ideation | The one-line purpose and a few domain terms | The vision exists only after the interview |
| 2 Requirements | The ID and priority convention if it differs from `REQ-NNN`, must/should/may | The requirement scheme is yours |
| 3 Architecture | `## Architecture`: layers and who may call whom | These are the main things Claude would guess |
| 4 Planning | Nothing | State belongs in files |
| 5 Implementation | `## Commands` to test, lint and build, and gotchas that cost time | The toolchain only exists once the skeleton exists |
| 6 Testing | Nothing | Test access is specific to a machine |
| 7 Review | A new rule line only when the same review finding appears twice; move it to the matching rule file if it is language-specific | Repeated findings show what Claude keeps getting wrong |
| 8 Deployment | Release and deploy commands, environment names (never secrets), rollback pointer | Release process is yours |

- In Phase 3, record the chosen language and framework, and where each kind of fact belongs.
- After Phase 3, delete rule files for languages you do not use.
- In Phase 4, add `## Sibling checkouts` only if the work spans several repositories.
- The plan lives in `docs/plans/<feature>.md`.
- In Phase 6, put test hosts and variable names in `CLAUDE.local.md`.
- Put team-wide test instructions in `docs/running-tests.md`, linked from `## Commands`.
- The rules already hold the tag convention and traceability link.

Housekeeping at every phase boundary, before `/clear`:

1. Add only the facts the phase produced that pass the test "would Claude guess wrong without this?".
2. Delete lines that are now obsolete or that the code and docs already show.
3. Check the file is still about 60 lines or fewer.

### CLAUDE.local.md: private environment setup

Claude Code loads `CLAUDE.local.md` next to `CLAUDE.md` for personal, machine-specific context. It must never be committed.

Add it to `.gitignore`:

   ```text
   CLAUDE.local.md
   ```

Verify: `git check-ignore -v CLAUDE.local.md` prints the matching rule.

Use it for:

- Local paths, hostnames, and lab or testbench names.
- Environment variables to set (names only; never paste secret values).
- Personal preferences: response style, model choice, shell quirks.
- Local tool locations (virtualenv, toolchain, compiler paths).

Template:

````markdown
# Local setup (not committed)

## Environment
- Python: `~/venvs/<project>/bin/python`
- Testbench host: `<host>`; needs env var `<NAME>` (value from password manager) (Phase 6)
- Sibling repos checked out under `~/Projects/`

## Preferences
- Default model: <model>. Use <model> for architecture and hard debugging.
- Keep answers short; no summaries of diffs.

## Known local quirks
- <e.g. clang-tidy needs `build/compile_commands.json`; run `<cmd>` first>
````

> [!WARNING]
> The `git.md` rule already forbids committing local-only config, but a `.gitignore` entry is the reliable guard.

## Coding rules bundle

Source: the `.claude/` folder of this repository. Copy it into each project.

> [!IMPORTANT]
> **Adapt before use.** These rules are strict defaults written for one style of work.
>
> Change or delete rules that do not match your conventions, linter config or documentation tools.
>
> Project conventions win, but Claude follows them only if they are written down. Put them in `AGENTS.md` or in the rule files.
>
> Review every file with the team before the first feature.

### Contents

| File | Loads | What it enforces |
|------|-------|------------------|
| `rules/design.md` | Every session | Small, clean design and needs-driven patterns |
| `rules/code-docs.md` | Every session | Documented code and zero warnings |
| `rules/workflow.md` | Every session | One owner per phase, task sizing, stop-and-ask triggers, subagent models |
| `rules/git.md` | Every session | Branches, commits, gates, pull requests and tags |
| `rules/docs.md` | Only for `**/*.md` | Technical writing: plain English, evidence-based claims, fixed section order (TOC, Prerequisites, Assumptions), Mermaid rules, no mention of the authoring process |
| `rules/config.md` | Only for `yaml, yml, toml, ini, cfg, conf, json` | Header block and comments on non-obvious keys; `yamllint --strict` |
| `rules/python.md` | Only for `.py, .pyi` | Google docstrings; `mypy --strict`; `ruff` doc and complexity checks; no bare `except` |
| `rules/cpp.md` | Only for C and C++ files | Doxygen; `-Wall -Wextra -Wpedantic -Wconversion -Wshadow`, `-Werror` in CI only; `clang-tidy`; no C-style casts |
| `rules/rust.md` | Only for `.rs` | Rustdoc on every item; `clippy -D warnings`; workspace lints; lean lints and unused-dependency check |
| `rules/js-ts.md` | Only for JS and TS files | JSDoc or TSDoc; TS `strict`, no `any`, no `!`; ESLint complexity rules |
| `rules/php.md` | Only for `.php` | PHPDoc; `strict_types`; PHPStan `level: max`; prepared statements and escaped output |
| `rules/ruby.md` | Only for `.rb, .rake, .gemspec` | YARD; `frozen_string_literal`; RuboCop with `Metrics` cops; no `rescue Exception` |
| `rules/shell.md` | Only for shell files | Google Shell Style; `set -euo pipefail`; `shellcheck` clean |
| `hooks/lint-changed.sh` | After every file edit | Runs the linter for the file type |
| `settings.json` | Always | Registers the hook, turns off Claude attribution in commits and pull requests, and enables the Superpowers, code review and Ponytail plugins |
| `.markdownlint.json` (repository root) | Markdown lint | Turns off the line-length and inline-HTML checks |
| `scripts/check_docs.py` | Before a push that changes Markdown | Checks relative links, anchors, Mermaid diagrams and lint |
| `agents/rules-reviewer.md` | Before each push | Checks the diff against the rules and returns PASS or FAIL |
| `rules/architecture.md`, `testing.md`, `licenses.md`, `backlog.md` | Every session | Layering and untrusted data; tests and traceability; sources and licenses; GitHub Issues as the backlog |

`design.md` limits functions to 40 lines, 3 nesting levels, 4 parameters and complexity 10.

- `code-docs.md` asks for file headers, item documentation, comments that explain why, and named constants.
- `git.md` asks for one branch per change and gates before a push.
- A change to Markdown files also passes the document review in `docs.md`, including `check_docs.py`.
- Claude commits complete work at the end of each turn without being asked.
- Claude pushes only when asked, and never uses `--no-verify`.
- The hook sends findings back to Claude. It skips linters that are not installed.
- The hook runs `ruff`, `mypy --strict`, `clang-tidy`, `cargo clippy`, `php -l`, project `phpstan`, `ruby -c`, `rubocop` or project `eslint` for code.
- It runs `shellcheck`, `yamllint --strict` or `markdownlint-cli2` for other files.
- `rubocop` is the project's own (`bin/rubocop` or Bundler), or a global one when the project has a `.rubocop.yml`.
- `phpstan` takes its level from the project, so set `level: max` in `phpstan.neon`.

> [!NOTE]
> Why this matters for cost: every session pays for the always-loaded rules.
>
> Path-scoped files load only for matching files. Trimming the always-loaded rules therefore saves the most.

### How the rules interact with the workflow

A change is committed after the hook and tests pass. It is pushed after all gates pass and the human asks.

```mermaid
flowchart TB
  E[Claude edits file] --> H[Hook runs linter]
  H -- exit 2 --> E
  H -- clean --> T[Tests and docs update]
  T -- fail --> E
  T -- pass --> C[Commit]
  C --> Q[Task review against design, code-docs, docs rules]
  Q -- blocking findings --> E
  Q -- no blockers --> V[Verification]
  V -- fail --> E
  V -- pass --> R[rules-reviewer]
  R -- FAIL --> E
  R -- PASS --> DR[Document review, if Markdown changed]
  DR -- findings --> E
  DR -- clean --> P[Push when the human asks]
```

### What to adjust per project

| Area | Typical change |
|------|----------------|
| Documentation depth in `code-docs.md` | Relax "every function" to "public API" for internal code; match your doc tool (Doxygen, Sphinx, TypeDoc) |
| Thresholds in `design.md` | Raise or lower the 40-line, 3-nesting, 4-parameter, complexity-10 defaults to your lint config |
| Commit format in `git.md` | Replace Conventional Commits with your Jira key format or commit skill; the bundle allows this |
| Strictness in language files | Align with your CI, and propose changes instead of loosening settings |
| `docs.md` | Keep it for customer-facing docs |
| Hook | Add linters for your stack; set `CLAUDE_LINT_CPP_BUILD_DIR` if your build directory is not `build` |
| `settings.json` | Add a default `model` that matches your plan |

Plans, ADRs and the vision document are exempt from the writing rules in `docs.md`, not from its checks. If you remove `docs.md`, remove gate 5 in `git.md` too.

Record every deviation in the `## Deviations from the rules` section of `AGENTS.md`.

## AI model selection strategy

> [!TIP]
> Principle: choose the cheapest model whose mistakes you can catch before they cost you. Cost of error depends on how hard the mistake is to detect and how hard it is to undo.

The table uses Fable 5.2 (`claude-fable-5-2`), Opus 5.6 (`claude-opus-5-6`), Sonnet 5.6 (`claude-sonnet-5-6`) and Haiku 5.5 (`claude-haiku-5-5`). Check current models, prices and limits in the official model documentation. `workflow.md` sets the subagent defaults.

| Tier | Model | Use for |
|------|-------|---------|
| Top | Fable 5.2 | Decisions that are expensive to reverse and hard to verify: architecture, security design, hard root-cause analysis after a lower tier failed |
| High | Opus 5.6 | Planning and brainstorming, requirements challenge, ambiguous or cross-module design, high-risk review (`/code-review high`) |
| Standard | Sonnet 5.6 | Default for the main session: implementation, tests, refactoring within a clear plan, routine review, docs |
| Light | Haiku 5.5 | Mechanical and read-only work: `Explore` searches, log triage, renames, formatting, simple summaries, release-note drafts |

### Selection by phase

| Phase | Main session | Subagents |
|-------|--------------|-----------|
| 1 Ideation | High | Light for research sweeps |
| 2 Requirements | High | High for the challenger |
| 3 Architecture | Top, or High if the system is routine | High for each candidate |
| 4 Planning | High | none |
| 5 Implementation | Standard | Standard builders; Light for lookups; Standard for task review |
| 6 Testing | Standard | Light for log triage |
| 7 Review | Standard for `/code-review medium`; High for `/code-review high` | Standard reviewer |
| 8 Deployment | Standard | Light for drafts |

### Decision rules

1. **Plan high, build standard.** A strong model writes the plan once; a standard model executes small, well-specified tasks. A precise plan is what lets a cheaper model succeed.
2. **Escalate on evidence, not on feeling.** Move up one tier after two failed attempts on the same problem. Do not start high "just in case".
3. **De-escalate for read-only and mechanical work.** Use Light for a list or a summary. Use it for a rename that tests can verify.
4. **Reviewers are at least as strong as the writer.** A weaker reviewer misses what a stronger writer got subtly wrong. For task review, Standard is enough when the writer is Standard.
5. **Risk raises the floor.** Security, money, data loss, concurrency, and safety-relevant code get High for design and review, regardless of size.
6. **Size raises the floor for reasoning, not for typing.** A large but repetitive change (rename across 50 files) is Light or Standard. A 10-line change in a concurrency core is High.
7. **Do not switch models mid-session without reason.** A switch discards the prompt cache and you pay to reload the context. Switch at phase boundaries, when you clear context anyway.
8. **Tune effort before tier.** Raise reasoning effort on the same model first for a hard task, which is often cheaper than moving up a tier.
   - Use low effort for lookups.
   - Set the effort of the `Agent` tool only when you intend to.
9. **Set models in files, not by memory.** Set the project default in `.claude/settings.json` and agent models in agent front matter. Keep the subagent policy in `.claude/rules/workflow.md`.
10. **Measure.** Track tokens and rework per feature.
   - If Standard often fails on a task class, move that class up one tier.
   - If High never finds anything Standard missed, move it down.

### How to specify a model

> [!NOTE]
> This behavior is not verified yet. See [the open issue](https://github.com/honghai25985/human-claude-collaboration/issues/1).

| Where | How | Scope |
|-------|-----|-------|
| Project default | `"model": "sonnet"` in `.claude/settings.json` (not set in the bundle) | Main session in this repo |
| Session | `/model` | Current session, so switch at `/clear` to keep the cache |
| Agent file | `model:` in the front matter of `.claude/agents/*.md` | That subagent |
| One subagent call | The `model` parameter of the Agent tool, following `workflow.md` | One spawn |
| Plugin skills and agents | Follow the session model unless the plugin sets one | |
| Rules files | Cannot set a model | |

To save tokens, set the main session to Sonnet in `settings.json`, the Standard tier where most turns are spent. The `workflow.md` rule carries the subagent policy. Raise the tier with `/model` at the start of Phases 1 to 4, then return to Sonnet.

```json
{
  "model": "sonnet",
  "hooks": { "PostToolUse": [ "..." ] }
}
```

## Subagent catalog

| Subagent | Job | Model tier | Returns |
|----------|-----|-----------|---------|
| `Explore` | Broad search across many files | Light | Conclusion and file list |
| `general-purpose` | Web research, log triage | Light or Standard | Under 300 words |
| `Plan` | Candidate architectures | High | Under 400 words each |
| Builder (`general-purpose` with a task brief) | Implement one plan task | Standard | Receipt: files, tests, notes |
| Task reviewer (Superpowers, via `requesting-code-review`) | Check a task against the spec and `.claude/rules` | Standard | Short list of findings |
| Document reviewers (accuracy, new-reader walkthrough) | Check a changed guide before a push | Standard | Findings, blocking ones marked |
| Requirements challenger | Find gaps in requirements | High | At most 10 findings |
| `rules-reviewer` (`.claude/agents/`) | Check the diff against the rules before a push | Session model | PASS or FAIL with violations |

Brief template: goal, files or symbols in scope, what not to touch, output format and length limit, stop condition.

- Reviewers are read-only. Builders do not commit.
- Subagents do not inherit your conversation; put everything they need in the brief.
- Do not spawn a subagent for a task of one or two tool calls. Each start costs a cold context.

## Token-saving tips

### Context commands

Check first with `/context` (what is filling the window).

| Command | What it does | Use it when | Avoid it when |
|---------|--------------|-------------|---------------|
| `/compact [focus]` | Replaces the conversation with a summary | The goal is unchanged | At a phase boundary |
| `/clear` | Empties the context | A phase or task is done | State exists only in the chat |
| `/resume` | Reopens an old session | A session was interrupted | A handoff file is enough |

- Compact early, and always give a focus. A summary keeps wrong ideas and loses exact text such as errors.
- Also clear after a failed approach, an unrelated task or heavy log reading.
- Resuming reloads the history, which costs tokens.

> [!WARNING]
> Auto-compaction happens when the window is full. It has no focus hint and often drops the details you need, so **compact manually before that point**.

Compact with a focus:

```text
/compact keep: goal of task T3, failing test names, files changed, decisions and why, next step. Drop: exploration and dead ends.
```

Clear with a handoff, so nothing is lost:

```text
Write a handoff in `docs/plans/[feature].md` under "Status": goal, done, next step, open questions, commands to run. Then I will /clear.
```

```text
New session: Read `docs/plans/[feature].md` "Status" and continue with the next step.
```

The decision tree helps you choose between clearing and compacting.

```mermaid
flowchart TB
  S[Context is getting heavy] --> Q1{Phase or task finished, or approach failed?}
  Q1 -- yes --> H[Write handoff to a file]
  H --> CL["/clear, then start from the file"]
  Q1 -- no --> Q2{Need exact earlier text such as errors or diffs?}
  Q2 -- yes --> SV[Save it to a file first, then compact or clear]
  Q2 -- no --> CP["/compact with a focus"]
```

### Other specific rules

1. **Plugins you do not use still cost tokens.**<br/>Disable plugins, skills, and MCP servers a project does not need.
2. **Keep always-loaded files small.**<br/>Keep `AGENTS.md` at about 60 lines.
   - An `@file` import loads the whole file every session, so import only what every session needs.
   - Delete unused rules from the always-loaded files.
3. **Reference files; do not paste them.**<br/>Say "read `docs/x.md`", not the content. Point at a log path instead of pasting the log.
4. **Limit answer sizes in the prompt.**<br/>"Under 300 words", "findings only", "diff only, no explanation".
5. **Look up code with `codegraph_explore` first.**<br/>If you must read a file, read the line range.
6. **Send noisy work to subagents.**<br/>Searches over many files, long logs, web research, reviews. Do not spawn one for a task of one or two tool calls; each start costs a cold context.
7. **Change models only at `/clear`.**<br/>A switch discards the prompt cache and reloads the context at full price.
8. **Let tools find mechanical errors.**<br/>Hook and CI find lint and type errors in seconds. Do not spend model turns on them.
9. **Fix the plan, not the code.**<br/>A wrong plan found at Phase 4 costs far less than rework found at Phase 7.
10. **Keep tasks small.**<br/>One task should fit one short context and one commit.<br/>Large tasks force `/compact`.
11. **Reviews at gates only.**<br/>Review each task, run `/code-review` once per PR, and audit per milestone.
12. **Use the lowest `/code-review` level that fits the risk.**<br/>`max` and `ultra` only by explicit decision.
13. **Trim output tokens.**<br/>Caveman in chat-heavy phases. RTK always on; check `rtk gain` to see the effect.
14. **Never skip tests to save tokens.**<br/>Rework costs more.

## Rule conflicts and how to resolve them

| Conflict | Resolution |
|----------|------------|
| Ponytail prefers few comments, and `code-docs.md` requires documentation | Ponytail decides what to build; `code-docs.md` decides how to document it |
| Ponytail and TDD differ on trivial changes | Use TDD for branches, parsing, money or security, else one small check |
| Brainstorming commits specs to `docs/superpowers/specs/` | Keep them there; reference them from `docs/requirements.md` |
| Superpowers skills may suggest commits; `git.md` requires complete commits with clean lint and passing tests, and a clean review before a push | `git.md` wins |
| `docs.md` forbids describing plans or ideas; vision, plans, and ADRs do | `docs.md` exempts plans, specs, ADRs and the vision document |

Do not add code only to document it. Relax `code-docs.md` if the team finds it too heavy.
