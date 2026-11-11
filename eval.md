# Sensei — Eval

What "good" means, and how it is checked. The same checks run inside the
orchestrator during generation and in the offline eval before a release.

## Test set

| Source | Item |
|---|---|
| Curriculum | Lesson 0018, The Attention Mechanism |
| Paper | "Attention Is All You Need" (Vaswani et al., 2017) |
| Topic | One module from `MISSION.md` not yet written |
| Conversion | All 34 existing HTML lessons |

Standard length, chalkboard, the learner in `MISSION.md`.

## Gates (pass / fail)

A lesson is good only if every gate that applies to it passes. A gate that
still fails after two redo rounds does not block the lesson; the failing
sections are flagged in the player and listed in the report.

### 1. Faithful to the source

| Check | How | Pass |
|---|---|---|
| Every factual claim in the narration is supported by the source | LLM judge, claim by claim, quoting the passage | 100% supported; 0 contradicted |
| Every number and equation matches the source or a sandbox run | Deterministic match, judge for notation variants | 100% |
| Quiz answers marked correct are correct | LLM judge with quoted passage | 100% |
| Tutor answers cite a passage that exists and supports the answer | 10 fixed questions, LLM judge | 9 of 10; 0 contradicted |

Topic lessons have no source document: claims are checked for contradiction
only, numbers must come from a sandbox run, and the lesson always carries the
"not source-verified" flag.

### 2. Board stays in sync

Deterministic, from the stored timeline.

| Check | Pass |
|---|---|
| Each cue starts within 300 ms of its trigger word | 95% of cues; none over 1 s |
| Every cue mark has strokes, and every stroke group has a cue | 100% |
| Longest stretch of narration with nothing new on the board | 20 s or less |
| A cue finishes drawing before the next starts | 100% |
| Strokes stay inside the board and labels do not overlap | 100% |
| Seeking shows the same board as playing through | 100% |

### 3. Teaches the Sensei way

Deterministic structure checks:

| Check | Pass |
|---|---|
| Every formula has all five protocol steps | 100% of formulas |
| No symbol is used before its symbol-table entry | 0 violations |
| Mental models per lesson | 3 or more |
| Warning / key-insight boxes per lesson | 2 or more |
| Quiz questions, each with an explanation | Exactly 5 |
| Spoken length within 20% of the chosen length | Yes |

LLM judge, 1 to 5 per item with a one-line reason; pass is 4 or higher on each:

- Objectives are all covered, and each has a quiz question.
- Every concept is introduced before it is used.
- Level fits the learner in `MISSION.md` and builds on the learning records.
- Starts from a concrete problem before the formalism (build first).
- Derivations skip no algebraic step.
- The board adds structure, a diagram or the equation, not the script as text.
- Quiz questions are answerable from the lesson alone.

**Human spot check before a release:** watch one test lesson per source and
confirm you could explain the main idea afterwards, nothing on the board was
wrong or confusing, and the judge's scores match your impression. A
disagreement means the rubric is fixed, not overridden.

### 4. Code is real

| Check | Pass |
|---|---|
| Every output shown equals the output of running that snippet in the sandbox | 100%, byte for byte after trimming trailing whitespace |
| Every snippet finishes inside the limits (60 s, 1 GB) | 100% |
| The sandbox cannot reach the network or write outside its scratch folder | Verified by a test that tries both |
| A snippet that fails is shown as failing, with its real error, or is removed | No fabricated or missing output |

### 5. Conversion is lossless

Runs when the HTML lessons are converted (`python -m app.curriculum`). No model
involved. The result is committed as `curriculum/conversion-report.json`.

| Check | Pass |
|---|---|
| Lessons converted | 34 of 34 |
| Visible text carried over | 100% of text blocks, compared after whitespace normalization |
| Code blocks and recorded outputs carried over | 100%, character for character |
| Quiz questions, options, correct answer and explanation carried over | 170 of 170 |
| Mental models, warning boxes, concept cards, symbol tables keep their type | 100% |
| Previous / next links resolve inside the app | 100% |

The HTML files are removed only after you have read the conversion report and
confirmed.

### 6. Learning is recorded

| Check | Pass |
|---|---|
| Finishing a lesson's quiz saves the score and marks the lesson done | Yes, survives a restart |
| A learning record is written with every section `learning-records/0001` has | Yes |
| The planner's prompt for the next lesson includes the learner's current records | Yes |

### 7. Runs reliably

| Check | Pass |
|---|---|
| Generation finishes with no manual help | 3 of 3 runs per test source |
| Restarting the app mid-generation resumes from the last finished step | Yes, no repeated provider calls |
| A provider error is retried and reported, not swallowed | Yes |
| Swapping the provider on any single component still passes gates 1 to 4 | Each component tried with a second provider |
| `docker compose up` on a clean machine reaches a working app on port 3100 | Yes |

## Reported, not gated

Per lesson: generation time, tokens and cost per component (cost only where
the provider returns it), redo rounds per specialist, sandbox run time, and
which gates needed a redo.

## Report

Each run writes one row per check to Postgres and renders one page: gates at
the top, flagged sections with evidence, then the reported numbers. The
conversion gate has its own report page listing all 34 lessons.
