#!/usr/bin/env bash
#
# Copy the collaboration bundle (.claude/, CLAUDE.md, AGENTS.md,
# .markdownlint.json) into a project directory.
#
# Usage: deploy.sh [--draft] PROJECT_DIR
#        deploy.sh -h | --help
#   --draft  let `claude` fill in AGENTS.md from the project's files. This
#            sends the files it reads to the model and costs tokens.
#
# Satisfies: README "Phase 0".
# Existing files are never overwritten, except an untouched AGENTS.md template
# under --draft. A deleted bundle file comes back on the next run. Only files
# tracked by git in this repository are copied, so local settings stay behind.

set -euo pipefail
# A user's CDPATH would send a relative `cd` to another folder.
unset CDPATH

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
readonly SOURCE_DIR

#######################################
# Print the help text.
# Outputs:
#   Usage, options and behavior on stdout.
#######################################
usage() {
  cat <<'HELP'
Usage: deploy.sh [--draft] PROJECT_DIR
       deploy.sh -h | --help

Copy .claude/, CLAUDE.md, AGENTS.md and .markdownlint.json into PROJECT_DIR.
Files with your content are never overwritten; merge the kept files by hand.
Running it again restores bundle files you deleted.

Options:
  --draft     Let claude fill in AGENTS.md when it is missing or still the
              template. Needs claude 2.1.248 or later. The files claude reads
              go to the model, and the run costs tokens.
  -h, --help  Show this help and exit.

Exit status: 0 on success, non-zero on a bad argument or a failed step.
HELP
}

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
# Stop if a folder the bundle writes into is a symbolic link, which would put
# files outside the project.
# Arguments:
#   Target directory.
#   Bundle file paths, one per line.
# Returns:
#   Exits with status 1 on a linked folder.
#######################################
refuse_linked_folders() {
  local target="$1" file folder
  while IFS= read -r file; do
    folder="${file}"
    while [[ "${folder}" == */* ]]; do
      folder="${folder%/*}"
      [[ ! -L "${target}/${folder}" ]] ||
        die "${target}/${folder} is a symbolic link; nothing was copied"
    done
  done <<<"$2"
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
  local target="$1" files file tmp
  files="$(git -C "${SOURCE_DIR}" ls-files \
    .claude CLAUDE.md AGENTS.md .markdownlint.json)"
  [[ -n "${files}" ]] || die "git tracks no bundle files in ${SOURCE_DIR}"
  refuse_linked_folders "${target}" "${files}"
  while IFS= read -r file; do
    if [[ -e "${target}/${file}" || -L "${target}/${file}" ]]; then
      echo "kept existing ${file}"
      continue
    fi
    mkdir -p "$(dirname "${target}/${file}")"
    # Rename after copying, so an interrupted run leaves no partial file.
    # mktemp creates a new file, so no existing file or link is written to.
    tmp="$(mktemp "${target}/${file}.XXXXXX")"
    cp -p "${SOURCE_DIR}/${file}" "${tmp}"
    mv "${tmp}" "${target}/${file}"
  done <<<"${files}"
}

#######################################
# Replace the AGENTS.md template with a draft written by claude. Claude gets
# read-only tools and this script writes the file. --restricted ignores the
# project's and the user's settings files, so their `env` and `apiKeyHelper`
# do not run. It needs Claude Code 2.1.248 or later, as stated in
# https://code.claude.com/docs/en/cli-reference. --safe-mode turns off
# CLAUDE.md, hooks and plugins.
# Globals:
#   SOURCE_DIR
# Arguments:
#   Target directory.
# Outputs:
#   A line saying the draft was written.
# Returns:
#   Exits with status 1 and keeps the template if no usable draft comes back.
#######################################
draft_agents() {
  local target="$1" draft prompt
  command -v claude >/dev/null ||
    die "claude is not installed; AGENTS.md is the template"
  prompt="Read this project and fill in the template below as its AGENTS.md. \
Write only what an agent would otherwise guess wrong. State only what the \
files \
show, and keep the <placeholder> where they do not. Never copy secret values. \
Describe the project, not the current state of this checkout. \
Reply with the file content only, starting with its '# ' heading.

$(<"${SOURCE_DIR}/AGENTS.md")"
  draft="$(cd "${target}" && claude --print \
    --restricted --strict-mcp-config --safe-mode \
    --tools "Read,Glob,Grep" --no-session-persistence <<<"${prompt}")" ||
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
#   [--draft] PROJECT_DIR, or -h | --help
# Outputs:
#   Progress and next steps.
# Returns:
#   Non-zero on bad arguments or a failed step.
#######################################
main() {
  local draft=0 target
  while [[ "${1:-}" == -* ]]; do
    case "$1" in
      -h | --help)
        usage
        return 0
        ;;
      --draft) draft=1 ;;
      *) die "unknown option: $1 (see deploy.sh --help)" ;;
    esac
    shift
  done
  [[ $# -eq 1 ]] || die "expected one PROJECT_DIR (see deploy.sh --help)"
  [[ -d "$1" ]] || die "not a directory: $1"
  target="$(cd -- "$1" && pwd -P)"
  [[ "${target}" != "${SOURCE_DIR}" ]] || die "the target is this repository"

  copy_bundle "${target}"
  if ((draft)); then
    # Only an untouched template is replaced, so a failed draft can be retried.
    if [[ ! -L "${target}/AGENTS.md" ]] &&
      cmp -s "${SOURCE_DIR}/AGENTS.md" "${target}/AGENTS.md"; then
      draft_agents "${target}"
    else
      echo "no draft: AGENTS.md already has its own content"
    fi
  fi

  echo "Next: merge any kept file by hand, add CLAUDE.local.md to .gitignore,"
  echo "delete unused language rules, then follow Phase 0 in the guide."
}

main "$@"
