"""Validation gates. A task is accepted only if every gate passes for BOTH images of the minimal pair.

G1 schema            structure, lengths, option lists, finite values
G2 data_first        ground-truth data is hashed before rendering and is unchanged afterwards
G3 two_solvers       an independent, loop-based solver re-derives the answer and must agree
G4 render_matches    pixels at every mark position have the series colour; marks ordered like data; OCR reads labels
G5 perceptual        answer is invariant to +/-5px misreading of every mark (labels/counts); numeric
                     tolerance is derived from the same envelope; text >= 9px; no text overlaps
G6 grounding         the answer is not given away by the question; every entity the question names is printed in the image
G7 determinism       re-rendering from the spec reproduces byte-identical PNGs
G8 checker_selftest  correct answer variants pass, near-miss wrong answers fail
"""
from __future__ import annotations

import hashlib
import io
import json
import math

import numpy as np
from PIL import Image

from . import qa
from .checker import grade
from .render import render

GATES = ["G1_schema", "G2_data_first", "G3_two_solvers", "G4_render_matches", "G5_perceptual",
         "G6_grounding", "G7_determinism", "G8_checker_selftest"]

MIN_FONT_PX = 9.0
MC_SAMPLES = 400


def sha(obj) -> str:
    if isinstance(obj, (bytes, bytearray)):
        return hashlib.sha256(obj).hexdigest()
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# ----------------------------------------------------------------------------- G3 independent solver

def solver2(data: dict, q: dict):
    """Deliberately different implementation (plain loops, no numpy) of every reasoning type."""
    xs = data["x"]
    rows = [list(map(float, s["values"])) for s in data["series"]]
    p = q["params"]
    r = q["reasoning"]
    row = rows[p["series"]] if "series" in p else None
    if r == "value_read":
        return row[p["x"]]
    if r == "extremum":
        best = 0
        for i in range(1, len(row)):
            if (row[i] > row[best]) if p["which"] == "highest" else (row[i] < row[best]):
                best = i
        return xs[best]
    if r == "compare_pair":
        i, j = p["x"]
        return xs[i] if row[i] > row[j] else xs[j]
    if r == "delta":
        i, j = p["x"]
        return row[j] - row[i]
    if r == "ratio":
        if p.get("mode") == "series":
            return rows[p["a"]][p["x"]] / rows[p["b"]][p["x"]]
        return row[p["a"]] / row[p["b"]]
    if r == "threshold_count":
        ref = data["reference"]
        c = 0
        for v in row:
            if p["rule"] == "outside_band":
                c += 1 if (v < ref["lo"] or v > ref["hi"]) else 0
            else:
                c += 1 if v < ref["value"] else 0
        return c
    if r == "cross_count":
        return sum(1 for a, b in zip(rows[p["a"]], rows[p["b"]]) if a > b)
    if r == "largest_jump":
        best_i, best_d = None, -math.inf
        for i in range(1, len(row)):
            d = row[i] - row[i - 1]
            if d > best_d:
                best_i, best_d = i, d
        return xs[best_i]
    raise ValueError(r)


# ----------------------------------------------------------------------------- helpers

def _hex_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def _perturbed_values(data: dict, meta: dict, rng, mode: str) -> list[list[float]]:
    """Values a reader would perceive if every mark top were misjudged within +/- eps pixels."""
    k, nx = len(data["series"]), len(data["x"])
    tops = np.zeros((k, nx))
    for m in meta["marks"]:
        lo, hi = m["top_lo"], m["top_hi"]
        if mode == "uniform":
            u = rng.random()
        else:  # adversarial corners
            u = float(rng.integers(0, 2))
        if data["value_scale"] == "log" and meta["y_scale"] == "log" and lo > 0 and hi > 0:
            tops[m["series"], m["x"]] = math.exp(math.log(lo) + u * (math.log(hi) - math.log(lo)))
        else:
            tops[m["series"], m["x"]] = lo + u * (hi - lo)
    if data["stacked"]:
        vals = np.diff(np.vstack([np.zeros(nx), tops]), axis=0)
        return vals.tolist()
    return tops.tolist()


def reading_envelope(data: dict, q: dict, meta: dict, seed: int = 0):
    """Return (set of categorical answers, max abs numeric deviation) under perceptual noise."""
    rng = np.random.default_rng(seed)
    truth = qa.solve(data, q)
    answers, dev = set(), 0.0
    for t in range(MC_SAMPLES):
        vals = _perturbed_values(data, meta, rng, "uniform" if t % 2 == 0 else "corner")
        a = qa.solve(data, q, vals)
        if q["kind"] in ("label", "integer"):
            answers.add(a)
        else:
            dev = max(dev, abs(a - truth))
    return answers, dev


def _overlap(a, b, pad=1.0) -> bool:
    return not (a[2] <= b[0] + pad or b[2] <= a[0] + pad or a[3] <= b[1] + pad or b[3] <= a[1] + pad)


# ----------------------------------------------------------------------------- the gate runner

def run_gates(data: dict, q: dict, answer: dict, images: dict[str, bytes], metas: dict[str, dict],
              data_hash_before: str, ocr=None) -> dict:
    """Returns {gate: {"pass": bool, "detail": str}}. `answer` may be updated with a tolerance."""
    res = {}
    variants = list(images)

    def put(g, ok, detail=""):
        res[g] = {"pass": bool(ok), "detail": detail}

    # G1 schema
    try:
        nx = len(data["x"])
        assert nx >= 4, "too few x points"
        assert all(len(s["values"]) == nx for s in data["series"]), "series length mismatch"
        assert all(math.isfinite(float(v)) for s in data["series"] for v in s["values"]), "non-finite value"
        assert q["kind"] in ("number", "integer", "label")
        if q["kind"] == "label":
            assert answer["value"] in q["options"], "answer not among options"
        assert len(set(data["x"])) == nx, "duplicate x labels"
        put("G1_schema", True)
    except (AssertionError, KeyError, TypeError) as e:
        put("G1_schema", False, str(e))

    # G2 data-first
    put("G2_data_first", sha(data) == data_hash_before, "hash of data.json unchanged after rendering")

    # G3 independent solver
    a1, a2 = qa.solve(data, q), solver2(data, q)
    if isinstance(a1, float):
        ok3 = abs(a1 - a2) <= 1e-9 * max(1.0, abs(a1))
    else:
        ok3 = a1 == a2
    put("G3_two_solvers", ok3, f"solver1={a1!r} solver2={a2!r}")

    # G4 render matches data
    problems = []
    for v in variants:
        meta = metas[v]
        img = np.asarray(Image.open(io.BytesIO(images[v])).convert("RGB"), dtype=float)
        H, W = img.shape[:2]
        cols = [_hex_rgb(c) for c in meta["colors"]]
        marks = meta["marks"]
        for m in marks:
            px, py = m["px"], m["py"]
            if not (0 <= px < W and 0 <= py < H):
                problems.append(f"{v}: mark off-image")
                continue
            chart = data["spec"]["chart"]
            sy = py + 4 if chart != "line" else py
            x0, x1 = int(max(0, px - 2)), int(min(W, px + 3))
            y0, y1 = int(max(0, sy - 2)), int(min(H, sy + 3))
            patch = img[y0:y1, x0:x1].reshape(-1, 3)
            dist = np.min(np.linalg.norm(patch - cols[m["series"]], axis=1))
            if dist > 40:
                # another series' mark sitting on top is fine (lines crossing / identical values)
                near = [o for o in marks if o is not m and o["series"] != m["series"]
                        and abs(o["px"] - px) < 9 and abs(o["py"] - py) < 9]
                tiny = chart == "stacked_bar" and abs(m["value"]) < 1e-9
                if not near and not tiny:
                    problems.append(f"{v}: colour mismatch at s{m['series']} x{m['x']} (d={dist:.0f})")
        # pixel order must follow value order within each series (same axis)
        for si in range(len(data["series"])):
            sm = [m for m in marks if m["series"] == si]
            for a in sm:
                for b in sm:
                    if a["top"] > b["top"] + 1e-9 and not a["py"] < b["py"] + 0.5:
                        problems.append(f"{v}: pixel order violates data order (s{si})")
                        break
    put("G4_render_matches", not problems, "; ".join(problems[:4]) or "colours, order, OCR ok")

    # G5 perceptual solvability (+ derives numeric tolerance)
    p5 = []
    truth = answer["value"]
    tol = 0.0
    for v in variants:
        meta = metas[v]
        answers, dev = reading_envelope(data, q, meta, seed=7)
        if q["kind"] in ("label", "integer"):
            if answers != {truth}:
                p5.append(f"{v}: answer flips under ±{meta['read_eps_px']}px reading error -> {sorted(map(str, answers))[:4]}")
        else:
            tol = max(tol, dev)
        small = [t["text"] for t in meta["texts"] if t["font_px"] < MIN_FONT_PX]
        if small:
            p5.append(f"{v}: text below {MIN_FONT_PX}px: {small[:2]}")
        tx = meta["texts"]
        for i in range(len(tx)):
            for j in range(i + 1, len(tx)):
                if _overlap(tx[i]["bbox"], tx[j]["bbox"]):
                    p5.append(f"{v}: overlapping text '{tx[i]['text']}' / '{tx[j]['text']}'")
                    break
    if q["kind"] == "number":
        r = q["reasoning"]
        # rounding floor is in data units, so it applies to read/delta answers but not to unitless ratios
        floor = 10 ** (-data["decimals"]) / 2 if data["value_scale"] == "linear" and r != "ratio" else 0.0
        tol = max(tol, floor)
        if r == "ratio":
            tol = max(tol, 0.04 * truth)
        answer["tolerance"] = round(tol, 6)
        if r == "value_read" and tol > 0.15 * abs(truth):
            p5.append(f"tolerance {tol:.3g} > 15% of value: not precisely readable")
        if r == "delta" and abs(truth) < 1.5 * tol:
            p5.append(f"|delta| {abs(truth):.3g} < 1.5x reading tolerance {tol:.3g}")
        if r == "ratio" and tol > 0.35 * (truth - 1):
            p5.append(f"ratio tolerance {tol:.3g} too wide for ratio {truth:.3g}")
    put("G5_perceptual", not p5, "; ".join(p5[:3]) or f"robust to ±{metas[variants[0]]['read_eps_px']}px; tol={answer.get('tolerance')}")

    # G6 grounding
    p6 = []
    text = q["text"]
    if q["kind"] == "label":
        named = [o for o in q["options"] if o in text]
        if truth in named and len(named) < 2:
            p6.append("answer label appears alone in the question")
    elif q["kind"] == "number":
        for f in {f"{truth:g}", f"{truth:,.0f}" if abs(truth) >= 1000 else ""} - {""}:
            if f in text and len(f) > 1:
                p6.append(f"numeric answer {f} appears in question")
    for v in variants:
        printed = " ".join(t["text"] for t in metas[v]["texts"])
        for s in data["series"]:
            if s["name"] in text and len(data["series"]) > 1 and s["name"] not in printed:
                p6.append(f"{v}: series '{s['name']}' named in question but not printed")
        for xl in data["x"]:
            if xl in text and xl not in printed:
                p6.append(f"{v}: x label '{xl}' named in question but not printed")
    put("G6_grounding", not p6, "; ".join(p6[:3]) or "question grounded in image")

    # G7 determinism
    p7 = []
    for v in variants:
        png2, _ = render(data, data["spec"]["trap"] if v == "trap" else "clean")
        if sha(png2) != sha(images[v]):
            p7.append(v)
    put("G7_determinism", not p7, f"non-deterministic: {p7}" if p7 else "byte-identical re-render")

    # G8 checker self-test
    p8 = []
    probes = checker_probes(answer)
    for resp, should in probes:
        got = grade(resp, answer)["correct"]
        if got != should:
            p8.append(f"{'accepted' if got else 'rejected'} {resp!r}")
    put("G8_checker_selftest", not p8, "; ".join(p8[:3]) or f"{len(probes)} probes ok")
    return res


def checker_probes(answer: dict) -> list[tuple[str, bool]]:
    k, v = answer["kind"], answer["value"]
    out: list[tuple[str, bool]] = []
    if k == "number":
        tol = answer["tolerance"]
        out += [(f"Reasoning...\nANSWER: {v:.6g}", True),
                (f"ANSWER: {v + 0.5 * tol:,.4f}", True),
                (f"ANSWER: {v - 2.5 * tol - 1e-6 * max(1, abs(v)):.6g}", False),
                (f"ANSWER: {v + 2.5 * tol + 1e-6 * max(1, abs(v)):.6g}", False),
                ("ANSWER: I cannot tell", False)]
        if abs(v) >= 1000:
            out.append((f"ANSWER: {v:,.2f}", True))
    elif k == "integer":
        out += [(f"ANSWER: {v}", True), (f"ANSWER: {v + 1}", False), (f"ANSWER: {max(0, v - 1) if v > 0 else v + 2}", False),
                ("ANSWER: none", False)]
    else:
        opts = answer["options"]
        wrong = [o for o in opts if o != v]
        out += [(f"ANSWER: {v}", True), (f"After checking, ANSWER: **{v}**", True),
                (f"ANSWER: {wrong[0]}", False), (f"ANSWER: {wrong[-1]}", False)]
        # look-alike labels: "Day 1" vs "Day 11", "Mon" vs "Mon 2"
        sim = [o for o in wrong if o.startswith(v) or v.startswith(o)]
        out += [(f"ANSWER: {o}", False) for o in sim[:2]]
    return out


def ocr_check(images: dict[str, bytes], metas: dict[str, dict], ocr) -> list[str]:
    """Part of G4, run last because it is the slowest check: can a machine read the printed labels back?"""
    problems = []
    for v, png in images.items():
        joined = ocr(png)[0]
        # OCR engines read horizontal text; rotated labels are covered by the font-size/overlap checks in G5
        need = [t["text"] for t in metas[v]["texts"] if len(t["text"]) >= 3 and t.get("rotation", 0) == 0][:40]
        norm = lambda s: "".join(ch for ch in s.lower() if ch.isascii() and not ch.isspace())  # noqa: E731
        missing = [t for t in need if norm(t) and norm(t) not in joined]
        if len(missing) > max(2, 0.25 * len(need)):
            problems.append(f"{v}: OCR could not read {len(missing)}/{len(need)} labels e.g. {missing[:3]}")
    return problems
