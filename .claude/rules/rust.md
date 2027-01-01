---
paths: "**/*.rs"
---
# Rust
- `//!` header, `///` items.
- Sections: `# Errors`, `# Panics`, `# Safety` (mandatory on every `unsafe fn`), `# Thread safety`, `# Examples` on public API.
- Constants: `const`; `static` only for fixed address / interior mutability; `enum` for sets. Document with `///`.
- rustdoc on every file, function, type and constant, public and internal. `# Examples` is not needed in internal developer tools.
- Check: `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test`.
- Strict: every crate inherits `[workspace.lints]`; never `#![deny(warnings)]` (breaks on compiler upgrades). `#[allow(...)]` only per item, with a reason.
- Lean check: clippy `cognitive_complexity`, `too_many_arguments`, `too_many_lines`; `cargo machete` for unused deps.
