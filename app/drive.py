"""Audio lessons made outside the app and kept in Google Drive.

`scripts/sync-drive-lessons.sh` copies them into drive-lessons/ as pairs: a
lesson page (name.html) with its recording beside it (name.opus, plus the
name.m4a copy the script makes so the recording plays on iPhones). The app
loads every pair at startup as a lesson of kind 'audio'. The page is shown as
it was written; the only addition is the script that highlights the passage
being spoken (static/follow.js), using the timing in name.cues.json.
"""
import html
import os
import re
import uuid
from pathlib import Path

from . import db, learner

DIR = Path(os.environ.get("DRIVE_LESSONS_DIR", learner.ROOT / "drive-lessons"))
# In order of preference: iPhones cannot play Opus, so the sync script also makes an .m4a copy.
AUDIO_TYPES = {".m4a": "audio/mp4", ".opus": "audio/ogg"}
NAMESPACE = uuid.UUID("5e15e15e-0000-4000-8000-000000000001")
TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)


def lessons(root):
    """One entry per page that has a recording beside it, ordered by folder then file name."""
    found = []
    for page in sorted(Path(root).rglob("*.html")):
        audio = next((page.with_suffix(s) for s in AUDIO_TYPES if page.with_suffix(s).is_file()), None)
        if not audio:
            continue
        rel = page.relative_to(root)
        m = TITLE.search(page.read_text(errors="replace"))
        title = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""
        title = title or page.stem
        doc = {"title": title, "track": rel.parent.name, "page": rel.as_posix(),
               "audio": audio.relative_to(root).as_posix()}
        if page.with_suffix(".cues.json").is_file():  # follow-along timing, made by app/align.py
            doc["cues"] = rel.with_suffix(".cues.json").as_posix()
        # The id comes from the path, so a lesson keeps its link when the folder is synced again.
        found.append({"id": uuid.uuid5(NAMESPACE, doc["page"]), "title": title, "doc": doc})
    return found


def file_in(root, rel):
    """The file at `rel` under `root`, or None if it is missing or the path leads outside the folder."""
    root = Path(root).resolve()
    path = (root / rel).resolve()
    return path if path.is_relative_to(root) and path.is_file() else None


def page_with_script(source, script, nonce):
    """A lesson page with the follow-along script added, and the headers that keep everything else inert.

    The page is someone's hand-written HTML. It gets no access to the app (a sandbox without
    same-origin), and the only script allowed to run in it is the one carrying this response's nonce.
    """
    policy = ("sandbox allow-scripts; default-src 'none'; style-src 'unsafe-inline'; img-src data:; "
              f"script-src 'nonce-{nonce}'")
    return (f'{source}\n<script nonce="{nonce}">{script}</script>',
            {"Content-Security-Policy": policy, "X-Content-Type-Options": "nosniff"})


async def load():
    """Insert or refresh audio lessons from the synced folder. Lessons whose files are gone are removed."""
    found = lessons(DIR)
    for one in found:
        await db.q(
            "INSERT INTO lessons(id,title,status,kind,doc) VALUES(%s,%s,'reading','audio',%s) "
            "ON CONFLICT (id) DO UPDATE SET title=EXCLUDED.title, doc=EXCLUDED.doc",
            one["id"], one["title"], db.Jsonb(one["doc"]))
    await db.q("DELETE FROM lessons WHERE kind='audio' AND NOT (id = ANY(%s))", [one["id"] for one in found])
    return len(found)
