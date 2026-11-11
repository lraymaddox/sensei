"""Follow-along timing: matching what a recording says to the words on its lesson page."""
import json

from app import align

PAGE = """<!DOCTYPE html><html><head><title>Skipped title words</title><style>p { color: red }</style></head>
<body><h1>Agent Memory</h1>
<p>You ask a travel assistant to move your flight to next Monday.</p>
<p>It comes back with a <em>reassuring</em> answer: the flight has been changed.</p>
<details><summary>Check yourself</summary><p>Which booking changed and who asked for it?</p></details>
<p>Then Alice receives the airline&rsquo;s confirmation email.</p>
<script>var ignored = 1;</script></body></html>"""


def seg(start, text):
    return {"start": start, "end": start + 4, "text": text}


def test_page_words_are_the_visible_body_words_in_reading_order():
    words = align.page_words(PAGE)
    assert words[:4] == ["Agent", "Memory", "You", "ask"]
    assert "Skipped" not in words and "color:" not in words and "ignored" not in words
    assert "airline’s" in words and words[-1] == "email."


def test_text_split_by_a_stray_angle_bracket_is_still_counted_as_the_browser_counts_it():
    assert align.page_words("<body><p>keep x<3 and stop</p></body>") == ["keep", "x<3", "and", "stop"]


def test_each_spoken_segment_points_at_the_words_it_reads():
    words = align.page_words(PAGE)
    cues = align.cues(words, [seg(0.0, " Agent memory."), seg(2.5, " You ask a travel assistant to move your flight to next Monday."),
                              seg(8.0, " It comes back with a reassuring answer, the flight has been changed.")])
    assert [c[0] for c in cues] == [0.0, 2.5, 8.0]
    assert [" ".join(words[a:b]) for _, a, b in cues] == [
        "Agent Memory", "You ask a travel assistant to move your flight to next Monday.",
        "It comes back with a reassuring answer: the flight has been changed."]


def test_misheard_words_do_not_stop_a_segment_from_matching():
    words = align.page_words(PAGE)
    (cue,) = align.cues(words, [seg(3.0, " You ask a travel assistant to moo your flight to next Monday.")])
    assert " ".join(words[cue[1]:cue[2]]).startswith("You ask a travel assistant")


def test_speech_that_is_not_on_the_page_gets_no_cue_and_unspoken_text_is_never_pointed_at():
    words = align.page_words(PAGE)
    cues = align.cues(words, [seg(0.0, " Welcome back everyone, today we have a brand new episode for you."),
                              seg(5.0, " You ask a travel assistant to move your flight to next Monday."),
                              seg(11.0, " Then Alice receives the airline's confirmation email.")])
    assert [c[0] for c in cues] == [5.0, 11.0]
    quiz = words.index("Which")
    assert all(not (a <= quiz < b) for _, a, b in cues)


def test_cues_never_go_backwards_in_time_or_on_the_page():
    words = align.page_words(PAGE)
    cues = align.cues(words, [seg(0.0, " You ask a travel assistant to move your flight to next Monday."),
                              seg(6.0, " It comes back with a reassuring answer, the flight has been changed."),
                              seg(12.0, " Then Alice receives the airline's confirmation email.")])
    assert cues == sorted(cues) and all(a < b for _, a, b in cues)
    assert all(prev[2] <= nxt[1] for prev, nxt in zip(cues, cues[1:]))


def test_nothing_to_match_gives_no_cues():
    assert align.cues([], [seg(0.0, " hello there")]) == []
    assert align.cues(align.page_words(PAGE), []) == []


def test_folder_run_writes_cues_once_and_reports_how_much_of_the_recording_matched(tmp_path):
    page = tmp_path / "T" / "a.html"
    page.parent.mkdir()
    page.write_text(PAGE)
    transcript = page.with_suffix(".transcript.json")
    transcript.write_text(json.dumps({"segments": [seg(0.0, " Something else entirely is said here first."),
                                                   seg(5.0, " You ask a travel assistant to move your flight to next Monday.")]}))
    (tmp_path / "T" / "no-transcript.html").write_text(PAGE)
    assert align.write_all(tmp_path) == [("T/a.html", 1, 2)]
    saved = json.loads(page.with_suffix(".cues.json").read_text())
    assert saved["cues"][0][0] == 5.0 and saved["segments"] == 2
    assert align.write_all(tmp_path) == []  # already up to date
