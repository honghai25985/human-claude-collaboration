---
paths: "**/*.{js,mjs,cjs,jsx,ts,tsx,mts,cts}"
---
# JavaScript and TypeScript
- `@file` header; TSDoc in TypeScript, JSDoc with types in JavaScript.
- TypeScript: no `any` (use `unknown` and narrow), no non-null `!`, no unchecked `as` on external data.
- `const` by default, never `var`. Literal unions or `as const` objects for sets.
- Await or return every promise; never leave a rejection unhandled.
- Validate external data at runtime; types do not check it.
- Check: `eslint`, `prettier --check`, `tsc --noEmit`, the test suite.
- Strict: `"strict": true`; ESLint `complexity`, `max-depth`, `max-params`, `max-lines-per-function`. `eslint-disable` and `@ts-expect-error` only per line, with a reason; never `@ts-ignore`.
