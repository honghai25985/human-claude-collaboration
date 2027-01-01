# AI-Human Workflow for Building Large Software with Claude Code

This guide defines how a human lead and Claude Code build a large system from scratch, from ideation to deployment. For each phase it names who does what, which tools run, what file is produced, and which quality gate must pass.

> [!NOTE]
> It aims to keep token cost low while keeping a human accountable for every decision that matters.

## Table of Contents

- [Principles](#principles)
- [Skills and workflow](#skills-and-workflow)
- [Phases](#phases)
- [Traceability: Requirement, Design, Implementation, Test](#traceability-requirement-design-implementation-test)
- [Claude memory model: what is loaded, when, and what it costs](#claude-memory-model-what-is-loaded-when-and-what-it-costs)
- [Coding rules bundle](#coding-rules-bundle)
- [AI model selection strategy](#ai-model-selection-strategy)
- [Subagent catalog](#subagent-catalog)
- [Token-saving tips](#token-saving-tips)
- [Rule conflicts and how to resolve them](#rule-conflicts-and-how-to-resolve-them)
- [Need to Confirm](#need-to-confirm)

## Principles

| Principle | Description |
|---|---|
| AI proposes, Human decides | The human approves every artifact that fixes direction: vision, requirements, architecture, plan, merge, release. |
| Files carry state, not Chat | Each phase ends in a committed file. The next phase starts in a fresh context and reads only that file. |
| Cheapest sufficient tool first | Turn deterministic tasks to tools. CodeGraph before grep and file reads. Hooks and linters before AI review. AI review before human review. Human attention is spent last, on what machines cannot judge. |
| Smallest change that fully works | Ponytail governs scope. The rules bundle governs form. |
| Evidence before claims | Nothing is "done" until a command proves it (`superpowers:verification-before-completion`). |
| Isolate noise | Searches, log reading, and reviews run in subagents so only a short result returns to the main context. |
| Right model for the risk | See [AI model selection strategy](#ai-model-selection-strategy). |

### Levels of collaboration

| Level | Meaning |
|-------|---------|
| **AI-led** | AI does most of the work. Human spot-checks or approves at the gate |
| **Shared** | AI drafts or analyzes. Human must read and decide on the content, not only click approve |
| **Human-required** | Human must do or decide. AI may only prepare input. Never delegate |

> [!NOTE]
> Read the diagrams as follows: each box is a phase, each arrow is one piece of work with its detail, and an arrow from Human to Human is work only a person can do. `Gate N` marks the human approval that closes the phase.

## Skills and workflow

### Prerequisites

| Item | Purpose | Install guide |
|------|---------|---------------|
| Claude Code | Host CLI for everything below | <https://docs.claude.com/en/docs/claude-code/setup> |
| Superpowers plugin | Process skills (brainstorming, plans, TDD, debugging, review) | <https://github.com/obra/superpowers> |
| Ponytail plugin | Smallest-change discipline, `shortcut:` debt markers | <https://github.com/DietrichGebert/ponytail> |
| Code review plugin | `/code-review` correctness review | <https://github.com/anthropics/claude-plugins-official> (plugin `code-review`) |
| CodeGraph | Symbol and call-path index; `codegraph_explore` MCP tool | <https://github.com/colbymchenry/codegraph> |
| RTK | CLI proxy that shrinks command output before Claude reads it; works through a hook | <https://github.com/rtk-ai/rtk> |
| Caveman plugin (optional) | Terse reply style to save output tokens | <https://github.com/JuliusBrussee/caveman> |
| Rules bundle | `.claude/rules`, agents, lint hook, `settings.json` | This repository (see [Coding rules bundle](#coding-rules-bundle)) |

> [!TIP]
> `.claude/settings.json` enables three plugins, but each person installs them once per clone, after trusting the folder:
>
> ```bash
> claude plugin install superpowers@claude-plugins-official --scope project
> claude plugin install code-review@claude-plugins-official --scope project
> claude plugin install ponytail@ponytail --scope project
> ```

### Tool roles

| Tool | Purpose | Token effect | Use it when | Phases |
|------|---------|--------------|-------------|--------|
| Superpowers | Working habits Claude follows instead of jumping to code: Ask first, plan, test first, find the root cause, prove it works before saying "done". | **Costs**<br/>The saving is avoided rework: wrong direction, untested code, guess-fixes.<br/>Skip brainstorming for small tasks | Features, planning, debugging, task review, finishing a branch | 1 to 8 |
| Ponytail | A brake on over-building: smallest change that fully works, reuse before writing, no extra features, a closing note on what was skipped | **Saves output and review tokens**<br/>Smaller diffs, no unrequested code. Small always-on instruction cost. `ponytail-audit` and `ponytail-debt` cost a full-repo read, so run them per milestone only | Always on while coding | 5, periodic |
| Code review (`/code-review`) | A second reader for a whole branch or PR that hunts for real bugs, at a depth you choose (`low` to `max`) | **Costs**<br/>Several reviewer passes, more at higher levels.<br/>Pays back by catching bugs before human review and rework.<br/>Run once per PR at the lowest level that fits | Once per PR | 7 |
| CodeGraph | A map of the code: which symbols exist and who calls whom. Also answers "what breaks if I change this?" through `codegraph_explore` | **Saves input tokens**<br/>One call returns the relevant source and call paths instead of many grep and read calls.<br/>Largest saving on big repos | Before editing a symbol, and for any "where is X" or "how does Y work" | 3 to 7 |
| RTK | A filter between the shell and Claude that shortens the output of commands such as `git`, `ls`, and test runs | **Saves input tokens**<br/>The tool documents 60 to 90% saved on dev operations.<br/>Measure with `rtk gain`. | Always on, automatic through a hook | all |
| Caveman (optional) | A terse reply style: drops filler words, keeps technical content. Code and commits stay normal | **Saves output tokens**<br/>The plugin states about 75%. | Chat-heavy phases | 5 to 7 |
| Rules bundle | Coding/Document standard: lean design, documentation, strict mode, commit rules | **Costs input tokens every turn** for always-loaded files (`design.md`, `code-docs.md`, `git.md`).<br/>Path-scoped files cost only when a matching file is touched.<br/>Pays back by getting form right the first time | Always loaded. Adapt it first | all |
| `lint-changed.sh` hook | An automatic style checker: after every file edit it runs the linter and sends problems back to Claude to fix | **Near zero when clean**<br/>The hook runs outside the model.<br/>A finding costs a few tokens, cheaper than a later review round | Runs by itself. Needs linters installed | 5 |
| Task review (`superpowers:requesting-code-review`) | A fresh reader with no memory of writing the code checks the task against the spec and `.claude/rules` | **Costs a subagent run**<br/>Pays back by catching issues before they spread | After each task, before commit | 5, 7 |

### Skill collaboration

Several plugins overlap: Superpowers has a design skill, a planning skill, and a review skill; Ponytail also limits scope; `/code-review` also reviews; CodeGraph also finds code. Without a contract Claude may plan twice, review the same code three times, or skip the impact check. The rule `.claude/rules/workflow.md` is that contract. It has one idea: **one owner per job**. It states only order, cadence, and stop rules. The skills already know how to do their own job, so the rule does not repeat it.

| Skill or tool | It already carries (do not repeat in `workflow.md`) | `workflow.md` adds (Claude cannot know) |
|---------------|-----------------------------------------------------|----------------------------------------|
| CodeGraph | How `codegraph_explore` works | Call it before editing a symbol and state the blast radius |
| `brainstorming` | The interview method | Features only; spec goes in `docs/superpowers/specs/`; one spec per change |
| `writing-plans` | The task format | A "Not doing" list; REQ IDs per task |
| `test-driven-development`, `using-git-worktrees` | Failing test first, delete untested code, isolation | Tag tests with `REQ-NNN` |
| Ponytail | Smallest change, reuse first | Marker name `shortcut:`; no separate `/ponytail-review` |
| `requesting-code-review` | How to dispatch a reviewer | After each task, against `.claude/rules` |
| `/code-review` | How to review a PR | Once per PR, never per task, level `medium` |
| Subagent model policy | | Which model for which job |
| Stop-and-ask | | Triggers that need a human decision |

```mermaid
flowchart TB
  T{Task type} -- bug or small change --> I1[Impact: codegraph_explore]
  I1 --> TT1[Failing test: TDD]
  TT1 --> FX[Fix: Ponytail keeps it minimal]
  FX --> RV1[Task review: requesting-code-review]
  T -- feature --> I2[Impact: codegraph_explore]
  I2 --> BS[Design: brainstorming, one spec]
  BS --> PL[Plan: writing-plans with Not doing list]
  PL --> LP[Per task: worktree, TDD, Ponytail]
  LP --> RV2[Task review: requesting-code-review]
  RV2 -- next task --> LP
  RV2 -- all tasks done --> PR[PR review: /code-review once]
  RV1 --> PR
  PR --> HU[Human review and merge]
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

Review has two owners: Superpowers `requesting-code-review` per task and `/code-review` per PR. Before each push, the `rules-reviewer` agent also checks the diff against `.claude/rules` (see `git.md`).

### Lifecycle overview

```mermaid
flowchart TB
  P0["0 Setup<br/>(Human primary)"] --> P1["1 Ideation<br/>(Human primary)"]
```

> [!TIP]
> Between phases run `/clear` (or start a new session) and begin the next phase by pointing Claude at the previous phase's file.

#### Phases 0 to 4: set direction

```mermaid
sequenceDiagram
  actor H as Human
  participant A as Claude and subagents

  opt Phase 0 Setup - Human primary
    H->>A: copy rules to .claude, install linters, init CodeGraph
    A-->>H: draft AGENTS.md from repo facts
    H->>H: adapt rules to project, wire CI
    Note over H,A: Gate 0 - Human
  end

  opt Phase 1 Ideation - Human primary
    H->>A: problem, users, success measure in own words
    A->>A: brainstorming interview, prior-art research in subagent
    A-->>H: docs/vision.md draft
    H->>A: edit, set non-goals, approve
    Note over H,A: Gate 1 - Human
  end

  opt Phase 2 Requirements - AI primary
    H->>A: write requirements from the vision
    A->>A: draft REQ IDs with acceptance checks
    A->>A: fresh-context challenger subagent finds gaps
    A-->>H: requirements.md plus open points
    H->>A: set priorities, cut scope, sign off
    Note over H,A: Gate 2 - Human
  end

  opt Phase 3 Architecture - Human primary
    H->>A: constraints, ask for 2 or 3 candidates
    A->>A: parallel Plan subagents
    A-->>H: comparison table with risk and cost
    H->>H: choose and record the reason
    A-->>H: architecture.md and ADRs citing REQ IDs
    H->>A: approve, accept risks
    Note over H,A: Gate 3 - Human
  end

  opt Phase 4 Planning - AI primary
    H->>A: write the task plan
    A-->>H: plan with tasks, REQ IDs, Not doing list
    H->>A: approve order, size, scope
    Note over H,A: Gate 4 - Human
  end
```

#### Phases 5 to 8: build and ship

```mermaid
sequenceDiagram
  actor H as Human
  participant A as Claude and subagents

  opt Phase 5 Implementation - AI primary
    H->>A: implement task Tn in a worktree
    loop each task
      A->>A: CodeGraph blast radius, failing test, smallest change
      A->>A: hook lints edits, tests run, task review
    end
    A-->>H: diff, receipt, task review result
    opt shortcut touches safety, security or public API
      A-->>H: stop and ask
      H->>A: decision
    end
    H->>H: read the diff
    H->>A: approve push
    Note over H,A: Gate 5 - Machine plus Human
  end

  opt Phase 6 Testing - AI primary
    A->>A: write integration tests from acceptance checks
    A->>A: CI full suite, subagent triages failures
    A-->>H: coverage of must requirements, failure summary
    H->>H: exploratory, hardware, UX testing
    H->>A: findings to fix
    Note over H,A: Gate 6 - Machine plus Human
  end

  opt Phase 7 Review - Human primary
    A->>A: task review per task, then /code-review once per PR
    A-->>H: verified findings
    H->>H: final review of intent and architecture fit
    H->>A: fix or decline each finding with a reason
    H->>H: merge and accept ownership
    Note over H,A: Gate 7 - Human
  end

  opt Phase 8 Deployment - Human primary
    A-->>H: release notes and runbook draft
    H->>H: verify, write rollback plan, approve release
    H->>H: trigger CI deploy, AI never pushes
    A-->>H: post-release summary and rule updates proposed
    Note over H,A: Gate 8 - Human
  end
```

> [!TIP]
> AI-led work is cheap to redo. Human-required work is expensive to undo (direction, scope, security, release). Match attention to the cost of being wrong.

#### Suggested layout of phase artifacts

```text
CLAUDE.md                   project map, committed (see memory model)
CLAUDE.local.md             private setup, not committed
docs/
  vision.md                 Phase 1
  requirements.md           Phase 2
  architecture.md           Phase 3
  adr/NNNN-<decision>.md    Phase 3, one per decision
  superpowers/specs/        Phase 1 to 2, written by brainstorming
  plans/<feature>.md        Phase 4
.claude/                    rules, hook, settings (from the bundle)
```

## Phases

> [!TIP]
> Name the skill in your prompt. It is the most reliable way to trigger it.

### Phase 0: Project setup (Human primary)

| Step | Level | Detail |
|------|-------|--------|
| Copy the unzipped bundle into the repo as `.claude/` | Human-required | `cp -r <unzipped-bundle>/. <repo>/.claude/` |
| **Adapt the rules to your project** | Human-required | See [Coding rules bundle](#coding-rules-bundle). Delete rule files for languages you do not use |
| Install linters the hook uses | Human-required | The hook skips missing linters silently; a missing linter means no check |
| Fill in `AGENTS.md` and write `CLAUDE.local.md` | Shared | See [AGENTS.md skeleton](#agentsmd-skeleton) |
| Run `codegraph init` after the first skeleton commit | Human-required | Re-sync as code grows |
| Configure CI for full build, tests, linters | Human-required | The hook is fast feedback; CI is the real gate |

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

| Prompt | Text |
|--------|------|
| Initial | Use `superpowers:brainstorming` to design [idea]. Strictly no implementation or planning yet. Interview me one question at a time - preferring multiple-choice options where helpful with pros, cons and your recommendation - until you have sufficient context to propose approaches. |
| Middle 1<br/>*Use when:* Claude's questions wander or repeat, or you suspect it misread you. | Stop. Summarize what you understood in 200 words, mark guesses as [Unverified], and ask what is wrong or missing. |
| Middle 2<br/>*Use when:* The interview covered problem, users and success, but nothing was said about what is out of scope. Before you ask for the vision. | List what we could leave out of the first version, and what would make this a failure even if it technically works. I will decide which become non-goals and anti-goals. |
| Final | Write `docs/vision.md` from our discussion: problem, users, goals, non-goals, anti-goals, constraints. Mark guesses as [Unverified]. Do prior-art research in a subagent, under 300 words. |

### Phase 2: Requirements (AI primary)

Goal: testable requirements that later phases trace to.

| Step | Level | Detail |
|------|-------|--------|
| Draft requirements with IDs (e.g., `REQ-012`): actor, observable behavior, acceptance check | AI-led | |
| Challenge the draft in a fresh-context read-only subagent | AI-led | At most 10 findings |
| Priorities (must, should, may), scope cuts, sign-off | Human-required | |
| Record open points | AI-led | Use `## Need to Confirm`; never guess in text |

> [!IMPORTANT]
> **Gate 2 (Human)**
>
> - every `must` has an acceptance check;
> - no unresolved conflicts.

**Example prompts**

| Prompt | Text |
|--------|------|
| Initial | Read `docs/vision.md`. Draft `docs/requirements.md`: IDs `REQ-001` and up, each with actor, observable behavior, acceptance check, proposed priority. No design. |
| Middle 1<br/>*Use when:* The requirements are all features, with no performance, security or operability items. | Add non-functional requirements (performance, security, operability), each with a measurable acceptance check. Flag any REQ you cannot test. |
| Middle 2<br/>*Use when:* One requirement holds two behaviors, or its acceptance check needs the word "and". | Split `REQ-007`: it holds two behaviors. Keep both IDs traceable and re-run the challenger on the result. |
| Final | Spawn a fresh read-only subagent to challenge `docs/requirements.md` for ambiguity, untestable items, and conflicts. Apply the fixes I approve. Put unresolved items in `Need to Confirm`. |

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
> - module boundaries named;
> - risks have owners.

> [!TIP]
> Spend the most tokens and attention here; a wrong architecture multiplies later cost.

**Example prompts**

| Prompt | Text |
|--------|------|
| Initial | Read `docs/requirements.md`. Use `superpowers:dispatching-parallel-agents`: three Plan subagents, one candidate architecture each (A: [x], B: [y], C: [z]). Return a table against the `must` requirements, under 400 words each. |
| Middle 1<br/>*Use when:* A candidate depends on something you cannot verify by reading: new technology, load, an integration. | For candidate `B`, name the riskiest assumption and propose a throwaway spike to test it. Label the spike throwaway. |
| Middle 2<br/>*Use when:* Several candidates look equal and you need one deciding factor. | Compare `A` and `B` on [constraint] only. One table, no prose. |
| Final | I choose `B` because [reason]. Write `docs/architecture.md` and one ADR per decision. Give each ADR a `Satisfies: REQ-...` line and add Mermaid diagrams. |

### Phase 4: Planning (AI primary)

Goal: tasks small enough for one subagent to finish in a short context.

| Step | Level | Detail |
|------|-------|--------|
| Write `docs/plans/<feature>.md` with `superpowers:writing-plans` | AI-led | Each task: goal, files, requirement IDs, first test, done check, one commit. Include a "Not doing" list |
| Mark independent tasks for parallel worktrees | AI-led | `superpowers:using-git-worktrees` |
| Approve order, size, scope | Human-required | |

> [!IMPORTANT]
> **Gate 4 (Human)**
>
> - plan approved;
> - no coding before this gate.

**Example prompts**

| Prompt | Text |
|--------|------|
| Initial | Use `superpowers:writing-plans` on `docs/architecture.md` and `docs/requirements.md`. Per task: goal, files, REQ IDs, first failing test, done check. Add a Not doing list. Apply `Ponytail`: no task adds unrequested scope. |
| Middle 1<br/>*Use when:* A task touches many files, or needs more than one failing test or commit. | Task `T4` is too large. Split it so each task is one commit with one failing test. Keep the REQ IDs. |
| Middle 2<br/>*Use when:* The plan is approved and you want to run tasks in parallel to save time. | Mark which tasks are independent so they can run in parallel worktrees. List shared files as conflicts. |
| Final | Check the plan: every must REQ appears in a task, no task exceeds one commit, nothing is outside the Not doing list. List gaps only. |

### Phase 5: Implementation (AI primary)

```mermaid
flowchart TB
  A[Start task in fresh context] --> B[CodeGraph: callers and blast radius]
  B --> C[Write failing test]
  C --> D[Implement smallest change]
  D --> E[Hook lints each edit]
  E -- findings --> D
  E -- clean --> F[Run relevant tests]
  F -- fail --> D
  F -- pass --> G[Task review: superpowers:requesting-code-review]
  G -- blocking findings --> D
  G -- no blockers --> H[Human reads diff, approves push]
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
> - no blocking review findings, human read the diff.

**Example prompts**

| Prompt | Text |
|--------|------|
| Initial | Implement task `T3` of `docs/plans/[feature].md`. First `codegraph_explore` the symbols you will change and state the blast radius. Then `superpowers:using-git-worktrees` and `superpowers:test-driven-development`. `Ponytail`: smallest change. |
| Middle 1<br/>*Use when:* A test or lint error stays after one fix attempt, or the same error returns. | The test fails with [error]. Use `superpowers:systematic-debugging`: find the root cause before editing. Do not retry the same fix. |
| Middle 2<br/>*Use when:* CodeGraph shows callers or modules outside the files the plan lists. | Impact is larger than the plan. Stop and tell me before editing. Do not widen scope. |
| Middle 3<br/>*Use when:* The context is nearly full but the goal is unchanged. At a task boundary use `/clear` instead. | `/compact keep: goal of T3, failing test names, files changed, decisions and why, next step. Drop: dead ends.` |
| Final | Use `superpowers:verification-before-completion`: run the tests, then `superpowers:requesting-code-review`. If no blocking findings, show `git diff --cached` for explicit paths and a Conventional Commit message ending in `Refs: REQ-012`. Do not push until I say so. |

### Phase 6: Testing (AI primary)
 
```mermaid
flowchart TB
  U[Unit tests written in Phase 5] --> I[Integration and end-to-end tests from acceptance checks]
  I --> CI[CI: full suite, static analysis, security scan]
  CI -- red --> T[Subagent triage: failing test, cause, file:line]
  T --> FIX[Fix in Phase 5]
  CI -- green --> M[Traceability check: every must REQ has a test]
  M --> X[Human: exploratory, hardware, UX, performance]
  X --> G6[Gate 6]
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

| Prompt | Text |
|--------|------|
| Initial | For each `must` REQ in `docs/requirements.md` find the test tagged with its ID. Write missing integration tests from the acceptance checks with `superpowers:test-driven-development`. Update `docs/traceability.md`. |
| Middle 1<br/>*Use when:* The traceability check shows a test that names a REQ but does not exercise its acceptance check. | The test for `REQ-012` only mentions the ID in a comment. Rewrite it to exercise the acceptance check. |
| Middle 2<br/>*Use when:* CI fails and the log is long; you do not want it in the main session. | CI fails on [job]. Use a subagent to read the log and return cause and file:line, under 150 words. |
| Final | Run the full suite. If anything fails, use `superpowers:systematic-debugging` and a subagent to triage: failing test, likely cause, file:line, under 200 words. |

### Phase 7: Review (Human primary)

```mermaid
flowchart TB
  L1[1 Lint hook: style, types, strict mode] --> L2["2 Task review (superpowers:requesting-code-review) after each task: over-engineering, dead code, doc rules, stale docs"]
  L2 --> L3[3 /code-review once per PR: logic bugs, edge cases]
  L3 --> L4[4 Human review: intent, architecture fit, requirement match]
  L4 --> D{Findings?}
  D -- yes --> FIX[Verify each in code, fix or decline with reason]
  FIX --> L2
  D -- no --> MG[Merge, merger owns the change]
```

> [!TIP]
> Cheapest layer first. Use `/code-review medium`, and `high` for security or core modules.

Do not run `/code-review` per task, and do not add a separate `ponytail-review` to every PR; both duplicate layers 2 and 3. 

Use `ponytail-review` only on code you suspect is bloated. Handle feedback with `superpowers:receiving-code-review`: verify each finding in the code before fixing.

Periodic, per milestone: `ponytail-audit` for the whole repo and `ponytail-debt` to list `shortcut:` items. The human decides which debt to pay.

> [!IMPORTANT]
> **Gate 7 (Human)**
>
> - findings fixed or declined with a reason;
> - the merger accepts accountability.

**Example prompts**

| Prompt | Text |
|--------|------|
| Initial | `/code-review medium`<br/>(type this slash command yourself, then ask: report only findings you verified in the code) |
| Middle 1<br/>*Use when:* A review finding contradicts what you know about the code or the intent. | Verify finding 2 in the code. If it is false, say why. Do not change code yet. |
| Middle 2<br/>*Use when:* The PR touches security, money, concurrency or core modules, where `medium` is not enough. | This diff touches security. Run `/code-review high` on [module] only. |
| Final | Use `superpowers:receiving-code-review`. Fix findings 1 and 3. Decline 2 because `[reason]`. Rerun the tests and the task review, then update `docs/traceability.md`. |

### Phase 8: Deployment (Human primary)

```mermaid
flowchart TB
  F[Finish branch: human picks merge or PR] --> B[CI build and package from clean checkout]
  B --> N[AI drafts release notes and runbook]
  N --> V[Human verifies against real behavior]
  V --> S[Staging deploy and smoke test]
  S --> R[Human writes rollback plan]
  R --> P[Human approves, CI deploys to production]
  P --> PR[Post-release review: update rules, AGENTS.md, ADRs]
```

> [!IMPORTANT]
> **Gate 8 (Human)** release approved, rollback ready, monitoring in place.

**Example prompts**

| Prompt | Text |
|--------|------|
| Initial | Draft release notes from commits since the last tag and a runbook with rollback steps. Cite only implemented behavior. Put unknowns in Need to Confirm. |
| Middle 1<br/>*Use when:* Before tagging, when you doubt the release notes are complete. | Check that every user-visible change since the last tag appears in the release notes with its REQ ID. |
| Middle 2<br/>*Use when:* Before production deploy, when no tested rollback exists or a step is irreversible (for example a migration). | Write the rollback steps as numbered commands with the expected result of each. Flag anything irreversible. |
| Final | Use `superpowers:finishing-a-development-branch` to prepare the PR. Then propose updates to rules, AGENTS.md, and ADRs from what we learned. Propose only; do not apply. |

## Traceability: Requirement, Design, Implementation, Test

Goal: for any requirement, find its design, code, and tests in one hop. For any code or test, find the requirement that justifies it. A change to a requirement shows its full impact.

### The chain

```mermaid
flowchart TB
  V[Vision goal] --> R[REQ-012 requirement with acceptance check]
  R --> D[ADR-0003 and architecture component: Satisfies REQ-012]
  D --> T[Plan task T3: Implements REQ-012, ADR-0003]
  T --> C[Code: found through CodeGraph from the test]
  R --> TS[Test tagged REQ-012]
  C --- TS
  T --> CM[Commit footer: Refs REQ-012]
  TS --> M[docs/traceability.md matrix]
  CM --> M
  M --> RN[Release notes cite REQ IDs]
```

### Conventions

| Artifact | ID | Where the link lives |
|----------|----|----------------------|
| Requirement | `REQ-NNN`, never reused | `docs/requirements.md`, with acceptance check and priority |
| Design | `ADR-NNNN` and named components | Each ADR has a `Satisfies: REQ-...` line |
| Task | `Tn` in the plan | Each task has `Implements: REQ-..., ADR-...` |
| Test | ID in test name or tag | `test_req_012_...`, a pytest marker, or a Robot tag `REQ-012` |
| Commit | `Refs:` footer (already in `git.md`) | `Refs: REQ-012` |
| Code | No tags in code | Found through the test with `codegraph_explore`. Tags in code add noise and go stale |

### Matrix

`docs/traceability.md` is the single index. The AI updates it at the end of each task. CI checks it.

| REQ | Priority | Design | Task | Test | Status |
|-----|----------|--------|------|------|--------|
| REQ-012 | must | ADR-0003 | T3 | `test_req_012_lockout` | passing |

### Who checks what, and when

```mermaid
sequenceDiagram
  actor H as Human
  participant A as AI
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
  A->>A: tag the test, cite REQ in the commit, update the matrix
  A->>A: task review request asks to flag a diff with no REQ link
  Note over H,CI: Phase 6 Testing
  CI->>CI: fail if a must REQ has no test or a test cites an unknown REQ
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

Pitfalls: IDs renumbered after edits (never reuse or renumber), matrix updated by hand and drifting (let the AI regenerate and CI verify), tests that only mention the ID in a comment (the reviewer checks the test really exercises the acceptance check).

## Claude memory model: what is loaded, when, and what it costs

Claude starts every session with no memory of the last one. Everything it knows about your project comes from files and tools loaded into its context window. Each layer loads at a different time and costs a different amount of tokens.

### Principle: write only what Claude cannot know

Claude already knows languages, frameworks, common patterns, and what each installed skill does. Repeating that in `CLAUDE.md` or a rule costs tokens on every turn and adds nothing. But if you leave out what is specific to your project, Claude guesses, reads many files to find out, tries the wrong thing, or asks you. That also burns tokens, and it produces errors.

| Write | Do not write |
|-------------------------------|-----------------------------------------------|
| Your internal concepts, terms, and architecture rules | How a language, framework, or library works |
| Your workflow: which tool owns which phase, review cadence, when to stop and ask | What a skill does. The skill already carries its own steps (TDD, brainstorming, planning) |
| Commands and paths specific to this repo: the venv, how to run one test, special access | Standard commands that work by default |
| Deviations from common convention, such as "no enums here" | General best practice: small functions, clear names |
| Where each kind of fact belongs in your layers | Directory listings and symbol lists. CodeGraph finds them |
| Decisions and their reasons, as a link to the ADR | The full text of the decision |
| Gotchas that cost you time before | Anything the code or tests already show clearly |

> [!TIP]
> Test for every line: **if this line were missing, would Claude guess wrong or spend tokens exploring?** If not, delete it.

### Layers

| Layer | Location | Loaded | Cost | Put here |
|-------|----------|--------|------|----------|
| User `CLAUDE.md` | `~/.claude/CLAUDE.md` | Every session, every project | Every turn | Personal habits that apply everywhere (for example `@RTK.md`) |
| Project `AGENTS.md`, imported by `CLAUDE.md` | repo root, committed | Every session in this repo | Every turn | Project concepts, commands, architecture rules. Short |
| `CLAUDE.local.md` | repo root, not committed | Every session on this machine | Every turn | Private paths, hosts, preferences |
| Rules | `.claude/rules/*.md` | Without `paths:` front matter: every session. With `paths:`: when matching files are touched | Every turn, or only when relevant | Coding standards by file type |
| Skills | plugins or `.claude/skills/` | Name and description listed every session. Full instructions only when invoked | Small always, large on use | Reusable procedures: brainstorm, plan, TDD, review |
| Agents (subagents) | `.claude/agents/*.md` | Description listed. The whole prompt runs in a separate context when spawned | Small always. The work stays out of the main context | Isolated, noisy, or read-only jobs that return a short result |
| Hooks and `settings.json` | `.claude/settings.json` | Run by the program, not the model | Zero, unless output is sent back | Guarantees (lint after edit) and defaults such as the model |
| Project files | `docs/` | Only when read | Only when read | Specs, plans, ADRs, traceability matrix: state between phases |
| Auto memory | `~/.claude/projects/<project>/memory/` | Index (`MEMORY.md`) every session. Entries when relevant | Small | Facts Claude learned about you and the project that the repo does not record |

Two facts drive the design of this workflow:

1. **Always-loaded content is paid every turn.** A 200-line `CLAUDE.md` plus three large rule files cost tokens on every message.
2. **Skills and agents are cheap until used.** Put procedures in skills and noisy work in subagents, not in `CLAUDE.md`.

```mermaid
flowchart TB
  Q[New piece of knowledge or behavior] --> K{Would Claude get it wrong without it?}
  K -- no --> X[Do not write it]
  K -- yes --> A{Must happen every time, with no exceptions?}
  A -- yes --> HK[Hook in settings.json]
  A -- no --> B{Needed in every session?}
  B -- yes --> C{Private to this machine?}
  C -- yes --> LOC[CLAUDE.local.md]
  C -- no --> D{Only for some file types?}
  D -- yes --> RU[Rule with paths front matter]
  D -- no --> CM[Project CLAUDE.md, a few lines]
  B -- no --> E{A procedure used sometimes?}
  E -- yes --> SK[Skill]
  E -- no --> F{Noisy job with a short answer?}
  F -- yes --> AG[Subagent]
  F -- no --> G{Project state or reference?}
  G -- yes --> DOC[File in docs/, linked from CLAUDE.md]
  G -- no --> MEM[Auto memory: preferences and feedback]
```

How skills and agents get triggered:
- **Explicit:** name the skill in the prompt (`Use superpowers:brainstorming`) or type its slash command (`/code-review medium`). This is the most reliable way.
- **Implicit:** Claude matches your request to a skill description. It works but can miss. The example prompts in each phase name the skills for this reason.
- **Agents:** Claude spawns them when the description matches, or when you ask.

### AGENTS.md skeleton

`CLAUDE.md` holds one line, `@AGENTS.md`, so other coding agents can share the same project file. Start from [AGENTS.md](AGENTS.md) and replace every `<placeholder>`. The workflow is a rule in [.claude/rules/workflow.md](.claude/rules/workflow.md), so do not repeat it there.

The file grows by one fact at a time, when a phase produces a fact Claude would otherwise guess. Keep it to about 60 lines.

#### What each phase adds

| Phase | Adds to `AGENTS.md` | Why Claude cannot know it before |
|-------|---------------------|----------------------------------|
| 0 Setup | The skeleton | Project name, purpose and rule deviations |
| 1 Ideation | The one-line purpose. Optionally 5 to 10 domain terms with their meaning | The vision exists only after the interview. The rest of the skeleton already covers this phase |
| 2 Requirements | The ID and priority convention if it differs from `REQ-NNN`, must/should/may | The requirement scheme is yours |
| 3 Architecture | `## Architecture`: layers, who may call whom, where each kind of fact belongs. The chosen language and framework, then delete rule files for languages you do not use | Decisions made in this phase; they are the main thing Claude would otherwise guess |
| 4 Planning | Nothing. The plan lives in `docs/plans/<feature>.md`. Add `## Sibling checkouts` only if the work spans several repositories | State belongs in files, not in the always-loaded file |
| 5 Implementation | `## Commands`: run all tests, run one test, lint, build. Gotchas that cost time (a build quirk, a required environment) | The toolchain only exists once the skeleton exists |
| 6 Testing | Nothing. The tag convention and traceability link are already in the rules. Machine-specific test access (test host, environment variable names) goes in `CLAUDE.local.md`. Team-wide how-to goes in `docs/running-tests.md`, linked from `## Commands` | Test setup is specific to your environment, and mostly to your machine |
| 7 Review | A new rule line only when the same review finding appears twice; move it to the matching rule file if it is language-specific | Repeated findings show what Claude keeps getting wrong |
| 8 Deployment | Release and deploy commands, environment names (never secrets), rollback pointer | Release process is yours |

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
> **Adapt before use.** These rules are defaults written by one author for one style of work. They are strict on purpose (documentation on every function, strict-mode lint, small functions). A project with its own conventions, linter config, or doc tooling must change or delete rules to match. The bundle itself says project conventions win (`code-docs.md`, `design.md`, `git.md`), but Claude only follows that if the project's conventions are written down, in `AGENTS.md` or in the changed rule files. Review every file with the team before the first feature.

### Contents

| File | Loads | What it enforces |
|------|-------|------------------|
| `rules/design.md` | Every session | Lean and clean design: build only what the task needs; functions of at most 40 lines, 3 nesting levels, 4 parameters, complexity 10; patterns only for a present force; no Singletons; delete dead code |
| `rules/code-docs.md` | Every session | File header on every file; docs on every function and public API (params, return, errors, side effects); inline comments explain why, not what; no magic constants, units in names; strict mode, zero warnings, never suppress without a reason |
| `rules/workflow.md` | Every session | One owner per phase, task sizing, stop-and-ask triggers, subagent models |
| `rules/git.md` | Every session | A `features/<name>` branch per change; a complete, working commit at the end of each turn; push only when asked, lint-clean, tested and reviewed; offer tags at milestones; never `--no-verify`; one logical change per commit; stage explicit paths; update related docs in the same commit; Conventional Commits |
| `rules/docs.md` | Only for `**/*.md` | Technical writing: plain English, evidence-based claims, fixed section order (TOC, Prerequisites, Assumptions), Mermaid rules, no AI mention |
| `rules/config.md` | Only for `yaml, yml, toml, ini, cfg, conf, json` | Header block and comments on non-obvious keys; `yamllint --strict` |
| `rules/python.md` | Only for `.py, .pyi` | Google docstrings; `mypy --strict`; `ruff` doc and complexity checks; no bare `except` |
| `rules/cpp.md` | Only for C and C++ files | Doxygen; `-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`; `clang-tidy`; no C-style casts |
| `rules/rust.md` | Only for `.rs` | Rustdoc sections; `clippy` pedantic and doc lints; `forbid(unsafe_code)` unless needed |
| `rules/js-ts.md` | Only for JS and TS files | JSDoc or TSDoc; TS `strict`, no `any`, no `!`; ESLint complexity rules |
| `rules/shell.md` | Only for shell files | Google Shell Style; `set -euo pipefail`; `shellcheck` clean |
| `hooks/lint-changed.sh` | After every `Edit`, `MultiEdit`, `Write` | Runs the fast linter for the file type (`ruff`, `mypy --strict`, `clang-tidy`, `cargo clippy`, project `eslint`, `shellcheck`, `yamllint --strict`, `markdownlint-cli2`). Exit 2 sends findings back to Claude. Skips when the linter is absent |
| `settings.json` | Always | Registers the hook, turns off Claude attribution in commits and pull requests, and enables the Superpowers, code review and Ponytail plugins |
| `agents/rules-reviewer.md` | Before each push | Checks the diff against the rules and returns PASS or FAIL |
| `rules/architecture.md`, `testing.md`, `licenses.md`, `backlog.md` | Every session | Layering and untrusted data; tests and traceability; sources and licenses; GitHub Issues as the backlog |

> [!NOTE]
> Why this matters for cost: the always-loaded rule files are paid on every session. The path-scoped files load only when a matching file is touched, so deleting unused languages saves little, but deleting unused rules in the always-loaded files saves tokens every turn.

### How the rules interact with the workflow

```mermaid
flowchart TB
  E[Claude edits file] --> H[Hook runs linter]
  H -- exit 2 --> E
  H -- clean --> T[Tests]
  T --> Q[Task review against design, code-docs, docs rules]
  Q -- blocking findings --> E
  Q -- no blockers --> C[git.md allows push]
```

### What to adjust per project

| Area | Typical change |
|------|----------------|
| Documentation depth in `code-docs.md` | Relax "every function" to "public API" for internal code; match your doc tool (Doxygen, Sphinx, TypeDoc) |
| Thresholds in `design.md` | Raise or lower the 40-line, 3-nesting, 4-parameter, complexity-10 defaults to your lint config |
| Commit format in `git.md` | Replace Conventional Commits with your Jira key format or commit skill; the bundle allows this |
| Strictness in language files | Align with your CI. The bundle says never to loosen existing settings, and to propose changes instead |
| `docs.md` | Keep for customer-facing docs; exempt working documents such as plans and ADRs |
| Hook | Add linters for your stack; set `CLAUDE_LINT_CPP_BUILD_DIR` if your build directory is not `build` |
| `settings.json` | Add a default `model` to match your plan (see model strategy). Rules files cannot set a model |

Record every deviation in the `## Deviations from the rules` section of `AGENTS.md`.

## AI model selection strategy

> [!TIP]
> Principle: choose the cheapest model whose mistakes you can catch before they cost you. Cost of error depends on how hard the mistake is to detect and how hard it is to undo.

The environment lists these models: Fable 5.2 (`claude-fable-5-2`), Opus 5.5 (`claude-opus-5-5`), Sonnet 5.5 (`claude-sonnet-5-5`), Haiku 5.5 (`claude-haiku-5-5`). This guide uses relative tiers; check current prices and limits in the official model documentation before you set budgets.

| Tier | Model | Use for |
|------|-------|---------|
| Top | Fable 5.2 | Decisions that are expensive to reverse and hard to verify: architecture, security design, hard root-cause analysis after a lower tier failed |
| High | Opus 5.5 | Planning and brainstorming, requirements challenge, ambiguous or cross-module design, high-risk review (`/code-review high`) |
| Standard | Sonnet 5.5 | Default for the main session: implementation, tests, refactoring within a clear plan, routine review, docs |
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
2. **Escalate on evidence, not on feeling.** Move up one tier after two failed attempts on the same problem (failing test still red, same lint error returns). Do not start high "just in case".
3. **De-escalate for read-only and mechanical work.** If the output is a list, a summary, or a rename that tests or the diff can verify, use Light.
4. **Reviewers are at least as strong as the writer.** A weaker reviewer misses what a stronger writer got subtly wrong. For task review, Standard is enough when the writer is Standard.
5. **Risk raises the floor.** Security, money, data loss, concurrency, and safety-relevant code get High for design and review, regardless of size.
6. **Size raises the floor for reasoning, not for typing.** A large but repetitive change (rename across 50 files) is Light or Standard. A 10-line change in a concurrency core is High.
7. **Do not switch models mid-session without reason.** A switch discards the prompt cache and you pay to reload the context. Switch at phase boundaries, when you clear context anyway.
8. **Tune effort before tier.** Raise reasoning effort on the same model first for a hard task; it is often cheaper than moving up a tier. Use low effort for lookups. The `Agent` tool accepts an effort setting; set it only when you intend to.
9. **Set models in files, not by memory.** Put the project default in `.claude/settings.json`, a per-agent model in agent front matter, and the subagent policy in `.claude/rules/workflow.md`, so choices are repeatable.
10. **Measure.** Track tokens and rework per feature. If Standard fails more than a few times per feature on a task class, move that class up one tier. If High never finds anything Standard missed, move it down.

### How to specify a model

| Where | How | Scope |
|-------|-----|-------|
| Project default | `"model": "sonnet"` in `.claude/settings.json` (not set in the bundle) | Main session in this repo |
| Session | `/model` | Current session. Discards the prompt cache, so switch at `/clear` |
| Agent file | `model:` in the front matter of `.claude/agents/*.md` | That subagent |
| One subagent call | The `model` parameter of the Agent tool. `workflow.md` states the policy ("haiku for search, sonnet for review") so Claude picks it | One spawn |
| Plugin skills and agents | Follow the session model unless the plugin sets one | |
| Rules files | Cannot set a model. They are text only | |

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
| `/compact [focus]` | Replaces the conversation with a summary, same session | You are mid-task, the goal is unchanged, and you still need the decisions made so far. Run it early, before the window is nearly full, and always give a focus | You are at a phase boundary. The last direction was wrong (the summary keeps the wrong ideas). You need exact text such as an error message or a diff |
| `/clear` | Empties the context completely | Phase boundary. Task committed. A failed approach (start clean instead of carrying the confusion). An unrelated task. After heavy exploration or log reading | State is only in the chat and not yet in a file |
| `/resume` | Reopens an old session with its full history | You must continue an interrupted session | You can restart from a handoff file. Reloading history costs tokens |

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
2. **Keep always-loaded files small.**<br/>`CLAUDE.md` at about 80 lines or fewer. An `@file` import loads the whole file every session, so import only what every session needs. Delete rules you do not use from the always-loaded files.
3. **Reference files; do not paste them.**<br/>Say "read `docs/x.md`", not the content. Point at a log path instead of pasting the log.
4. **Limit answer sizes in the prompt.**<br/>"Under 300 words", "findings only", "diff only, no explanation".
5. **Look up code with `codegraph_explore` first.**<br/>If you must read a file, read the line range.
6. **Send noisy work to subagents.**<br/>Searches over many files, long logs, web research, reviews. Do not spawn one for a task of one or two tool calls; each start costs a cold context.
7. **Change models only at `/clear`.**<br/>A switch discards the prompt cache and reloads the context at full price.
8. **Let tools find mechanical errors.**<br/>Hook and CI find lint and type errors in seconds. Do not spend model turns on them.
9. **Fix the plan, not the code.**<br/>A wrong plan found at Phase 4 costs far less than rework found at Phase 7.
10. **Keep tasks small.**<br/>One task should fit one short context and one commit.<br/>Large tasks force `/compact`.
11. **Reviews at gates only.**<br/>Task review per task,<br/>`/code-review` once per PR,<br/>`ponytail-audit` per milestone.
12. **Use the lowest `/code-review` level that fits the risk.**<br/>`max` and `ultra` only by explicit decision.
13. **Trim output tokens.**<br/>Caveman in chat-heavy phases. RTK always on; check `rtk gain` to see the effect.
14. **Never skip tests to save tokens.**<br/>Rework costs more.

## Rule conflicts and how to resolve them

| Conflict | Resolution |
|----------|------------|
| Ponytail prefers minimal comments; `code-docs.md` requires file headers and item docs | Ponytail decides what to build. `code-docs.md` decides how touched code is documented. Do not add code only to document it. Relax `code-docs.md` if the team finds it too heavy |
| Ponytail allows trivial changes without tests; Superpowers TDD wants tests first | TDD for logic with branches, parsing, money, or security. One small check for trivial changes |
| Brainstorming commits specs to `docs/superpowers/specs/` | Keep them there; reference them from `docs/requirements.md` |
| Superpowers skills may suggest commits; `git.md` requires complete commits with clean lint and passing tests, and a clean review before a push | `git.md` wins |
| `docs.md` forbids describing plans or ideas; vision, plans, and ADRs do | Apply `docs.md` to user-facing technical docs. Working documents are exempt |

## Need to Confirm

1. **Install URLs.** The CodeGraph (`colbymchenry/codegraph`) and RTK (`rtk-ai/rtk`) URLs were not checked. The installed versions are `codegraph 1.6.2` and `rtk 0.42.4`. Your `RTK.md` warns about a name collision with another project named `rtk`; verify with `rtk gain`.
2. **Model settings.** Confirm in your Claude Code version: the `model` key in `settings.json`, the aliases (`sonnet`, `opus`, `haiku`), `model:` in agent front matter, and the `model` parameter of the Agent tool.
3. **Rule loading.** "Always loaded" versus "path-scoped" is inferred from the `paths:` front matter in the bundle. Confirm the loading behavior and the memory-layer details in the official Claude Code documentation.
4. **Token figures.** The 60 to 90% (RTK) and about 75% (Caveman) figures are stated by the tools, not measured. The `/compact` and `/clear` guidance is a rule of thumb. Measure cost per feature with `rtk gain` and session logs.
5. **Traceability check.** The CI check is a pattern only. Write the real script for your test framework and add the REQ-link check to the task review request.
6. **Diagrams.** The Mermaid diagrams were not rendered. Phases are drawn with the `opt` block; confirm it renders in your viewer.
