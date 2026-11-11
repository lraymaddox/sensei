"""Who the learner is and what they already know: MISSION.md plus saved learning records."""
import datetime
import os
import re
from pathlib import Path

from . import db

ROOT = Path(os.environ.get("SENSEI_DIR", Path(__file__).resolve().parent.parent))
RECORDS = ROOT / "learning-records"
RECORD_SECTIONS = ["Concepts Covered", "Key Insights", "Skills Acquired", "Zone of Proximal Development",
                   "Knowledge Gaps (for future reinforcement)"]
RECORD_KEYS = ["concepts", "insights", "skills", "zpd", "gaps"]


def mission():
    try:
        return (ROOT / "MISSION.md").read_text()
    except OSError:
        return ""


async def context(limit=24000):
    """Text handed to the planner and writer so a lesson builds on what is already known."""
    rows = await db.q("SELECT record FROM lessons WHERE record IS NOT NULL ORDER BY number NULLS LAST, created_at")
    records = "\n\n".join(r["record"] for r in rows)[-limit:]
    return ("<learner_profile>\n" + mission() + "\n</learner_profile>\n\n<learning_records>\n"
            + (records or "No lessons completed yet.") + "\n</learning_records>")


def render_record(title, number, module, parts, score, total, next_title):
    """Markdown in the same shape as learning-records/0001-python-crash-course.md."""
    head = f"# Learning Record {number:04d} — {title}" if number else f"# Learning Record — {title}"
    out = [head, "", "## Date", datetime.date.today().isoformat(), "", "## Module", module or "Outside the curriculum", ""]
    for name, key in zip(RECORD_SECTIONS, RECORD_KEYS):
        out += [f"## {name}"] + [f"- {x}" for x in parts.get(key) or ["Not recorded"]] + [""]
    out += ["## Quiz Results", f"- {score} of {total} correct", "", "## Next Lesson", next_title or "Not decided", ""]
    return "\n".join(out)


def save_file(title, number, text):
    """Also keep the record as markdown in the repo folder. Never overwrites an existing file."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60] or "lesson"
    name = (f"{number:04d}-" if number else "") + slug
    try:
        RECORDS.mkdir(exist_ok=True)
        path = RECORDS / f"{name}.md"
        if path.exists():
            path = RECORDS / f"{name}.{datetime.datetime.now():%Y-%m-%d-%H%M%S}.md"
        path.write_text(text)
        return path.name
    except OSError:
        return None
