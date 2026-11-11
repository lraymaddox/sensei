"""Follow-along timing for recorded lessons.

A recording has no timing data of its own. `scripts/sync-drive-lessons.sh`
transcribes it once (name.transcript.json: what was said, and when), and this
module matches that to the words of the lesson page. The result,
name.cues.json, lists [seconds, first word, end word] for each stretch of
speech that reads the page; the lesson view highlights those words in time.

Words are counted the way the page script counts them (see follow.js): every
run of non-space characters in the body's text, in reading order. Uses only
the standard library so the sync script can run it outside the container:
`python3 -m app.align drive-lessons`.
"""
import difflib
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

HIDDEN = {"style", "script", "template", "noscript"}
# A segment counts as read from the page when most of its words are found there, close together.
MIN_MATCHED_SHARE = 0.6
MAX_SPREAD = 2.0


class BodyText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.words, self.run, self.in_body, self.hidden = [], [], False, 0

    def flush(self):
        # The parser can hand over one piece of text in parts (at a stray '<'); the browser sees it whole.
        self.words += re.findall(r"\S+", "".join(self.run))
        self.run = []

    def handle_starttag(self, tag, attrs):
        self.flush()
        self.in_body = self.in_body or tag == "body"
        self.hidden += tag in HIDDEN

    def handle_endtag(self, tag):
        self.flush()
        self.hidden -= tag in HIDDEN and self.hidden > 0

    def handle_comment(self, data):
        self.flush()

    def handle_data(self, data):
        if self.in_body and not self.hidden:
            self.run.append(data)


def page_words(source):
    parser = BodyText()
    parser.feed(source)
    parser.close()
    parser.flush()
    return parser.words


def plain(word):
    return re.sub(r"[^a-z0-9]", "", word.lower())


def cues(words, segments):
    """[[seconds, first word, end word], ...] for the segments that read the page, in order."""
    page = [(i, p) for i, w in enumerate(words) if (p := plain(w))]
    heard = [(k, p) for k, s in enumerate(segments) for w in s["text"].split() if (p := plain(w))]
    said = Counter(k for k, _ in heard)
    found = {}
    matcher = difflib.SequenceMatcher(None, [p for _, p in page], [p for _, p in heard], autojunk=False)
    for a, b, size in matcher.get_matching_blocks():
        for d in range(size):
            found.setdefault(heard[b + d][0], []).append(page[a + d][0])
    out = []
    for k in sorted(found):
        first, last = found[k][0], found[k][-1]
        if len(found[k]) >= MIN_MATCHED_SHARE * said[k] and last - first < MAX_SPREAD * said[k]:
            out.append([round(float(segments[k]["start"]), 2), first, last + 1])
    return out


def write_all(root):
    """Write name.cues.json for every page whose transcript is newer than its cues.

    Returns (page, segments matched, segments) for each one written.
    """
    root, done = Path(root), []
    for transcript in sorted(root.rglob("*.transcript.json")):
        page = transcript.with_name(transcript.name.removesuffix(".transcript.json") + ".html")
        target = page.with_suffix(".cues.json")
        if not page.is_file():
            continue
        if target.is_file() and target.stat().st_mtime >= max(transcript.stat().st_mtime, page.stat().st_mtime):
            continue
        segments = json.loads(transcript.read_text())["segments"]
        found = cues(page_words(page.read_text(errors="replace")), segments)
        target.write_text(json.dumps({"segments": len(segments), "cues": found}))
        done.append((page.relative_to(root).as_posix(), len(found), len(segments)))
    return done


if __name__ == "__main__":
    for name, matched, total in write_all(sys.argv[1]):
        print(f"{matched}/{total} segments matched  {name}")
