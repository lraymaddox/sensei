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
and saved as `curriculum/NNNN-name.json`. Nothing is reworded. The app loads
those files into Postgres at startup, so the repo stays the source of truth and
the database can always be rebuilt from it. `curriculum/conversion-report.json`
records, per lesson, what was carried over; the app shows it under
"Conversion report".

A narrated board version of a curriculum lesson is generated on request, not
for all 34 up front.

## Decisions already made

- Providers are chosen per component (reader, planner, writer, narrator, board,
  voice, quiz, tutor, judge): Anthropic, OpenAI, Google, OpenRouter for text;
  ElevenLabs, OpenAI, Google for voice; a no-key demo provider for trying it.
- The board is vector strokes from a text model; sync is pinned to word
  timestamps.
- Runs with `docker compose up`: the app, the official Postgres image, and a
  sandbox container for code. Published on port 8080.
- API keys stay on the server.
- Time and cost are reported, not capped.
- Work lands on `feature/*` branches per `RELEASING.md`.

### Sandbox libraries: NumPy, scikit-learn, SymPy and PyTorch (CPU)

| Option | For | Against |
|---|---|---|
| NumPy only | Small image, fast build | 16 of the 34 lessons import PyTorch and 10 import scikit-learn, so most of Tracks 2 to 4 could not show real output |
| **Everything the curriculum imports** | Every track can run its code; matches "real code, real output" | About 1 GB larger image and a slow first build |

PyTorch lives only in the sandbox image, so the app image stays small. Set
`SANDBOX_WITH_TORCH=0` to build without it.

### Sandbox limits: 60 s and 1 GB per snippet, no network, read-only

| Option | For | Against |
|---|---|---|
| 20 s, 512 MB (first proposal) | Tight; a runaway snippet costs little | Importing PyTorch and running a few training steps does not fit, so valid lessons would be flagged |
| **60 s, 1 GB** | Fits a small training loop; still bounded | A bad snippet can hold a worker for a minute |
| No limits | Never rejects a lesson | Model-written code could hang or exhaust the machine |

The sandbox sits on an internal-only Docker network (no internet, no route to
the database), runs as an unprivileged user with all capabilities dropped, has
a read-only filesystem and a 256 MB scratch folder wiped after every run. The
app itself never executes lesson code.

### Topic lessons: always flagged "not source-verified"

| Option | For | Against |
|---|---|---|
| Treat like a paper lesson | Clean report | Claims a check that did not happen: there is no document to verify against |
| **Always flag** | Honest; numbers still have to come from a sandbox run and the judge still looks for contradictions | The faithfulness gate can never show a full pass for a topic lesson |
| Block topic lessons | Nothing unverified is shown | Removes the feature that extends the curriculum |

### Removing the HTML lessons: only after you confirm

| Option | For | Against |
|---|---|---|
| Delete in the same change | One step | You would not have seen the converted lessons or the report first |
| **Keep until you confirm** | You can compare both; removal is then one small commit | Two copies of the curriculum exist for a while |
| Keep both forever | No risk | Two sources of truth that drift apart |

### Learning records: Postgres plus a markdown copy in the repo

| Option | For | Against |
|---|---|---|
| Postgres only | Simple | Records vanish with the database volume and are invisible in the repo |
| Markdown only | Human-readable history | Awkward to query; the planner needs them at generation time |
| **Both** | The planner reads Postgres; `learning-records/` keeps a readable history | Two places to keep in step |

A record file is never overwritten: a second attempt at the same lesson is
saved next to the first with a timestamp.

## Not in this version

Accounts, sharing or video export, local models, image-model boards, spaced
review scheduling, hand-editing strokes, languages other than English.

## Done means

`docker compose up` starts the app. All 34 lessons appear in the library and
pass the conversion gate. One lesson from each source (curriculum lesson 0018,
"Attention Is All You Need", and one new topic) generates end to end and
passes every gate in `eval.md`.
