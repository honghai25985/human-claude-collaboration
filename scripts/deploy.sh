#!/usr/bin/env bash
#
# Copy the collaboration bundle (.claude/, CLAUDE.md, AGENTS.md,
# .markdownlint.json) into a project directory.
#
# Usage: deploy.sh [--draft] PROJECT_DIR
#   --draft  let `claude` fill in AGENTS.md from the project's files. This
#            sends the files it reads to the model and costs tokens.
#
# Existing files are never overwritten. Only files tracked by git in this
# repository are copied, so local settings stay behind.

set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
readonly SOURCE_DIR

#######################################
# Print a message to stderr and stop.
# Arguments:
#   Message.
# Outputs:
#   The message on stderr.
# Returns:
#   Exits with status 1.
#######################################
die() {
  echo "deploy: $*" >&2
  exit 1
}

#######################################
# Copy the bundle files that the target does not have yet.
# Globals:
#   SOURCE_DIR
# Arguments:
#   Target directory.
# Outputs:
#   One line for each existing file that is kept.
# Returns:
#   Non-zero if a file cannot be listed or copied.
#######################################
copy_bundle() {
  local target="$1" files file
  files="$(git -C "${SOURCE_DIR}" ls-files .claude CLAUDE.md AGENTS.md .markdownlint.json)"
  while IFS= read -r file; do
    if [[ -e "${target}/${file}" || -L "${target}/${file}" ]]; then
      echo "kept existing ${file}"
      continue
    fi
    mkdir -p "$(dirname "${target}/${file}")"
    cp -p "${SOURCE_DIR}/${file}" "${target}/${file}"
  done <<<"${files}"
}

#######################################
# Replace the AGENTS.md template with a draft written by claude. Claude gets
# read-only tools and no project customizations; this script writes the file.
# Arguments:
#   Target directory.
# Outputs:
#   A line saying the draft was written.
# Returns:
#   Exits with status 1 and keeps the template if no usable draft comes back.
#######################################
draft_agents() {
  local target="$1" draft prompt
  command -v claude >/dev/null || die "claude is not installed; AGENTS.md is the template"
  prompt="Read this project and fill in the template below as its AGENTS.md. \
Write only what an agent would otherwise guess wrong. State only what the files \
show, and keep the <placeholder> where they do not. Never copy secret values. \
Describe the project, not the current state of this checkout. \
Reply with the file content only, starting with its '# ' heading.

$(<"${SOURCE_DIR}/AGENTS.md")"
  draft="$(cd "${target}" && claude --print --safe-mode --tools "Read,Glob,Grep" \
    --no-session-persistence <<<"${prompt}")" ||
    die "claude failed; AGENTS.md is the template: ${draft}"
  [[ "${draft}" == "# "* ]] ||
    die "claude returned no draft; AGENTS.md is the template: ${draft}"
  printf '%s\n' "${draft}" >"${target}/AGENTS.md"
  echo "drafted AGENTS.md: check every line before you commit it"
}

#######################################
# Parse arguments, copy the bundle and optionally draft AGENTS.md.
# Globals:
#   SOURCE_DIR
# Arguments:
#   [--draft] PROJECT_DIR
# Outputs:
#   Progress and next steps.
# Returns:
#   Non-zero on bad arguments or a failed step.
#######################################
main() {
  local draft=0 target had_agents=0
  if [[ "${1:-}" == "--draft" ]]; then
    draft=1
    shift
  fi
  [[ $# -eq 1 ]] || die "usage: deploy.sh [--draft] PROJECT_DIR"
  [[ -d "$1" ]] || die "not a directory: $1"
  target="$(cd "$1" && pwd -P)"
  [[ "${target}" != "${SOURCE_DIR}" ]] || die "the target is this repository"

  [[ -e "${target}/AGENTS.md" || -L "${target}/AGENTS.md" ]] && had_agents=1
  copy_bundle "${target}"
  if ((draft && !had_agents)); then
    draft_agents "${target}"
  fi

  echo "Next: merge any kept file by hand, add CLAUDE.local.md to .gitignore,"
  echo "delete unused language rules, then follow Phase 0 in the guide."
}

main "$@"
