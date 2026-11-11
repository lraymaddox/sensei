"""The lesson document: what the reading view shows.

Two block shapes share one document. Converted curriculum lessons carry
`html` (allowlisted markup from the original file). Generated lessons carry
plain-text fields written by the lesson writer. This module holds the
deterministic Sensei-protocol checks for generated documents.
"""
import re

from .convert import strip_tags

GREEK = re.compile(r"[α-ωΑ-Ω]")
FORMULA_STEPS = {"symbols": "symbol table", "plain": "plain-English statement", "derivation": "step-by-step derivation",
                 "example": "numerical example", "intuition": "one-line intuition"}
MIN_MENTAL_MODELS, MIN_WARNINGS, QUIZ_QUESTIONS = 3, 2, 5


def block_text(b):
    if "html" in b:
        return strip_tags(b["html"])
    if b["type"] == "formula":
        syms = " ".join(f"{s.get('symbol', '')} {s.get('name', '')} {s.get('meaning', '')}" for s in b.get("symbols") or [])
        return "\n".join([str(b.get("formula", "")), syms, str(b.get("plain", "")), *map(str, b.get("derivation") or []),
                          str(b.get("example", "")), str(b.get("intuition", ""))])
    if b["type"] == "code":
        return str(b.get("source", "")) + "\n" + str(b.get("output") or "")
    return (str(b.get("title", "")) + "\n" if b.get("title") else "") + str(b.get("text", ""))


def text_of(doc):
    parts = [doc.get("title", "")] + [block_text(b) for b in doc.get("intro", [])]
    for s in doc["sections"]:
        parts.append(s.get("title", ""))
        parts += [block_text(b) for b in s["blocks"]]
    return "\n".join(parts)


def counts(doc):
    blocks = list(doc.get("intro", [])) + [b for s in doc["sections"] for b in s["blocks"]]
    joined = "".join(b.get("html", "") for b in blocks)
    def n(t, cls):
        return max(sum(b["type"] == t for b in blocks), len(re.findall(f'class="{cls}"', joined)))
    return {"mental_models": n("mental_model", "mental-model"), "warnings": n("warning", "warning-box"),
            "formulas": sum(b["type"] == "formula" for b in blocks), "code": max(sum(b["type"] == "code" for b in blocks), joined.count("<pre>")),
            "quiz": len(doc.get("quiz", []))}


def _filled(v):
    return bool(v and (v.strip() if isinstance(v, str) else True))


def section_problems(sec):
    """Shape and protocol problems inside one generated section."""
    blocks = sec.get("blocks")
    if not isinstance(blocks, list) or not blocks or not all(isinstance(b, dict) for b in blocks):
        return ["blocks must be a non-empty list of objects"]
    out = []
    for i, b in enumerate(blocks):
        t, where = b.get("type"), f"block {i + 1}"
        if t in ("text", "mental_model", "warning"):
            if not _filled(b.get("text")):
                out.append(f"{where} ({t}) has no text")
        elif t == "concept":
            if not _filled(b.get("title")) or not _filled(b.get("text")):
                out.append(f"{where} (concept) needs a title and text")
        elif t == "code":
            if not _filled(b.get("source")):
                out.append(f"{where} (code) has no source")
            b.pop("output", None)  # output only ever comes from the sandbox
            b.pop("ok", None)
        elif t == "formula":
            if not _filled(b.get("formula")):
                out.append(f"{where} (formula) has no formula")
            syms = b.get("symbols")
            if not isinstance(syms, list) or not syms or not all(
                    isinstance(s, dict) and _filled(s.get("symbol")) and _filled(s.get("meaning")) for s in syms):
                out.append(f"{where} (formula) is missing its symbol table: every symbol needs 'symbol' and 'meaning'")
            der = b.get("derivation")
            if not isinstance(der, list) or len(der) < 2 or not all(_filled(x) for x in der):
                out.append(f"{where} (formula) needs a step-by-step derivation of at least 2 steps, one operation per step")
            for k in ("plain", "example", "intuition"):
                if not _filled(b.get(k)):
                    out.append(f"{where} (formula) is missing its {FORMULA_STEPS[k]}")
        else:
            out.append(f"{where} has unknown type {t!r}")
    if not any(b.get("type") == "mental_model" for b in blocks):
        out.append("the section needs at least one mental_model block")
    if not any(b.get("type") == "warning" for b in blocks):
        out.append("the section needs at least one warning block (a key insight, risk or edge case)")
    return out


def lesson_problems(doc):
    """Cross-section protocol problems. Returns [(section index or None, problem)]."""
    out, defined = [], set()
    for si, sec in enumerate(doc["sections"]):
        for bi, b in enumerate(sec["blocks"]):
            if b.get("type") == "formula":
                for s in b.get("symbols") or []:
                    defined.update(GREEK.findall(str(s.get("symbol", ""))))
            used = set(GREEK.findall(block_text(b) if b.get("type") != "code" else "")) - defined
            if used:
                out.append((si, f"block {bi + 1} uses the symbol(s) {' '.join(sorted(used))} before any symbol table defines them"))
                defined |= used
    c = counts(doc)
    if c["mental_models"] < MIN_MENTAL_MODELS:
        out.append((None, f"the lesson has {c['mental_models']} mental models; it needs at least {MIN_MENTAL_MODELS}"))
    if c["warnings"] < MIN_WARNINGS:
        out.append((None, f"the lesson has {c['warnings']} warning boxes; it needs at least {MIN_WARNINGS}"))
    if c["code"] < 1:
        out.append((None, "the lesson has no runnable code; it needs at least one code block"))
    return out
