#!/usr/bin/env bash
# Install the spec-driven skills for one or more coding agents by symlinking
# (default) or copying each skill folder into the agent's skills directory.
#
# Usage:
#   ./install.sh [--copy] [--project] <agent>...
#
# Agents: claude, codex, antigravity, opencode, all
#   --project  install into the current project (./.claude/skills or ./.agents/skills)
#              instead of your home directory
#   --copy     copy files instead of symlinking (symlinks follow `git pull`)

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="$REPO_DIR/skills"
MODE="link"
SCOPE="user"
AGENTS=()

usage() {
  sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

for arg in "$@"; do
  case "$arg" in
    --copy) MODE="copy" ;;
    --project) SCOPE="project" ;;
    -h|--help) usage 0 ;;
    claude|codex|antigravity|opencode) AGENTS+=("$arg") ;;
    all) AGENTS+=(claude codex antigravity opencode) ;;
    *) echo "Unknown option or agent: $arg" >&2; usage 1 ;;
  esac
done

[ ${#AGENTS[@]} -eq 0 ] && usage 1

target_dir() {
  local agent="$1"
  if [ "$SCOPE" = "project" ]; then
    case "$agent" in
      claude) echo "$PWD/.claude/skills" ;;
      *) echo "$PWD/.agents/skills" ;;   # read by Codex, Antigravity and OpenCode
    esac
  else
    case "$agent" in
      claude) echo "$HOME/.claude/skills" ;;
      codex) echo "$HOME/.agents/skills" ;;
      antigravity) echo "$HOME/.gemini/antigravity-cli/skills" ;;
      opencode) echo "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills" ;;
    esac
  fi
}

declare -A DONE=()
for agent in "${AGENTS[@]}"; do
  dest="$(target_dir "$agent")"
  if [ -n "${DONE[$dest]:-}" ]; then
    echo "$agent: already installed in $dest"
    continue
  fi
  mkdir -p "$dest"
  for skill in "$SKILLS_DIR"/*/; do
    name="$(basename "$skill")"
    target="$dest/$name"
    if [ -e "$target" ] || [ -L "$target" ]; then
      if [ -L "$target" ] && [ "$(readlink "$target")" = "${skill%/}" ]; then
        continue
      fi
      echo "  skip $name: $target already exists (remove it to reinstall)" >&2
      continue
    fi
    if [ "$MODE" = "copy" ]; then
      cp -R "${skill%/}" "$target"
    else
      ln -s "${skill%/}" "$target"
    fi
  done
  DONE[$dest]=1
  echo "$agent: skills installed in $dest ($MODE)"
done
