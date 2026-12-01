"""Answer checker: turns a free-text model response into a prediction and grades it.

The checker itself is tested by gate G8 (checker self-test), the visual-task analogue of mutation
testing: plausible wrong answers must FAIL, correctly-formatted variants of the truth must PASS.
"""
from __future__ import annotations

import re

_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
_NUM = re.compile(r"(?<![A-Za-z0-9])([-−–]?\s?\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?|[-−–]?\s?\.\d+)\s*([kKmM](?![a-z])|lakh|lac|million|thousand)?")


def extract_final(text: str) -> str:
    """Take what follows the last 'ANSWER:' marker, else the last non-empty line."""
    if not text:
        return ""
    m = list(re.finditer(r"answer\s*[:：]\s*(.+)", text, flags=re.IGNORECASE))
    if m:
        return m[-1].group(1).strip().strip("*`_ ").strip()
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def parse_number(s: str, want_negative_hint: bool = False) -> float | None:
    s2 = s.replace("₹", " ").replace("−", "-").replace("–", "-")
    m = _NUM.search(s2)
    if not m:
        return None
    raw = m.group(1).replace(",", "").replace(" ", "")
    try:
        v = float(raw)
    except ValueError:
        return None
    suf = (m.group(2) or "").lower()
    if suf in ("k", "thousand"):
        v *= 1e3
    elif suf in ("m", "million"):
        v *= 1e6
    # "lakh" is the unit for ₹ lakh metrics, so it is NOT a multiplier here.
    if want_negative_hint and v > 0 and re.search(r"\b(decrease|decreased|drop|dropped|fell|fall|declin|lower|down)", s, re.I):
        v = -v
    return v


def parse_integer(s: str) -> int | None:
    m = re.search(r"-?\d+", s.replace(",", ""))
    if m:
        return int(m.group(0))
    for w, i in _WORDS.items():
        if re.search(rf"\b{w}\b", s, re.I):
            return i
    return None


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s:.\-]", " ", s.lower())).strip(" .")


def parse_label(s: str, options: list[str]) -> str | None:
    ns = _norm(s)
    by_norm = {_norm(o): o for o in options}
    if ns in by_norm:
        return by_norm[ns]
    spans: dict[str, list[tuple[int, int]]] = {}
    for no, o in by_norm.items():
        found = [m.span() for m in re.finditer(rf"(?<![\w]){re.escape(no)}(?![\w])", ns)]
        if found:
            spans[o] = found
    # An option counts only if it occurs somewhere NOT inside an occurrence of a longer option
    # ("Mon" inside "Mon 2" is not a separate mention; "Day 1 ... Day 11" mentions both).
    hits = set()
    for o, ss in spans.items():
        for (a, b) in ss:
            inside = any(o2 != o and a2 <= a and b <= b2 and (b2 - a2) > (b - a)
                         for o2, ss2 in spans.items() for (a2, b2) in ss2)
            if not inside:
                hits.add(o)
                break
    return hits.pop() if len(hits) == 1 else None


def grade(response_text: str, answer: dict) -> dict:
    """answer = {kind, value, tolerance?, options?}. Returns {pred, correct, final}."""
    final = extract_final(response_text)
    kind = answer["kind"]
    if kind == "number":
        pred = parse_number(final, want_negative_hint=answer.get("signed", False))
        ok = pred is not None and abs(pred - answer["value"]) <= answer["tolerance"] + 1e-9
    elif kind == "integer":
        pred = parse_integer(final)
        ok = pred is not None and pred == answer["value"]
    else:
        pred = parse_label(final, answer["options"])
        ok = pred is not None and pred == answer["value"]
    return {"final": final, "pred": pred, "correct": bool(ok)}
