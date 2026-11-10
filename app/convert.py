"""Convert a hand-written Sensei HTML lesson into the app's lesson document.

No model is involved and nothing is reworded: each top-level element of a
section becomes one typed block whose HTML is kept, reduced to a small
allowlist of tags. `check` then compares the result with an independent,
regex-based reading of the original file.
"""
import html
import re
from html.parser import HTMLParser

VOID = {"br", "hr", "img", "meta", "link", "input"}
KEEP = {"p", "em", "strong", "code", "pre", "span", "table", "thead", "tbody", "tr", "th", "td", "ol", "ul", "li",
        "h3", "h4", "h5", "h6", "sub", "sup", "br", "a", "div"}
STRUCT = {"html", "head", "body", "title", "meta", "link", "nav", "section", "script", "button", "h1", "h2"}
CLASSES = {"kw", "fn", "str", "cm", "tp", "num", "var", "flow-accent", "flow-diagram", "concept-card",
           "mental-model", "warning-box", "symbol-table", "question"}
BLOCK_TYPES = {"concept-card": "concept", "mental-model": "mental_model", "warning-box": "warning",
               "flow-diagram": "flow", "symbol-table": "symbol_table"}
TRACKS = [(9, "Track 1: Foundations"), (16, "Track 2: PyTorch"), (22, "Track 3: Deep Learning Engineering"),
          (28, "Track 4: AI Engineering"), (33, "Track 5: Software Architecture & Deployment")]


class Node:
    def __init__(self, tag, attrs=None):
        self.tag, self.attrs, self.kids = tag, dict(attrs or {}), []

    def cls(self):
        return (self.attrs.get("class") or "").split()

    def text(self):
        return "".join(k if isinstance(k, str) else k.text() for k in self.kids)

    def find(self, pred):
        for k in self.kids:
            if isinstance(k, Node):
                if pred(k):
                    yield k
                yield from k.find(pred)


class Tree(HTMLParser):
    """Tolerant tree builder. A tag that is not HTML (stray '<' in code) is kept as literal text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]
        self.repairs = []

    def handle_starttag(self, tag, attrs):
        if tag not in KEEP and tag not in STRUCT:
            raw = self.get_starttag_text()
            self.repairs.append(raw)
            # The parser may have swallowed a real closing tag while hunting for '>'.
            m = re.search(r"</([a-z0-9]+)>$", raw)
            if m and m.group(1) in KEEP | STRUCT:
                self.stack[-1].kids.append(raw[:m.start()])
                self.handle_endtag(m.group(1))
            else:
                self.stack[-1].kids.append(raw)
            return
        node = Node(tag, attrs)
        self.stack[-1].kids.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if tag not in KEEP and tag not in STRUCT:  # e.g. the literal "</w>" in a tokenizer lesson
            self.repairs.append(f"</{tag}>")
            self.stack[-1].kids.append(f"</{tag}>")
            return
        heads = {"h1", "h2", "h3", "h4", "h5", "h6"}
        for i in range(len(self.stack) - 1, 0, -1):
            # As browsers do, any closing heading tag closes the open heading (<h4>…</h5>).
            if self.stack[i].tag == tag or (tag in heads and self.stack[i].tag in heads):
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].kids.append(data)


def safe_href(href):
    href = (href or "").strip()
    m = re.fullmatch(r"(\d{4})-[a-z0-9-]+\.html", href)
    if m:
        return f"#/lesson/n{int(m.group(1))}"
    return href if re.match(r"https?://", href) else None


def render(node):
    """Serialize a node to allowlisted HTML. Text is always escaped."""
    if isinstance(node, str):
        return html.escape(node, quote=False)
    if node.tag in ("script", "button"):
        return ""
    inner = "".join(render(k) for k in node.kids)
    if node.tag not in KEEP:
        return inner
    attrs = ""
    cls = [c for c in node.cls() if c in CLASSES]
    if cls:
        attrs += f' class="{" ".join(cls)}"'
    if node.tag == "a":
        href = safe_href(node.attrs.get("href"))
        if not href:
            return inner
        attrs += f' href="{html.escape(href)}"' + ('' if href.startswith("#") else ' target="_blank" rel="noopener"')
    return f"<{node.tag}{attrs}>" if node.tag in VOID else f"<{node.tag}{attrs}>{inner}</{node.tag}>"


def squash(s):
    return re.sub(r"\s+", " ", s).strip()


def block_of(node):
    if isinstance(node, str):
        return {"type": "text", "html": html.escape(node, quote=False)} if node.strip() else None
    for c in node.cls():
        if c in BLOCK_TYPES:
            return {"type": BLOCK_TYPES[c], "html": render(node)}
    if node.tag == "pre":
        return {"type": "code", "html": render(node), "source": node.text()}
    return {"type": "text", "html": render(node)}


def quiz_of(card):
    cat = next(card.find(lambda n: n.tag == "h4"), None)
    q = next(card.find(lambda n: n.tag == "p"), None)
    opts = list(card.find(lambda n: n.tag == "li"))
    exp = next(card.find(lambda n: n.tag == "div" and (n.attrs.get("id") or "").endswith("-exp")), None)
    right = [i for i, o in enumerate(opts) if re.search(r",\s*true\s*\)", o.attrs.get("onclick", ""))]
    return {"category": squash(cat.text()) if cat else "", "question": squash(q.text()) if q else "",
            "options": [squash(o.text()) for o in opts], "correct": right[0] if len(right) == 1 else -1,
            "explain": squash(exp.text()) if exp else "", "explain_html": render(exp)[5:-6] if exp else ""}


def is_chrome(node):
    """Quiz score banner and reset button: page furniture the app provides itself."""
    return isinstance(node, Node) and node.tag == "div" and (
        node.attrs.get("id") == "sensei-quiz-banner" or any(True for _ in node.find(lambda n: n.tag == "button")))


def convert(source, filename=""):
    tree = Tree()
    tree.feed(source)
    tree.close()
    body = next(tree.root.find(lambda n: n.tag == "body"), tree.root)
    doc = {"title": "", "module": None, "number": None, "track": "", "intro": [], "sections": [], "quiz": [],
           "prev": None, "next": None, "repairs": tree.repairs, "file": filename}
    m = re.match(r"(\d{4})-", filename)
    if m:
        doc["number"] = int(m.group(1))
    navs = [k for k in body.kids if isinstance(k, Node) and k.tag == "nav"]
    for a in (navs[-1].find(lambda n: n.tag == "a") if navs else []):
        hm = re.fullmatch(r"(\d{4})-[a-z0-9-]+\.html", a.attrs.get("href", ""))
        if hm:
            n = int(hm.group(1))
            if doc["number"] is not None and n < doc["number"]:
                doc["prev"] = n
            elif doc["number"] is not None and n > doc["number"]:
                doc["next"] = n
    for kid in body.kids:
        if isinstance(kid, str):
            if kid.strip():
                doc["intro"].append(block_of(kid))
        elif kid.tag == "h1":
            full = squash(kid.text())
            hm = re.search(r"(?:Module (\d+)|Track \d+), Lesson (\d+):\s*(.*)", full)
            doc["title"] = hm.group(3) if hm else full
            doc["heading"] = full
            if hm:
                doc["module"] = int(hm.group(1)) if hm.group(1) else None
                doc["number"] = doc["number"] or int(hm.group(2))
            if doc["number"]:  # lesson N teaches module N-1; some headings name the track instead of the module
                mod = doc["module"] if doc["module"] is not None else doc["number"] - 1
                doc["track"] = next((t for top, t in TRACKS if mod <= top), "")
        elif kid.tag in ("nav", "script"):
            continue
        elif kid.tag == "section":
            sec = {"id": kid.attrs.get("id", ""), "title": "", "blocks": []}
            for c in kid.kids:
                if isinstance(c, Node) and c.tag == "h2":
                    sec["title"] = squash(c.text())
                elif isinstance(c, Node) and "quiz-card" in c.cls():
                    doc["quiz"].append(quiz_of(c))
                elif is_chrome(c):
                    continue
                else:
                    b = block_of(c)
                    if b:
                        sec["blocks"].append(b)
            doc["sections"].append(sec)
        else:
            doc["intro"].append(block_of(kid))
    return doc


def strip_tags(fragment):
    known = "|".join(sorted(KEEP | STRUCT, key=len, reverse=True))
    return html.unescape(re.sub(rf"</?(?:{known})\b[^>]*>|<!--.*?-->|<!DOCTYPE[^>]*>", "", fragment, flags=re.S | re.I))


def doc_text(doc):
    """All learner-visible text of a converted lesson, in reading order."""
    parts = [doc.get("heading", doc["title"])] + [strip_tags(b["html"]) for b in doc["intro"]]
    for s in doc["sections"]:
        parts.append(s["title"])
        parts += [strip_tags(b["html"]) for b in s["blocks"]]
    for q in doc["quiz"]:
        parts += [q["category"], q["question"], *q["options"], q["explain"]]
    return "\n".join(parts)


def check(source, doc, known_numbers):
    """Gate 5 for one lesson. Returns [(name, passed, evidence)]."""
    out = []
    ref = re.sub(r"<head>.*?</head>|<script.*?</script>|<nav.*?</nav>", "", source, flags=re.S)
    ref = re.sub(r'<div id="sensei-quiz-banner".*?</div>', "", ref, flags=re.S)
    ref = re.sub(r"<div[^>]*>\s*<button.*?</button>\s*</div>", "", ref, flags=re.S)
    want, got = sorted(squash(strip_tags(ref)).split()), sorted(squash(doc_text(doc)).split())
    missing = len(want) - sum(1 for _ in _common(want, got))
    out.append(("Visible text carried over", want == got,
                f"{len(want)} words in the original, {len(got)} converted" + (f", {missing} not matched" if want != got else "")))
    pres = [strip_tags(p) for p in re.findall(r"<pre>(.*?)</pre>", source, flags=re.S)]
    mine = [strip_tags(p) for s in [{"blocks": doc["intro"]}] + doc["sections"] for b in s["blocks"]
            for p in re.findall(r"<pre>(.*?)</pre>", b["html"], flags=re.S)]
    out.append(("Code blocks carried over character for character", pres == mine, f"{len(pres)} in the original, {len(mine)} converted"))
    cards = len(re.findall(r'class="quiz-card"', source))
    good = [q for q in doc["quiz"] if q["question"] and len(q["options"]) >= 2 and q["correct"] >= 0 and q["explain"]]
    out.append(("Quiz questions carried over with their correct answer and explanation",
                cards == len(doc["quiz"]) == len(good), f"{cards} in the original, {len(good)} complete after conversion"))
    counts = {t: len(re.findall(rf'class="{c}"', source)) for c, t in BLOCK_TYPES.items()}
    everything = "".join(b["html"] for s in [{"blocks": doc["intro"]}] + doc["sections"] for b in s["blocks"])
    have = {t: len(re.findall(rf'class="{c}"', everything)) for c, t in BLOCK_TYPES.items()}
    out.append(("Mental models, warning boxes, concept cards and symbol tables keep their type", counts == have,
                ", ".join(f"{t} {have[t]}/{counts[t]}" for t in counts)))
    links = [n for n in (doc["prev"], doc["next"]) if n is not None]
    out.append(("Previous / next links resolve inside the app", all(n in known_numbers for n in links),
                f"links to lessons {links or 'none'}"))
    return out


def _common(a, b):
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            yield a[i]
            i += 1
            j += 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
