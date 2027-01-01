---
paths: "**/*.php"
---
# PHP

- Follow PER Coding Style. File header as a `/** */` block after `<?php`; PHPDoc (`@param`, `@return`, `@throws`) where native types cannot say enough.
- Native types on every parameter, return and property. Avoid `mixed`; give a reason where it is unavoidable.
- Constants: `UPPER_SNAKE` class constants; `enum` for sets.
- Errors: no `@` suppression, no empty `catch`; catch the narrowest type; keep the cause as `previous`. Compare with `===`.
- Security: prepared statements for SQL, escape output for its context, `password_hash()` for passwords, never `eval` or `unserialize` untrusted data.
- Check: `php -l`, `phpstan analyse`, the project's formatter (`php-cs-fixer` or `phpcs`), `phpunit`.
- Strict: `declare(strict_types=1);` in every file; PHPStan `level: max`, set in `phpstan.neon` (the lint hook passes no level). `@phpstan-ignore` only with an identifier and a reason.
