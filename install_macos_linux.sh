#!/usr/bin/env bash
# One-click installer for macOS / Linux (Antigravity / Claude Code / Codex)
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_ROOT="${HOME}/.agents/skills"

mkdir -p "${TARGET_ROOT}"

for SKILL in academic-revision-sync academic-docx-publish-audit; do
  SRC="${REPO_DIR}/${SKILL}"
  DST="${TARGET_ROOT}/${SKILL}"
  if [ ! -d "${SRC}" ]; then
    echo "[ERROR] Source skill folder not found: ${SRC}" >&2
    exit 1
  fi
  rm -rf "${DST}"
  cp -R "${SRC}" "${DST}"
  echo "[OK] Installed ${SKILL} -> ${DST}"
done

echo ""
echo "Done! Open a new chat in your AI assistant to use both skills."
echo "Optional Python deps for Word export: pip install python-docx pillow"
