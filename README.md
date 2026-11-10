# Sensei

A personal engineering instructor: a curriculum of lessons plus an engine that
turns a lesson, a research paper or a topic into a narrated lesson with a board
that draws in step with the audio.

- `MISSION.md`, `LESSON-GUIDE.md`: how Sensei teaches.
- `intent.md`, `eval.md`: what the app is and what "good" means.
- `lessons/`, `assets/`, `learning-records/`: the original hand-written lessons.
- `app/`, `tests/`, `Dockerfile`, `docker-compose.yml`: the lesson engine.

## Status

The engine currently makes lessons from research papers only. Curriculum
lessons, topic lessons, the code sandbox, lesson conversion and learning
records are specified in `intent.md` and not built yet.

## Run

```bash
docker compose up --build
```

Open http://localhost:8080. On **Models**, paste API keys and choose a provider
per component, or press **Use the demo provider for everything** to try it with
no keys (placeholder lessons, silent audio).

## Tests

```bash
pip install -r requirements.txt && python -m pytest tests -q
```
