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

# Files made here from a recording are removed when the recording was deleted in Drive.
for made in m4a transcript.json cues.json; do
  find drive-lessons -name "*.$made" -print0 | while IFS= read -r -d '' file; do
    [[ -f "${file%."$made"}.opus" ]] || rm "$file"
  done
done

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
  find drive-lessons -name '*.opus' -print0 | xargs -0 -n 1 -P "${M4A_JOBS:-4}" bash -c 'to_m4a "$1"' _
  echo "$(find drive-lessons -name '*.m4a' | wc -l | tr -d ' ') recordings have an .m4a copy"
else
  echo "ffmpeg is not installed, so recordings stay Opus and will not play on iPhones (brew install ffmpeg)." >&2
fi

# Follow-along highlighting needs to know when each passage is spoken. Each recording is
# transcribed once (kept as name.transcript.json) and then matched to the words of its page.
WHISPER_MODEL="${WHISPER_MODEL:-mlx-community/whisper-base.en-mlx}"
if command -v mlx_whisper >/dev/null; then
  scratch="$(mktemp -d)"
  trap 'rm -rf "$scratch"' EXIT
  find drive-lessons -name '*.opus' -print0 | while IFS= read -r -d '' opus; do
    transcript="${opus%.opus}.transcript.json"
    [[ "$transcript" -nt "$opus" ]] && continue
    # mlx_whisper cuts the output name at its last dot, and lesson names contain dots, so it
    # writes to a fixed name that is then moved into place.
    if mlx_whisper "$opus" --model "$WHISPER_MODEL" --language en --condition-on-previous-text False \
        --verbose False --output-format json --output-dir "$scratch" --output-name out </dev/null >/dev/null 2>"$scratch/err"; then
      mv "$scratch/out.json" "$transcript"
    else
      echo "Could not transcribe $opus: $(tail -1 "$scratch/err")" >&2
    fi
  done
  echo "$(find drive-lessons -name '*.transcript.json' | wc -l | tr -d ' ') recordings have a transcript"
  python3 -m app.align drive-lessons
else
  echo "mlx_whisper is not installed, so new recordings get no follow-along highlighting (pip install mlx-whisper)." >&2
fi

# The app reads the folder at startup.
if docker compose ps --status running --services 2>/dev/null | grep -qx app; then
  docker compose restart app
else
  echo "Sensei is not running; the lessons will load when it next starts."
fi
