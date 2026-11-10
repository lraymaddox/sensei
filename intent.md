# Sensei — Intent

## What it is

Sensei is a personal engineering instructor. It was a folder of hand-written
HTML lessons; it becomes one app that holds the curriculum and makes new
lessons, each one narrated, with a chalkboard or whiteboard that draws in step
with the audio.

`MISSION.md` (who the learner is, the curriculum, the instructor directives)
and `LESSON-GUIDE.md` (what every lesson must contain) stay the source of truth
for how Sensei teaches. The engine's agents are prompted from them and the eval
gates check against them.

## Who it is for

One learner: a software engineer rebuilding math foundations by building real
projects. Single user on a home network. No accounts, no login.

## Where lessons come from

| Source | Input | Checked against |
|---|---|---|
| Sensei curriculum | One of the existing lessons | That lesson's own text |
| Research paper | PDF upload or arXiv / PDF link | The paper |
| New topic | A topic, or the next module in `MISSION.md` | Sandbox-run code and numbers; flagged "not source-verified" |

## What the learner gets

- **Library**: the curriculum by track and module, plus papers and topics.
- **Reading view**: the lesson as sections, concept cards, mental models,
  symbol tables, code with its real output, and a five-question quiz.
- **Narrated board view**: narration, board and transcript on one timeline;
  draw-along or full board; chalkboard or whiteboard; click to seek.
- **Tutor**: pause and ask; the answer is grounded in the lesson's source and
  can be drawn on the board.
- **Learning record**: quiz scores and finished lessons are saved, and a record
  per lesson is written in the shape of `learning-records/0001`.

## How lessons are made

An orchestrator (code, not a model) owns each lesson. It runs the specialists,
checks their work against the gates in `eval.md`, sends failures back with the
exact problems (two redo rounds each), and publishes with visible flags
whatever still fails. Every finished step is saved, so a restart resumes.

| Agent | Produces |
|---|---|
| Lesson planner | Source digest, objectives, sections, quiz |
| Narrator | Spoken script with board cues, audio, word timestamps |
| Board artist | Vector strokes for every cue |
| Code runner | Runs each Python snippet in a sandbox and records the real output |
| Judge | Faithfulness and teaching scores |
| Tutor | Answers at play time |

## Sensei's teaching rules, enforced

From `MISSION.md` and `LESSON-GUIDE.md`. The planner and narrator are told to
follow them; a gate checks each one.

- Every formula gets the five steps: symbol table, plain-English statement,
  step-by-step derivation, numerical example, one-line intuition.
- No symbol appears before it is defined.
- At least three mental models and two warning / key-insight boxes per lesson.
- Five quiz questions, each with an explanation.
- Code output is real. It comes from the sandbox or it is not shown.
- The lesson builds on what the learning records say is already known.

## Converting the existing lessons

The 34 HTML lessons are parsed, without a model, into the app's lesson format
and stored in Postgres. Nothing is reworded. A conversion report lists, per
lesson, what was carried over. The HTML files are removed only after you have
read that report and said so; they remain in git history either way.

A narrated board version of a converted lesson is generated on request, not
for all 34 up front.

## Decisions already made

- Providers are chosen per component (reader, planner, narrator, board, voice,
  quiz, tutor, judge): Anthropic, OpenAI, Google, OpenRouter for text;
  ElevenLabs, OpenAI, Google for voice; a no-key demo provider for trying it.
- The board is vector strokes from a text model; sync is pinned to word
  timestamps.
- Runs with `docker compose up`: the app, the official Postgres image, and a
  sandbox container for code with no network access. Published on port 8080.
- API keys stay on the server.
- Time and cost are reported, not capped.
- Work lands on `feature/*` branches per `RELEASING.md`.

## Open decisions

1. **Sandbox libraries.** NumPy only keeps the image small. The Track 2 and 3
   lessons use PyTorch, which adds roughly 1 GB even CPU-only.
2. **Sandbox limits.** Proposed: 20 s per snippet, 512 MB memory, no network,
   read-only filesystem except a scratch folder.
3. **Topic lessons.** With no source document, "faithful" can only mean the
   code ran, the numbers match the run, and the judge found no contradiction.
   Proposed: always carry the "not source-verified" flag.
4. **Learning records on disk.** Proposed: stored in Postgres and also written
   as markdown into `learning-records/` so the repo keeps the history.

## Not in this version

Accounts, sharing or video export, local models, image-model boards, spaced
review scheduling, hand-editing strokes, languages other than English.

## Done means

`docker compose up` starts the app. All 34 lessons appear in the library and
pass the conversion gate. One lesson from each source (curriculum lesson 0018,
"Attention Is All You Need", and one new topic) generates end to end and
passes every gate in `eval.md`.
