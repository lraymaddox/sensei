"""Audio lessons synced from Google Drive: pairing pages with audio, and keeping file access inside the folder."""
from app import drive

PAGE = "<!DOCTYPE html><html><head><title>L01: Why &amp; How</title></head><body><h1>Other</h1></body></html>"


def make(root, rel, text=PAGE, audio=True):
    page = root / rel
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(text)
    if audio:
        page.with_suffix(".opus").write_bytes(b"OggS")
    return page


def test_only_pages_with_audio_beside_them_are_lessons_and_order_is_stable(tmp_path):
    make(tmp_path, "B topic/b.html")
    make(tmp_path, "A topic/2.html")
    make(tmp_path, "A topic/1.html")
    make(tmp_path, "A topic/no-audio.html", audio=False)
    (tmp_path / "A topic" / "orphan.opus").write_bytes(b"OggS")
    found = [d["doc"]["page"] for d in drive.lessons(tmp_path)]
    assert found == ["A topic/1.html", "A topic/2.html", "B topic/b.html"]


def test_lesson_takes_its_title_from_the_page_and_its_track_from_the_folder(tmp_path):
    make(tmp_path, "RRSI (arxiv 2609.24972)/L01.html")
    (one,) = drive.lessons(tmp_path)
    assert one["title"] == "L01: Why & How"
    assert one["doc"] == {"title": "L01: Why & How", "track": "RRSI (arxiv 2609.24972)",
                          "page": "RRSI (arxiv 2609.24972)/L01.html", "audio": "RRSI (arxiv 2609.24972)/L01.opus"}


def test_page_without_a_title_falls_back_to_the_file_name_and_top_level_has_no_track(tmp_path):
    make(tmp_path, "Loose Lesson.html", text="<html><body><p>hi</p></body></html>")
    (one,) = drive.lessons(tmp_path)
    assert (one["title"], one["doc"]["track"]) == ("Loose Lesson", "")


def test_ids_stay_the_same_between_runs_and_differ_between_lessons(tmp_path):
    make(tmp_path, "T/a.html")
    make(tmp_path, "T/b.html")
    first, again = drive.lessons(tmp_path), drive.lessons(tmp_path)
    assert [d["id"] for d in first] == [d["id"] for d in again]
    assert first[0]["id"] != first[1]["id"]


def test_missing_or_empty_folder_gives_no_lessons(tmp_path):
    assert drive.lessons(tmp_path) == []
    assert drive.lessons(tmp_path / "absent") == []


def test_file_lookup_stays_inside_the_folder(tmp_path):
    root = tmp_path / "drive"
    page = make(root, "T/a.html")
    (tmp_path / "secret.txt").write_text("x")
    assert drive.file_in(root, "T/a.html") == page.resolve()
    assert drive.file_in(root, "../secret.txt") is None
    assert drive.file_in(root, "/etc/hosts") is None
    assert drive.file_in(root, "T/missing.html") is None
    assert drive.file_in(root, "T") is None


def test_m4a_recording_is_preferred_because_iphones_cannot_play_opus(tmp_path):
    page = make(tmp_path, "T/a.html")
    make(tmp_path, "T/b.html")
    page.with_suffix(".m4a").write_bytes(b"ftyp")
    a, b = drive.lessons(tmp_path)
    assert (a["doc"]["audio"], b["doc"]["audio"]) == ("T/a.m4a", "T/b.opus")
    assert (drive.AUDIO_TYPES[".m4a"], drive.AUDIO_TYPES[".opus"]) == ("audio/mp4", "audio/ogg")


def test_m4a_alone_is_enough_for_a_lesson(tmp_path):
    page = make(tmp_path, "T/a.html", audio=False)
    page.with_suffix(".m4a").write_bytes(b"ftyp")
    assert [d["doc"]["audio"] for d in drive.lessons(tmp_path)] == ["T/a.m4a"]


def test_lesson_names_its_follow_along_timing_only_when_there_is_some(tmp_path):
    page = make(tmp_path, "T/a.html")
    make(tmp_path, "T/b.html")
    page.with_suffix(".cues.json").write_text('{"segments": 1, "cues": [[0.0, 0, 2]]}')
    a, b = drive.lessons(tmp_path)
    assert a["doc"]["cues"] == "T/a.cues.json" and "cues" not in b["doc"]


def test_lesson_page_is_sent_with_the_follow_script_as_the_only_script_allowed_to_run():
    body, headers = drive.page_with_script("<html><body><p>Hi</p><script>alert(1)</script></body></html>", "SCRIPT()", "n0nce")
    assert body.endswith('<script nonce="n0nce">SCRIPT()</script>')
    policy = headers["Content-Security-Policy"]
    assert "sandbox allow-scripts;" in policy and "script-src 'nonce-n0nce'" in policy and "default-src 'none'" in policy
    assert "allow-same-origin" not in policy and "unsafe-inline' 'nonce" not in policy
