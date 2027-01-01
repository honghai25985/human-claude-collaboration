---
paths: "**/*.{py,pyi}"
---
# Python
- Module docstring as the file header; Google-style docstrings (`Args:`, `Returns:`, `Raises:`).
- Type hints on every function. Avoid `Any`; give a reason where it is unavoidable.
- Constants: `UPPER_SNAKE` with `typing.Final`; `enum.Enum` for sets.
- Errors: no bare `except:`; catch the narrowest type; chain with `raise ... from`.
- Resources: context managers. No mutable default arguments.
- Check: `ruff check`, `ruff format --check`, `mypy`, `pytest`.
- Strict: `mypy --strict`; `ruff` rules for docstrings (`D`) and complexity (`C90`, `PL`). `# noqa` and `# type: ignore` only with a code and a reason.
