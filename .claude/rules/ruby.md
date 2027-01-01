---
paths: "**/*.{rb,rake,gemspec}"
---
# Ruby

- Follow the community Ruby Style Guide. Header comment at the top of the file; YARD tags (`@param`, `@return`, `@raise`).
- Constants: `UPPER_SNAKE`, frozen when mutable.
- Errors: never `rescue Exception`; no bare or empty `rescue`; rescue the narrowest class.
- Resources: block forms such as `File.open(path) do |f|`. No monkey patches outside one named, documented module.
- Security: no `eval`, `send` or `constantize` on untrusted input; parameterized queries; `YAML.safe_load`, never `Marshal.load` on untrusted data.
- Check: `rubocop`, the project's tests (`rspec` or `rake test`), `bundle-audit` when installed, `yard stats --list-undoc`.
- Strict: `# frozen_string_literal: true` in every file; RuboCop `Metrics` cops on. `# rubocop:disable` only for named cops, with a reason.
