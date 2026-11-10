"""The Sensei curriculum inside the app.

`python -m app.curriculum` converts lessons/*.html into curriculum/*.json and
writes curriculum/conversion-report.json (eval gate 5). The app loads the JSON
files into Postgres at startup, so the repo stays the source of truth for the
curriculum and the database can always be rebuilt from it.
"""
import json
import sys
import uuid

from . import convert, db, learner

HTML_DIR = learner.ROOT / "lessons"
JSON_DIR = learner.ROOT / "curriculum"
REPORT = JSON_DIR / "conversion-report.json"
NAMESPACE = uuid.UUID("5e15e15e-0000-4000-8000-000000000000")


def convert_all():
    files = sorted(HTML_DIR.glob("[0-9][0-9][0-9][0-9]-*.html"))
    if not files:
        raise SystemExit(f"No lessons found in {HTML_DIR}")
    numbers = {int(f.name[:4]) for f in files}
    JSON_DIR.mkdir(exist_ok=True)
    report = []
    for f in files:
        src = f.read_text()
        doc = convert.convert(src, f.name)
        checks = [{"name": n, "passed": ok, "evidence": ev} for n, ok, ev in convert.check(src, doc, numbers)]
        (JSON_DIR / (f.stem + ".json")).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        report.append({"number": doc["number"], "file": f.name, "title": doc["title"], "quiz": len(doc["quiz"]),
                       "repairs": doc["repairs"], "checks": checks})
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    return report


def lesson_id(number):
    return uuid.uuid5(NAMESPACE, f"curriculum-{number}")


async def load():
    """Insert or refresh curriculum lessons from curriculum/*.json. Narrated versions already made are kept."""
    if not JSON_DIR.is_dir():
        return 0
    n = 0
    for f in sorted(JSON_DIR.glob("[0-9][0-9][0-9][0-9]-*.json")):
        doc = json.loads(f.read_text())
        text = convert.doc_text(doc)
        await db.q(
            "INSERT INTO lessons(id,title,status,kind,number,doc,paper_text) VALUES(%s,%s,'reading','curriculum',%s,%s,%s) "
            "ON CONFLICT (id) DO UPDATE SET title=EXCLUDED.title, doc=EXCLUDED.doc, "
            "paper_text = CASE WHEN lessons.status='reading' THEN EXCLUDED.paper_text ELSE lessons.paper_text END",
            lesson_id(doc["number"]), doc["title"], doc["number"], db.Jsonb(doc), text)
        n += 1
    # Seed hand-written learning records (NNNN-name.md) for lessons that have none yet.
    if learner.RECORDS.is_dir():
        for f in sorted(learner.RECORDS.glob("[0-9][0-9][0-9][0-9]-*.md")):
            if f.name.count(".") == 1:
                await db.q("UPDATE lessons SET record=%s WHERE number=%s AND record IS NULL", f.read_text(), int(f.name[:4]))
    return n


def report():
    return json.loads(REPORT.read_text()) if REPORT.is_file() else []


if __name__ == "__main__":
    rows = convert_all()
    failed = [(r["file"], c["name"], c["evidence"]) for r in rows for c in r["checks"] if not c["passed"]]
    print(f"{len(rows)} lessons converted, {sum(r['quiz'] for r in rows)} quiz questions, {len(failed)} failed checks")
    for f in failed:
        print("FAIL", *f)
    sys.exit(1 if failed else 0)
