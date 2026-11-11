"""Sensei protocol checks, lesson conversion, the sandbox runner and learning records."""
import importlib.util
import json
from pathlib import Path

from app import convert, learner, lessondoc

ROOT = Path(__file__).resolve().parent.parent
FORMULA = {"type": "formula", "formula": "σ = 1 / (1 + e^-x)", "symbols": [{"symbol": "σ", "name": "sigma", "meaning": "the output"}],
           "plain": "Squashes any number into the range zero to one.", "derivation": ["Negate x.", "Exponentiate and add one, then invert."],
           "example": "With x equal to zero the result is one half.", "intuition": "A soft on-off switch."}
GOOD = [{"type": "text", "text": "Start with a concrete problem."}, {"type": "mental_model", "text": "A dimmer switch."},
        FORMULA, {"type": "code", "source": "print(1)"}, {"type": "warning", "text": "Key insight: it saturates."}]


def test_complete_section_passes_and_each_missing_piece_is_named():
    assert lessondoc.section_problems({"blocks": json.loads(json.dumps(GOOD))}) == []
    bad = json.loads(json.dumps(GOOD))
    bad[2] = {"type": "formula", "formula": "y = mx", "symbols": [], "plain": "", "derivation": ["one"], "example": "", "intuition": ""}
    joined = " | ".join(lessondoc.section_problems({"blocks": bad[:3]}))
    for piece in ("symbol table", "plain-English statement", "step-by-step derivation", "numerical example", "one-line intuition",
                  "at least one warning"):
        assert piece in joined


def test_code_output_supplied_by_the_writer_is_discarded():
    blocks = [dict(b) for b in GOOD]
    blocks[3] = {"type": "code", "source": "print(1)", "output": "999", "ok": True}
    lessondoc.section_problems({"blocks": blocks})
    assert "output" not in blocks[3] and "ok" not in blocks[3]


def test_symbol_used_before_its_table_is_caught_and_defined_symbols_are_fine():
    early = {"title": "t", "sections": [{"title": "a", "blocks": [{"type": "text", "text": "Here θ is the angle."}] + GOOD}] * 3}
    probs = [p for _, p in lessondoc.lesson_problems(early)]
    assert any("θ" in p and "before any symbol table" in p for p in probs)
    fine = {"title": "t", "sections": [{"title": "a", "blocks": GOOD + [{"type": "text", "text": "Now σ is known."}]}] * 3}
    assert lessondoc.lesson_problems(fine) == []


def test_lesson_level_minimums():
    thin = {"title": "t", "sections": [{"title": "a", "blocks": [{"type": "text", "text": "x"}]}]}
    joined = " | ".join(p for _, p in lessondoc.lesson_problems(thin))
    assert "mental models" in joined and "warning boxes" in joined and "no runnable code" in joined


HTML = """<!DOCTYPE html><html><head><title>t</title></head><body>
<h1>📚 Module 2, Lesson 0003: Vectors</h1>
<p><em>Intro &amp; orientation.</em></p>
<nav class="nav-bar"><a href="#a">A</a></nav>
<section id="a"><h2>First</h2>
<div class="mental-model"><strong>Mental Model:</strong> arrows</div>
<pre><code><span class="kw">if</span> a &lt; b: print('</w>')</code></pre>
<table class="symbol-table"><tr><th>Symbol</th></tr><tr><td>θ</td></tr></table>
<p onclick="alert(1)">Text <a href="javascript:alert(1)">bad</a> <a href="0004-next.html">next</a><script>alert(2)</script></p>
</section>
<section id="quiz"><h2>Quiz</h2>
<div id="sensei-quiz-banner" style="x">Score: <span id="sensei-score">0</span></div>
<div class="quiz-card" data-quiz="q1">
<h4>Q1 — Logic</h5>
<p class="question">Why?</p>
<ul class="quiz-options">
<li onclick="selectAnswer(this,'q1',false)">No</li>
<li onclick="selectAnswer(this,'q1',true)">Yes</li>
</ul>
<div class="quiz-explanation" id="q1-exp">Because.</div></div>
<div style="x"><button onclick="resetQuiz()">Reset Quiz</button></div></section>
<nav class="nav-bar"><a href="0002-prev.html">Prev</a><a href="0004-next.html">Next</a></nav>
<script src="../assets/quiz.js"></script></body></html>"""


def test_conversion_keeps_content_types_and_quiz_and_drops_anything_executable():
    doc = convert.convert(HTML, "0003-vectors.html")
    assert (doc["number"], doc["module"], doc["title"], doc["prev"], doc["next"]) == (3, 2, "Vectors", 2, 4)
    assert doc["track"] == "Track 1: Foundations"
    assert [b["type"] for b in doc["sections"][0]["blocks"]] == ["mental_model", "code", "symbol_table", "text"]
    assert doc["quiz"] == [{"category": "Q1 — Logic", "question": "Why?", "options": ["No", "Yes"], "correct": 1,
                            "explain": "Because.", "explain_html": "\nBecause.".strip()}]
    assert doc["sections"][0]["blocks"][1]["source"] == "if a < b: print('</w>')"
    everything = json.dumps(doc)
    for danger in ("onclick", "javascript:", "<script", "style=", "alert(2)"):
        assert danger not in everything
    assert 'href="#/lesson/n4"' in doc["sections"][0]["blocks"][3]["html"]
    assert all(ok for _, ok, _ in convert.check(HTML, doc, {2, 3, 4}))


def test_conversion_check_notices_lost_text_and_a_broken_link():
    doc = convert.convert(HTML, "0003-vectors.html")
    doc["sections"][0]["blocks"].pop(0)
    res = {n: ok for n, ok, _ in convert.check(HTML, doc, {3})}
    assert not res["Visible text carried over"] and not res["Previous / next links resolve inside the app"]
    assert not res["Mental models, warning boxes, concept cards and symbol tables keep their type"]


def test_committed_curriculum_is_complete_and_its_report_is_clean():
    files = sorted((ROOT / "curriculum").glob("[0-9]*.json"))
    report = json.loads((ROOT / "curriculum" / "conversion-report.json").read_text())
    assert files and len(files) == len(report)
    numbers = set()
    for f in files:
        doc = json.loads(f.read_text())
        numbers.add(doc["number"])
        assert doc["title"] and doc["track"] and doc["sections"] and len(doc["quiz"]) == lessondoc.QUIZ_QUESTIONS
        assert all(0 <= q["correct"] < len(q["options"]) and q["explain"] for q in doc["quiz"])
        assert all(n in numbers or n > doc["number"] for n in (doc["prev"],) if n is not None)
    assert all(c["passed"] for r in report for c in r["checks"])
    assert all(json.loads(f.read_text())["next"] in numbers | {None} for f in files)


def test_sandbox_runner_returns_real_output_errors_and_enforces_the_time_limit(tmp_path, monkeypatch):
    monkeypatch.setenv("SCRATCH_DIR", str(tmp_path))
    monkeypatch.setenv("RUN_TIMEOUT_S", "2")
    spec = importlib.util.spec_from_file_location("runner", ROOT / "sandbox" / "runner.py")
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    ok = runner.run("print(sum(range(5)))")
    assert (ok["stdout"], ok["exit"], ok["timed_out"]) == ("10\n", 0, False)
    err = runner.run("1/0")
    assert err["exit"] != 0 and "ZeroDivisionError" in err["stderr"]
    slow = runner.run("while True: pass")
    assert slow["timed_out"] and slow["exit"] == -1
    assert list(tmp_path.iterdir()) == []  # scratch is cleaned after every run


def test_learning_record_has_every_section_of_the_hand_written_one(tmp_path, monkeypatch):
    original = (ROOT / "learning-records" / "0001-python-crash-course.md").read_text()
    headings = [ln for ln in original.splitlines() if ln.startswith("## ")]
    text = learner.render_record("Vectors", 3, "Module 2 (Track 1: Foundations)",
                                 {k: ["item"] for k in learner.RECORD_KEYS}, 4, 5, "Calculus")
    assert [ln for ln in text.splitlines() if ln.startswith("## ")] == headings
    assert text.startswith("# Learning Record 0003 — Vectors") and "- 4 of 5 correct" in text
    monkeypatch.setattr(learner, "RECORDS", tmp_path)
    first, second = learner.save_file("Vectors", 3, text), learner.save_file("Vectors", 3, text + "again")
    assert first == "0003-vectors.md" and second != first and (tmp_path / first).read_text() == text
