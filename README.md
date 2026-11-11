# Sensei

A personal engineering instructor: a curriculum of lessons plus an engine that
turns a curriculum lesson, a research paper or a topic into a written lesson
and a narrated one, with a board that draws in step with the audio.

- `MISSION.md`, `LESSON-GUIDE.md`: how Sensei teaches.
- `intent.md`, `eval.md`: what the app is and what "good" means.

## Run

```bash
docker compose up --build
```

Open http://localhost:3100, or `http://<this-machine-ip>:3100` from another
device on the same network (`SENSEI_PORT=xxxx` changes the port). The first build downloads PyTorch for the code
sandbox and takes a while; `SANDBOX_WITH_TORCH=0 docker compose up --build`
skips it.

1. **Models**: paste API keys, save, then choose a provider and model for each
   component. Or press **Use the demo provider for everything** to try the app
   with no keys (placeholder lessons, silent audio).
2. **Lessons**: the curriculum is listed by track. Open a lesson to read it and
   take its quiz; your score and a learning record are saved. **Generate**
   makes its narrated board version.
3. **New lesson**: upload a paper, paste a paper link, or type a topic.

Keys can also go in a `.env` file (see `.env.example`). Data lives in two
Docker volumes, `lesson-db` and `lesson-data`. Learning records are also
written to `learning-records/`.

**Audio lessons from Google Drive.** Recorded lessons kept in the Drive folder
`Audio Learning Lessons` (a page and an `.opus` recording per lesson) appear
in the library under **Audio lessons**. Run `scripts/sync-drive-lessons.sh` on
the computer that runs Sensei to copy them into `drive-lessons/` and reload
the app. It also makes an `.m4a` copy of each recording with ffmpeg, because
iPhones cannot play Opus. It needs Google Drive for Desktop; the folder is
about 3 GB with the copies and is not committed.

While a recording plays, the passage being spoken is highlighted on the page
and kept in view (**Follow along** turns the scrolling off). The timing comes
from transcribing each recording once with `mlx_whisper` during the sync and
matching the transcript to the page; the results are saved beside the
recording, so only new recordings are transcribed on later syncs.

## Layout

| Path | What |
|---|---|
| `curriculum/` | The 34 curriculum lessons as JSON, plus `conversion-report.json` |
| `lessons/`, `assets/` | The original HTML lessons (kept until their removal is confirmed) |
| `learning-records/` | One markdown record per finished lesson |
| `app/agents.py` | Orchestrator and specialists: planner, writer, narrator, board artist |
| `app/evals.py` | Judge, tutor, the per-lesson eval report, offline eval CLI |
| `app/lessondoc.py` | The written-lesson format and the Sensei protocol checks |
| `app/convert.py`, `app/curriculum.py` | HTML to lesson conversion and its checks |
| `app/sandbox.py`, `sandbox/` | Client and container that run lesson code |
| `app/learner.py` | Learner profile and learning records |
| `app/drive.py`, `scripts/sync-drive-lessons.sh` | Audio lessons synced from Google Drive |
| `app/align.py`, `app/static/follow.js` | Follow-along timing for recordings, and the highlighting in the lesson page |
| `app/board.py` | Board geometry, cue timeline, sync checks |
| `app/providers.py`, `app/mock.py` | Model and voice providers; the no-key demo provider |
| `app/static/` | Library, reading view, player, reports, model settings |

## Commands

```bash
python -m app.curriculum                                   # re-convert lessons/*.html and rewrite the report
docker compose exec app python -m app.evals <id> --tutor   # re-judge a finished lesson
pip install -r requirements.txt && python -m pytest tests -q
```
