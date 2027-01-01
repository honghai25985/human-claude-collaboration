---
paths: "**/*.{yaml,yml,toml,ini,cfg,conf,json}"
---
# Config files
- YAML/TOML/INI: `#` header block — purpose, consumer, owner/schema, constraints.
- `#` above non-obvious keys: unit, valid range, default, who reads it.
- YAML anchors only when the same value repeats.
- JSON has no comments: document in a JSON Schema `description` or an adjacent README.
- Check: `yamllint` (syntax only; review headers manually).
- Strict: `yamllint --strict`; validate JSON/YAML against its schema when one exists.
