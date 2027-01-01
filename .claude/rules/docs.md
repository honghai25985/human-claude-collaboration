---
paths: "**/*.md"
---
# Technical documentation (Markdown)

Applies to guides and docs you create or revise. Skip for agent instructions (`AGENTS.md`, `CLAUDE.md`, `.claude/`), specs and plans in `docs/superpowers/` and `docs/plans/`, ADRs, the vision document, changelogs and generated files.

## Audience
- Readers: customers, managers, junior engineers; often English as a second language; no prior project knowledge.
- Progressive detail: purpose → practical guidance → specialized detail. Concise, but keep prerequisites, constraints, and failure handling.

## Evidence
- Base claims on repo code, config, tests, docs, and version-matched official docs.
- Document only implemented behavior. Never describe ideas, proposals, planned work, or changes from previous versions. Exception: requirements and design documents may state unbuilt behavior, worded with **must** so it never reads as working.
- Never invent APIs, commands, config keys, paths, limits, figures, links, anchors, or verification results.
- Report test runs only in `docs/verification.md`. Elsewhere, state the behavior, the requirement or what is unverified. Never expose details of a developer's own computer or devices.
- Open points, untried behavior and code/spec mismatches go to GitHub Issues (see `backlog.md`). Documents have no `## Need to Confirm` section and no inline markers. Where a reader relies on unverified behavior, say so and link the issue. Never change code to match docs.

## Language
- Plain professional English. No idioms, humor, hype, filler, or dismissive "simply/obviously/just".
- Write the way an engineer explains the system to a colleague:
  - Active voice with a clear actor: "The service closes the session", not "Session closure is performed".
  - Verbs over noun phrases: "validates", not "performs validation of".
  - Everyday words: "use", "start", "before", not "utilize", "commence", "prior to".
  - Present tense for behavior; "you" and imperatives for instructions.
  - Keep articles and linking words. No telegraphic fragments or symbols (`->`, `&`, `/`) in place of words.
- Expand acronyms and explain key terms at first use. One name per concept.
- Explicit behavior over jargon ("during initialization", not "eagerly").
- **must** = required, **should** = recommended, **may** = permitted, **can** = capability.
- Never mention the authoring process. Mention AI and prompts only when they are the subject.

## Readability
Limits apply to prose, not to code blocks. Split the text; do not compress it into fragments.
- Sentence: one idea, at most 25 words; at most 20 in a procedure step.
- No chains of clauses joined by semicolons, dashes, or parentheses. Start a new sentence.
- Paragraph: one topic, stated in the first sentence; at most 4 sentences.
- Bullet: one point, at most 2 sentences. Move extra detail to nested bullets or a paragraph.
- Three or more parallel items or conditions: use a list, not a long sentence.
- Table cell: a phrase or one short sentence. Move explanations below the table.

## Structure
- Section order, unless the project owner sets another:
  1. `#` title and short overview (purpose, audience, outcome).
  2. `## Table of Contents`: every `##` heading with GitHub anchors, updated after final edits.
  3. `## Prerequisites`: access, tools, versions, and prior setup the reader needs.
  4. `## Assumptions`: the environment the examples need (OS, versions, hardware, configuration).
  5. Body sections chosen for the task.
  6. `## Related documents`, when useful.
- Prerequisites and Assumptions are always present, as sections or subsections; write "None." when there are none.
- Body: only useful sections; no empty or generic ones; no skipped heading levels.
- Procedures: step-specific prerequisites, numbered steps, where each runs, expected result, verification, recovery. Warnings go before the risky step.
- Design: responsibilities, boundaries, recommended approach, trade-offs, decision criteria.
- Requirements: responsible actor, observable testable behavior, separate from examples.
- Extension guides: contract → minimal implementation → registration → config and run → validation and common failures.

## Diagrams
GitHub-supported Mermaid, no styling or HTML labels: `flowchart` for components and decisions, `sequenceDiagram` for interactions, `stateDiagram-v2` for states. Tables for mappings; code blocks for config. Small focused diagrams, each introduced and explained in prose. Never decorative, invented, or color-only.

## Examples and links
- Minimal working examples on real project APIs. State file location, run context, prerequisites, expected result. Label pseudocode. Define placeholders first. No secrets. Explain risk before destructive commands. Language tag on every fence. Link to repo files instead of copying large blocks.
- Relative links inside the repo; descriptive link text; verify paths and anchors exist. Never claim unchecked external links are verified. 

## Document review

Every change to any Markdown file passes step 1 before a push, including the files the scope line above excludes. A change to a process guide or to setup instructions also passes steps 2 and 3. A typo fix needs only step 1.

1. Checks: run `python3 .claude/scripts/check_docs.py`. No link or diagram problem may remain, and no lint finding that the change adds. Compare with the output on `main` to tell which findings are new. A check reported as SKIPPED did not run: install the tool, or ask the user to accept the skip.
2. Accuracy: a subagent checks each claim, command and diagram against the repository and the rules.
3. Walkthrough: a fresh subagent follows the document as a new reader. It reports where it gets stuck, what contradicts something else and which decision has no next step.

A finding blocks when the change causes a wrong claim, a contradiction or a decision with no next step. Fix blocking findings, then rerun only the step that found them. File the other findings as GitHub Issues.

## Before finishing
- Reread the changed text and split anything over the Readability limits.
- Check claims against evidence, every open point filed as an issue, TOC completeness, links and images, example/interface match, and Markdown/Mermaid validity.
- Never claim examples ran if they were only reviewed. Edit in place; no duplicate versions or side reports.
- Pass the review gates in `git.md`. Report the output path and the issues filed.
