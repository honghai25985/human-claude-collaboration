---
paths: "**/*.{c,h,cc,cpp,cxx,hpp,hh,hxx}"
---
# C and C++
- Doxygen `@file` header and `/** */` item docs (`@param`, `@return`, ownership, thread safety).
- Ownership: RAII and smart pointers in C++; no naked `new` or `delete`. In C, document who frees each pointer.
- Constants: `constexpr` or `enum class` in C++; `static const` or `enum` in C. Macros only when nothing else works.
- No C-style casts in C++. Check every return value that reports an error.
- Bound every buffer access; no `strcpy`, `sprintf` or `gets`.
- Check: `clang-format`, `clang-tidy` (needs `compile_commands.json`), the test suite.
- Strict: `-Wall -Wextra -Wpedantic -Wconversion -Wshadow`, with `-Werror` in CI only. `NOLINT` only per line, with the check name and a reason.
