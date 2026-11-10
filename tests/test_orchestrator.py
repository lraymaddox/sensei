"""Orchestrator behavior with a scripted model: redo on a failed gate, flag what
still fails, publish anyway, and never repeat finished steps on resume."""
import asyncio
import json

import pytest

from app import agents, db, evals, mock, providers, sandbox

PAPER = "A Paper Title Here\n\n" + " ".join(
    f"The encoder number {w} maps the input sequence to a useful representation without recurrence." for w in
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen".split())


class FakeDB:
    def __init__(self, options):
        self.row = {"id": "L", "state": {}, "options": options, "paper_text": PAPER, "usage": [], "status": "queued",
                    "title": "A Paper Title Here", "kind": "paper", "doc": None}
        self.report = None

    async def one(self, sql, *a):
        return json.loads(json.dumps(self.row))

    async def q(self, sql, *a):
        if "usage ||" in sql:
            self.row["usage"] += json.loads(a[0])
        return []

    async def save_lesson(self, _id, **f):
        self.row.update(json.loads(json.dumps(f)))


@pytest.fixture
def world(monkeypatch, tmp_path):
    fake = FakeDB({"audience": "undergrad", "length": "short", "board": "chalk", "review": False})
    for name in ("one", "q", "save_lesson"):
        monkeypatch.setattr(db, name, getattr(fake, name))
    monkeypatch.setattr(agents, "DATA", tmp_path)
    calls, behavior = [], {}

    async def complete(comp, task, system, prompt, ctx=None):
        calls.append(task)
        n = calls.count(task)
        text = behavior[task](n, ctx, prompt) if task in behavior else mock.text(task, ctx or {})
        return text, {"component": comp, "task": task, "provider": "fake", "model": "fake"}

    async def speak(sentences):
        data, mime, dur, words = mock.speech(" ".join(sentences))
        return data, mime, dur, words, False, {"component": "voice", "task": "speak", "provider": "fake", "model": "fake"}

    async def write_report(*a, **k):
        fake.report = True

    runs = []

    async def run_code(code):
        runs.append(code)
        out = behavior["sandbox"](len(runs), code) if "sandbox" in behavior else None
        return out or {"stdout": "5.0\n", "stderr": "", "exit": 0, "timed_out": False, "seconds": 0.1}

    monkeypatch.setattr(sandbox, "configured", lambda: True)
    monkeypatch.setattr(sandbox, "run", run_code)
    monkeypatch.setattr(providers, "complete", complete)
    monkeypatch.setattr(providers, "speak", speak)
    monkeypatch.setattr(evals, "write_report", write_report)
    return fake, calls, behavior


def run(fake):
    asyncio.run(agents.Orchestrator("L").run())
    assert fake.row.get("error") is None, fake.row.get("error")
    return fake.row["state"]


def test_clean_run_is_ready_with_no_flags(world):
    fake, calls, _ = world
    state = run(fake)
    assert fake.row["status"] == "ready" and fake.report and state["flags"] == []
    assert state["redos"] == {"planner": 0, "writer": 0, "narrator": 0, "quiz": 0, "board": 0}
    code = [b for s in fake.row["doc"]["sections"] for b in s["blocks"] if b["type"] == "code"]
    assert code and all(b["ok"] and b["output"] == "5.0\n" for b in code)
    assert len(fake.row["doc"]["quiz"]) == 5
    assert all(s["cues"] and s["audio"]["words"] for s in state["sections"])


def test_bad_board_is_sent_back_with_the_problem_and_then_passes(world):
    fake, calls, behavior = world
    seen = []

    def board_task(n, ctx, prompt):
        seen.append(prompt)
        good = json.loads(mock.text("board", ctx))
        if "previous attempt was rejected" not in prompt:  # every first attempt runs off the board
            good["cues"][0][0]["x"] = 790
        return json.dumps(good)

    behavior["board"] = board_task
    state = run(fake)
    assert calls.count("board") == 6 and state["redos"]["board"] == 1
    assert any("goes outside" in p and "previous attempt was rejected" in p for p in seen)
    assert not [f for f in state["flags"] if f["gate"] == "sync"]


def test_unfixable_claim_uses_two_redos_then_publishes_with_a_flag(world):
    fake, calls, behavior = world
    behavior["judge_script"] = lambda n, ctx, prompt: json.dumps(
        {"issues": [{"sentence": 1, "verdict": "unsupported", "reason": "not in the source"}]})
    state = run(fake)
    assert fake.row["status"] == "ready"
    assert calls.count("script") == 3 * (agents.REDO_ROUNDS + 1) and state["redos"]["narrator"] == agents.REDO_ROUNDS
    flags = [f for f in state["flags"] if f["gate"] == "faithful"]
    assert len([f for f in flags if "Unverified claim" in f["text"]]) == 3
    # the same judge also rejects the written lesson, so the writer is redone and flagged too
    assert state["redos"]["writer"] == agents.REDO_ROUNDS and any("by the source" in f["text"] for f in flags)


def test_low_teaching_score_triggers_a_narrator_redo(world):
    fake, calls, behavior = world
    behavior["judge_teach"] = lambda n, ctx, prompt: json.dumps({"scores": {
        k: {"score": 2 if (k == "ordering" and n == 1) else 5, "reason": "section 2 uses a term before defining it"}
        for k in ctx["items"]}})
    state = run(fake)
    assert calls.count("script") == 6 and calls.count("judge_teach") == 2
    assert state["teach"]["ordering"]["score"] == 5 and state["flags"] == []


def test_resume_does_not_repeat_finished_steps(world):
    fake, calls, behavior = world

    def boom(n, ctx, prompt):
        raise providers.ProviderError("voice provider is down")

    behavior["quiz"] = boom
    asyncio.run(agents.Orchestrator("L").run())
    assert fake.row["status"] == "failed" and "voice provider is down" in fake.row["error"]
    first = list(calls)
    del behavior["quiz"]
    state = run(fake)
    again = calls[len(first):]
    assert fake.row["status"] == "ready"
    assert not {"digest", "plan", "doc", "script", "judge_teach"} & set(again)
    assert "quiz" in again and "board" in again and state["quiz"]


def test_review_option_pauses_before_any_script_is_written(world):
    fake, calls, _ = world
    fake.row["options"]["review"] = True
    asyncio.run(agents.Orchestrator("L").run())
    assert fake.row["status"] == "awaiting_review" and "script" not in calls
    fake.row["state"]["plan_approved"] = True
    run(fake)
    assert fake.row["status"] == "ready"


def test_failing_code_goes_back_to_the_writer_with_the_real_error(world):
    fake, calls, behavior = world
    seen = []
    behavior["sandbox"] = lambda n, code: {"stdout": "", "stderr": "ZeroDivisionError: division by zero", "exit": 1,
                                           "timed_out": False, "seconds": 0.1} if n <= 3 else None
    behavior["doc"] = lambda n, ctx, prompt: (seen.append(prompt), mock.text("doc", ctx))[1]
    state = run(fake)
    assert calls.count("doc") == 6 and state["redos"]["writer"] == 1
    assert any("ZeroDivisionError" in p and "previous attempt was rejected" in p for p in seen)
    assert not [f for f in state["flags"] if f["gate"] == "code"]


def test_writer_output_is_never_trusted_for_code_output(world):
    fake, calls, behavior = world

    def doc(n, ctx, prompt):
        d = json.loads(mock.text("doc", ctx))
        for b in d["blocks"]:
            if b["type"] == "code":
                b["output"], b["ok"] = "42 (made up)", True
        return json.dumps(d)

    behavior["doc"] = doc
    run(fake)
    outs = {b["output"] for s in fake.row["doc"]["sections"] for b in s["blocks"] if b["type"] == "code"}
    assert outs == {"5.0\n"}


def test_formula_missing_protocol_steps_is_redone_then_flagged(world):
    fake, calls, behavior = world

    def doc(n, ctx, prompt):
        d = json.loads(mock.text("doc", ctx))
        for b in d["blocks"]:
            if b["type"] == "formula":
                del b["example"]
                b["derivation"] = []
        return json.dumps(d)

    behavior["doc"] = doc
    state = run(fake)
    assert calls.count("doc") == 3 * (agents.REDO_ROUNDS + 1)
    flags = [f["text"] for f in state["flags"] if f["gate"] == "teaches"]
    assert any("numerical example" in t for t in flags) and any("step-by-step derivation" in t for t in flags)


def test_topic_lesson_is_always_flagged_not_source_verified(world):
    fake, calls, _ = world
    fake.row.update(kind="topic", paper_text="", title="Softmax")
    state = run(fake)
    assert "digest" not in calls and "doc" in calls
    assert any(f["text"].startswith("Not source-verified") for f in state["flags"])
    assert fake.row["paper_text"]  # the written lesson becomes what narration is checked against


def test_curriculum_lesson_keeps_its_own_text_and_quiz(world):
    fake, calls, _ = world
    quiz = [{"category": f"Q{i}", "question": f"Question {i}?", "options": ["a", "b", "c"], "correct": 1, "explain": "because"}
            for i in range(5)]
    fake.row.update(kind="curriculum", title="Attention", doc={"title": "Attention", "intro": [], "sections": [], "quiz": quiz})
    state = run(fake)
    assert not {"digest", "doc", "quiz", "judge_quiz"} & set(calls)
    assert [q["question"] for q in state["quiz"]] == [q["question"] for q in quiz]
    assert fake.row["doc"]["quiz"] == quiz
