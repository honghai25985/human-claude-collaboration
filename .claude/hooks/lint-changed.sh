#!/usr/bin/env bash
#
# Purpose:     PostToolUse hook. Lints the file Claude just edited and feeds
#              findings back to Claude so it fixes them before moving on.
# Registered:  .claude/settings.json -> hooks.PostToolUse, matcher
#              "Edit|MultiEdit|Write", timeout 120 s.
# Responsibilities:
#   - Map the edited file's extension to a fast linter in strict mode.
#   - Skip silently when a linter is not installed or not applicable.
#   Not responsible for: full builds, tests, or tsc (leave those to CI).
# Dependencies: jq or python3 (parse hook JSON). Optional linters: ruff, mypy,
#   clang-tidy, cargo clippy, project-local eslint, php, project-local
#   phpstan, ruby, project or configured rubocop, shellcheck, yamllint,
#   markdownlint-cli2.
# Satisfies: README "Contents"
# Constraints:
#   - Reads hook JSON on stdin. Exit 0 = pass; exit 2 = stderr goes to Claude.
#   - Must finish within the hook timeout; Rust lints the whole crate.

set -euo pipefail

# Exit code that makes Claude Code show stderr to Claude after a tool call.
readonly EXIT_FEEDBACK=2
# Directory holding compile_commands.json for clang-tidy. Override per repo.
readonly CPP_BUILD_DIR="${CLAUDE_LINT_CPP_BUILD_DIR:-build}"
# Project-local ESLint; a global one may not match the project's config.
readonly ESLINT_BIN="node_modules/.bin/eslint"
# Project-local PHPStan, installed by Composer.
readonly PHPSTAN_BIN="vendor/bin/phpstan"

#######################################
# Prints tool_input.file_path from the hook JSON.
# Globals:   None
# Arguments: None (reads JSON on stdin)
# Outputs:   File path on stdout; empty when the tool has no file path.
# Returns:   Non-zero when the input is not valid JSON.
#######################################
read_file_path() {
  if has jq; then
    jq -r '.tool_input.file_path // empty'
  else
    python3 -I -c 'import json, sys
print(json.load(sys.stdin).get("tool_input", {}).get("file_path", ""))'
  fi
}

#######################################
# Reports whether a command is on PATH.
# Globals:   None
# Arguments: $1 - command name.
# Outputs:   None
# Returns:   0 if found, 1 otherwise.
#######################################
has() {
  command -v "$1" >/dev/null 2>&1
}

#######################################
# Finds the Cargo.toml of the crate that holds a file.
# Globals:   None
# Arguments: $1 - path of a Rust file.
# Outputs:   Manifest path on stdout.
# Returns:   0 if found, 1 otherwise.
#######################################
find_cargo_manifest() {
  local dir
  dir="$(cd "$(dirname "$1")" && pwd)"
  while [[ "${dir}" != / ]]; do
    if [[ -f "${dir}/Cargo.toml" ]]; then
      printf '%s\n' "${dir}/Cargo.toml"
      return 0
    fi
    dir="$(dirname "${dir}")"
  done
  return 1
}

#######################################
# Runs PHPStan on one file. A file the project excludes is not a finding.
# Globals:   PHPSTAN_BIN
# Arguments: $1 - path of a PHP file.
# Outputs:   Findings on stdout.
# Returns:   0 when clean or excluded, 1 on findings.
#######################################
lint_phpstan() {
  local output
  # PHP's default memory_limit, 128M, can be too small for PHPStan.
  # Source: https://www.php.net/manual/en/ini.core.php#ini.memory-limit
  output="$("${PHPSTAN_BIN}" analyse --no-progress --error-format=raw \
    --memory-limit=1G "$1" 2>&1)" && return 0
  [[ "${output}" == *"No files found to analyse"* ]] && return 0
  printf '%s\n' "${output}"
  return 1
}

#######################################
# Runs the project's RuboCop on one file. A global one runs only when the
# project has a config, so other projects do not get its default style.
# Globals:   None
# Arguments: $1 - path of a Ruby file.
# Outputs:   Findings on stdout/stderr.
# Returns:   0 when clean or skipped, 1 on findings.
#######################################
lint_rubocop() {
  local -a cmd
  if [[ -x bin/rubocop ]]; then
    cmd=(bin/rubocop)
  # Two spaces mark a direct dependency, RuboCop or a plugin of it. "standard"
  # pulls RuboCop in indirectly.
  elif has bundle && grep -qsE '^  rubocop(-[a-z_-]+)?([ !]|$)' Gemfile.lock; then
    cmd=(bundle exec rubocop)
  elif has rubocop && [[ -f .rubocop.yml ]]; then
    cmd=(rubocop)
  else
    return 0
  fi
  # A version-manager shim or an uninstalled bundle cannot run: skip.
  "${cmd[@]}" --version >/dev/null 2>&1 || return 0
  # --force-exclusion keeps the project's excluded files excluded.
  "${cmd[@]}" --force-exclusion "$1" || return 1
}

#######################################
# Runs every applicable linter on one file. Keeps going after a failure so
# Claude sees all findings in one round.
# Globals:   CPP_BUILD_DIR, ESLINT_BIN, PHPSTAN_BIN
# Arguments: $1 - path of the edited file.
# Outputs:   Linter diagnostics on stdout/stderr.
# Returns:   0 when clean or skipped, 1 when any linter reported findings.
#######################################
lint_file() {
  local -r file="$1"
  local status=0

  case "${file}" in
    *.py | *.pyi)
      if has ruff; then ruff check --quiet "${file}" || status=1; fi
      if has mypy; then mypy --strict --no-error-summary "${file}" || status=1; fi
      ;;
    *.c | *.h | *.cc | *.cpp | *.cxx | *.hpp | *.hh | *.hxx)
      # clang-tidy needs real compile flags; guessing them causes false errors.
      if has clang-tidy && [[ -f "${CPP_BUILD_DIR}/compile_commands.json" ]]; then
        clang-tidy --quiet --warnings-as-errors='*' -p "${CPP_BUILD_DIR}" "${file}" || status=1
      fi
      ;;
    *.rs)
      # Clippy cannot lint a single file; it checks the enclosing crate.
      local manifest
      if has cargo && manifest="$(find_cargo_manifest "${file}")"; then
        cargo clippy --quiet --manifest-path "${manifest}" --all-targets -- -D warnings || status=1
      fi
      ;;
    *.js | *.mjs | *.cjs | *.jsx | *.ts | *.tsx | *.mts | *.cts)
      if [[ -x "${ESLINT_BIN}" ]]; then "${ESLINT_BIN}" --max-warnings=0 "${file}" || status=1; fi
      ;;
    *.php)
      if has php; then php -l "${file}" || status=1; fi
      if has php && [[ -x "${PHPSTAN_BIN}" ]]; then lint_phpstan "${file}" || status=1; fi
      ;;
    *.rb | *.rake | *.gemspec)
      if has ruby; then ruby -c "${file}" || status=1; fi
      lint_rubocop "${file}" || status=1
      ;;
    *.sh | *.bash)
      if has shellcheck; then shellcheck "${file}" || status=1; fi
      ;;
    *.yaml | *.yml)
      if has yamllint; then yamllint --strict "${file}" || status=1; fi
      ;;
    *.md)
      if has markdownlint-cli2; then markdownlint-cli2 "${file}" || status=1; fi
      ;;
    *) ;;
  esac
  return "${status}"
}

#######################################
# Entry point.
# Globals:   CLAUDE_PROJECT_DIR (set by Claude Code)
# Arguments: None
# Outputs:   Findings on stderr.
# Returns:   0 on pass/skip; EXIT_FEEDBACK with findings on stderr.
#######################################
main() {
  cd "${CLAUDE_PROJECT_DIR:-.}"
  local file
  file="$(read_file_path)"
  [[ -n "${file}" && -f "${file}" ]] || return 0

  local output
  if ! output="$(lint_file "${file}" 2>&1)"; then
    printf 'Lint findings in %s. Fix them before continuing:\n%s\n' "${file}" "${output}" >&2
    return "${EXIT_FEEDBACK}"
  fi
}

main "$@"
