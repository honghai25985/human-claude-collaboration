# Design rules

Thresholds below are defaults; project lint config overrides them.

## Lean
Restraint (YAGNI, minimal diff, no speculative code) comes from ponytail. In addition:
- Delete dead code, unused imports/params, and commented-out code you touch.
- Duplicate logic: extract when copies change for the same reason (by the 3rd copy at latest).

## Clean
- One job per function; aim ≤ 40 lines, ≤ 3 nesting levels, ≤ 4 params (else a struct/options object), cyclomatic complexity ≤ 10.
- Early returns over nested conditionals. Intent-revealing names; no non-standard abbreviations.
- Pure core, I/O at the edges. Depend on interfaces only at module/IO boundaries.
- Fail fast; handle errors where something can act on them; never swallow.

## Design patterns — needs-driven
Use a pattern only when a present force requires it, and name it in a comment with that force (e.g. `// Strategy: export format chosen at runtime`).

| Force present now | Pattern |
|---|---|
| Behavior varies, chosen at runtime | Strategy (function map/closure first) |
| Complex or conditional construction | Builder / Factory |
| Incompatible interface to integrate | Adapter |
| Cross-cutting add-on (retry, cache, log) | Decorator / middleware |
| Behavior depends on > 3 states | State machine (enum + transition table) |
| One event, many listeners | Observer / callback list |
| Resource acquire/release | RAII / context manager / `Drop` / `using` |
| I/O must be swappable for tests | Constructor dependency injection |

- Language idioms over GoF ceremony: closures over one-method classes, enums/sum types over class hierarchies, composition over inheritance.
- No Singletons (inject instead). No interface/abstract base with one implementation unless it is a test or I/O seam.

## Before finishing
Does every abstraction have ≥ 2 users or serve a test seam? Is every pattern justified by a present force?
