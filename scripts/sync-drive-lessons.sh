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

# iPhones cannot play Opus, so each recording also gets an AAC copy (.m4a), which the app prefers.
to_m4a() {
  local opus="$1" m4a="${1%.opus}.m4a"
  [[ "$m4a" -nt "$opus" ]] && return 0
  # Written under another name first, so an interrupted run never leaves a half-made .m4a behind.
  ffmpeg -nostdin -loglevel error -y -i "$opus" -vn -c:a aac -b:a "$M4A_BITRATE" -movflags +faststart -f mp4 "$m4a.part" \
    && mv "$m4a.part" "$m4a"
}
export -f to_m4a
export M4A_BITRATE="${M4A_BITRATE:-64k}"
if command -v ffmpeg >/dev/null; then
  find drive-lessons -name '*.m4a' -print0 | while IFS= read -r -d '' m4a; do
    [[ -f "${m4a%.m4a}.opus" ]] || rm "$m4a"  # its recording was deleted in Drive
  done
  find drive-lessons -name '*.opus' -print0 | xargs -0 -n 1 -P "${M4A_JOBS:-4}" bash -c 'to_m4a "$1"' _
  echo "$(find drive-lessons -name '*.m4a' | wc -l | tr -d ' ') recordings have an .m4a copy"
else
  echo "ffmpeg is not installed, so recordings stay Opus and will not play on iPhones (brew install ffmpeg)." >&2
fi

# The app reads the folder at startup.
if docker compose ps --status running --services 2>/dev/null | grep -qx app; then
  docker compose restart app
else
  echo "Sensei is not running; the lessons will load when it next starts."
fi
