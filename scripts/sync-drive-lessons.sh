#!/usr/bin/env bash
# Copy audio lessons (name.html + name.opus) from Google Drive for Desktop into
# drive-lessons/, then restart the app so it loads them.
#
# Drive stays the source of truth: lessons deleted there are deleted here too.
# Set DRIVE_LESSONS_SRC if the Drive folder is somewhere else.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -z "${DRIVE_LESSONS_SRC:-}" ]]; then
  matches=("$HOME"/Library/CloudStorage/GoogleDrive-*/"My Drive/Audio Learning Lessons")
  DRIVE_LESSONS_SRC="${matches[0]}"
fi
if [[ ! -d "$DRIVE_LESSONS_SRC" ]]; then
  echo "Drive folder not found: $DRIVE_LESSONS_SRC" >&2
  echo "Is Google Drive for Desktop running? Or set DRIVE_LESSONS_SRC." >&2
  exit 1
fi

mkdir -p drive-lessons
rsync -a --delete --prune-empty-dirs --include='*/' --include='*.opus' --include='*.html' --exclude='*' \
  "$DRIVE_LESSONS_SRC/" drive-lessons/
echo "Synced $(find drive-lessons -name '*.opus' | wc -l | tr -d ' ') recordings from $DRIVE_LESSONS_SRC"

# The app reads the folder at startup.
if docker compose ps --status running --services 2>/dev/null | grep -qx app; then
  docker compose restart app
else
  echo "Sensei is not running; the lessons will load when it next starts."
fi
