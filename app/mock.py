"""Built-in 'demo' provider: no keys, no network.

It exists so the whole pipeline (agents, redo loop, sync, player, eval) can be
exercised end to end. Its lesson is placeholder content cut from the paper's
own sentences; it is not a real lesson.
"""
import io
import json
import re
import wave

RATE = 8000
WPS = 2.5


def _sentences(text):
    flat = re.sub(r"\s+", " ", text)
    out = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", flat)]
    return [s for s in out if 6 <= len(s.split()) <= 38 and not re.search(r"\d", s)]


def text(task, ctx):
    paper = ctx.get("paper", "")
    sents = _sentences(paper) or ["This demo lesson has no paper text to draw on."]
    if task == "digest":
        title = next((ln.strip() for ln in paper.splitlines() if len(ln.strip()) > 8), "Untitled paper")
        return json.dumps({"title": title[:120], "authors": "", "summary": " ".join(sents[:2]),
                           "key_points": [{"point": s, "quote": s} for s in sents[:5]]})
    if task == "plan":
        n = ctx.get("n", 3)
        return json.dumps({"objectives": ["Recall how the source opens", "Recall the source's middle argument",
                                          "Recall how the source closes"],
                           "sections": [{"title": f"Part {i + 1}", "goal": f"Walk through part {i + 1} of the source",
                                         "key_points": []} for i in range(n)]})
    if task == "doc":
        i = ctx.get("index", 0)
        base = sents if paper else [
            f"This demo section about {ctx.get('title', 'the topic')} stands in for a real written lesson.",
            "A real lesson would start from a concrete problem and build toward the formal idea step by step.",
            "Every claim here is placeholder text produced without calling any model at all.",
            "The code block below is real and is executed in the sandbox when one is configured.",
            "Choose real providers on the Models page to replace this placeholder with a genuine lesson.",
            "The narration that follows simply reads these placeholder sentences back in order."]
        chunk = base[len(base) * i // 3 % len(base):][:4] or base[:4]
        return json.dumps({"blocks": [
            {"type": "text", "text": " ".join(chunk[:2])},
            {"type": "concept", "title": "Placeholder concept", "text": " ".join(chunk[2:]) or chunk[0]},
            {"type": "mental_model", "text": "Think of this demo as scaffolding around a building that is not there yet."},
            {"type": "formula", "formula": "\u03bc = (a + b) / two", "symbols": [
                {"symbol": "\u03bc", "name": "mu", "meaning": "the average of the values"},
                {"symbol": "a, b", "name": "values", "meaning": "the numbers being averaged"}],
             "plain": "The average is the sum of the values divided by how many there are.",
             "derivation": ["Add the values together.", "Divide the total by the count of values."],
             "example": "With a equal to four and b equal to six the average is five.",
             "intuition": "The average is the balance point of the values."},
            {"type": "code", "source": "values = [4, 6]\nprint(sum(values) / len(values))"},
            {"type": "warning", "text": "Key insight: this is placeholder content and teaches nothing real."}]})
    if task == "record":
        return json.dumps({"concepts": ["Placeholder concept from the demo provider"], "insights": ["Demo record: no model was called"],
                           "skills": ["None recorded by the demo provider"], "zpd": ["Not assessed by the demo provider"],
                           "gaps": ["Not assessed by the demo provider"]})
    if task == "script":
        n, i, target = ctx["n_sections"], ctx["index"], ctx["target_words"]
        chunk = sents[len(sents) * i // n: len(sents) * (i + 1) // n] or sents
        out, total, since, k = [], 0, 99, 0
        while total < target * 0.95:
            s = chunk[k % len(chunk)]
            k += 1
            cue = None
            if since + len(s.split()) > 30:
                cue, since = "Write the key phrase: " + " ".join(s.split()[:3]), 0
            since += len(s.split())
            total += len(s.split())
            out.append({"text": s, "cue": cue})
        return json.dumps({"sentences": out})
    if task == "board":
        cues = []
        for i, desc in enumerate(ctx["cues"]):
            col, row = (i // 10) % 3, i % 10
            x, y = 30 + col * 255, 60 + row * 46
            label = desc.split(": ", 1)[-1][:18]
            cues.append([{"t": "text", "x": x, "y": y, "text": label, "size": 20, "color": "ink"},
                         {"t": "line", "x1": x, "y1": y + 8, "x2": x + 200, "y2": y + 8, "color": "hi", "w": 3}])
        return json.dumps({"cues": cues})
    if task == "quiz":
        qs, n_obj = [], len(ctx["objectives"])
        for i in range(5):
            sec = min(i, ctx["n_sections"] - 1)
            right = ctx["first_sentences"][sec]
            wrong = [s for s in sents if s != right][:3]
            qs.append({"after_section": sec, "objective": i % n_obj,
                       "question": f"Demo question {i + 1}: which sentence opened part {sec + 1}?",
                       "options": [right] + (wrong + ["Not stated in the source", "None of these", "All of these"])[:3],
                       "correct": 0, "explain": "This sentence is quoted directly from the lesson."})
        return json.dumps({"questions": qs})
    if task in ("judge_script", "judge_quiz"):
        return json.dumps({"issues": []})
    if task == "judge_teach":
        return json.dumps({"scores": {k: {"score": 5, "reason": "Demo judge: always passes."} for k in ctx["items"]}})
    if task == "tutor":
        return json.dumps({"answer": "Demo tutor: the closest passage in the paper is quoted below.",
                           "quote": sents[0], "elements": [{"t": "text", "x": 40, "y": 60, "text": "see quoted passage",
                                                           "size": 24, "color": "hi"}]})
    if task == "judge_tutor":
        return json.dumps({"verdict": "supported", "reason": "Demo judge."})
    raise ValueError(f"demo provider has no task {task!r}")


def speech(text_):
    """Silent audio with exact word timings at 2.5 words per second."""
    ws = text_.split()
    dur = len(ws) / WPS
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(RATE)
        w.writeframes(b"\x80" * int(dur * RATE))
    words = [{"w": x, "s": i / WPS, "e": (i + 1) / WPS} for i, x in enumerate(ws)]
    return buf.getvalue(), "audio/wav", dur, words


def join_wav(parts):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        for i, p in enumerate(parts):
            with wave.open(io.BytesIO(p), "rb") as w:
                if i == 0:
                    out.setparams(w.getparams())
                out.writeframes(w.readframes(w.getnframes()))
    return buf.getvalue()
