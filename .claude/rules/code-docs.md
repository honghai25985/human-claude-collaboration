# Code documentation rules

Write comments and documentation in English. Apply to every code/config file you create or modify. Bring touched code into compliance; leave untouched code alone unless asked. Language specifics live in the matching rule file; for a language without one, use its dominant doc standard.

## File header (every file)
Identity, one-line purpose, responsibilities (+ what it does NOT own), key dependencies, constraints (threading, timing, memory, platform) where relevant.

## Item docs (every function, method, public API, callback, non-trivial helper)
State where applicable: purpose; params (units, range, ownership, nullability); return (meaning, error values, units); preconditions; side effects (I/O, globals, allocation); errors; thread and async safety.
- Skip what the type system already guarantees.
- Trivial accessors: one summary line, but still state nullability/ownership for pointers/handles.

## Inline comments
Why, not what: rationale, required ordering, invariants, hardware quirks, protocol refs (cite spec §), trade-offs, workarounds (link issue). Never restate code. Write for a reader new to the project.

## Constants
No magic literals. Allowed inline: `0`/`1`/`-1` sentinels, booleans, empty values, self-evident protocol values (HTTP `200`), local indexes.
Non-obvious constants: document unit, valid range, source/rationale. Put units in names (`TimeoutMs`, `_mV`, `Hz`).

## Precedence
Existing project conventions and doc-tool config (rustfmt, clippy, shellcheck) override these defaults. State any deviation.

## Before finishing
Self-check touched files against the above, run the language's doc checker, fix warnings in touched files. Then pass the review gates in `git.md`.

## Strict mode
- Write code that passes the language's strict settings (see language rule) with zero warnings.
- Never suppress a warning or lint without an inline why-comment; use the narrowest scope (one line, not file).
- Never loosen existing compiler/linter/type-checker settings. If the project is less strict, still write strict-clean code; propose config changes, don't apply them unless asked.
