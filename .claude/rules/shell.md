---
paths: **/*.{sh,bash,zsh}
---
# Shell
- Google Shell Style. Header: `#` block after the shebang.
- Function `#` block: `Globals:`, `Arguments:`, `Outputs:`, `Returns:`.
- Constants: `readonly UPPER_SNAKE=…` with a `#` comment for non-obvious values.
- Strict: `set -euo pipefail` after the header; quote every expansion; `shellcheck` clean.
