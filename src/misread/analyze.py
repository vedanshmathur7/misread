"""Turns raw graded responses into findings.

Core idea: every task is a minimal pair, so for each model and trap we measure the PAIRED effect
  delta = accuracy(clean) - accuracy(trap)
with a task-level bootstrap CI, plus the flip rate (clean right -> trap wrong). Because the two images
differ in one design decision only, a significant delta is causal evidence that the trap causes the error.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import yaml

from .evaluate import load_tasks

DIMS = ("trap", "reasoning", "skin", "chart", "difficulty")


def _load_raw(root: Path) -> list[dict]:
    recs = []
    for f in sorted((root / "results" / "raw").glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not r.get("error"):
                recs.append(r)
    return recs


def _boot_ci(x: np.ndarray, B: int = 2000, seed: int = 0) -> tuple[float, float]:
    if len(x) == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(B, len(x)))
    m = x[idx].mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def analyze(root: Path) -> dict:
    root = Path(root)
    tasks = {t["task_id"]: t for t in load_tasks(root)}
    recs = _load_raw(root)
    prices = {}
    mpath = root / "models.yaml"
    if mpath.exists():
        for m in yaml.safe_load(mpath.read_text())["models"]:
            prices[m["id"]] = m.get("price") or {}

    # per (model, task, variant): mean correctness over repeats; also keep numeric preds
    acc = defaultdict(list)
    preds = defaultdict(list)
    tok = defaultdict(lambda: [0, 0, 0])  # in, out, calls
    for r in recs:
        if r["task_id"] not in tasks:
            continue
        acc[(r["model"], r["task_id"], r["variant"])].append(1.0 if r["correct"] else 0.0)
        if isinstance(r.get("pred"), (int, float)) and not isinstance(r.get("pred"), bool):
            preds[(r["model"], r["task_id"], r["variant"])].append(float(r["pred"]))
        t = tok[r["model"]]
        t[0] += r.get("in_tok") or 0
        t[1] += r.get("out_tok") or 0
        t[2] += 1
    models = sorted({k[0] for k in acc})

    def spec(tid):
        return tasks[tid]["data"]["spec"]

    out = {"models": [], "n_tasks": len(tasks), "by": {}, "pairs": {}, "bias": [], "findings": []}

    for m in models:
        tids = [tid for tid in tasks if (m, tid, "clean") in acc and (m, tid, "trap") in acc]
        if not tids:
            continue
        c = np.array([np.mean(acc[(m, t, "clean")]) for t in tids])
        tr = np.array([np.mean(acc[(m, t, "trap")]) for t in tids])
        d = c - tr
        flips = int(np.sum((c >= 0.5) & (tr < 0.5)))
        rev = int(np.sum((c < 0.5) & (tr >= 0.5)))
        # stability: fraction of (task, variant) cells whose repeats all agree
        cells = [acc[(m, t, v)] for t in tids for v in ("clean", "trap")]
        multi = [x for x in cells if len(x) > 1]
        stab = float(np.mean([len(set(x)) == 1 for x in multi])) if multi else None
        p = prices.get(m, {})
        ti, to, calls = tok[m]
        cost = (ti * p.get("in", 0) + to * p.get("out", 0)) / 1e6 if p else None
        n_correct = float(sum(sum(acc[(m, t, v)]) for t in tids for v in ("clean", "trap")))
        out["models"].append({
            "model": m, "n_tasks": len(tids),
            "acc_clean": float(c.mean()), "acc_clean_ci": _boot_ci(c),
            "acc_trap": float(tr.mean()), "acc_trap_ci": _boot_ci(tr),
            "delta": float(d.mean()), "delta_ci": _boot_ci(d),
            "flips": flips, "reverse_flips": rev, "stability": stab,
            "calls": calls, "cost_usd": round(cost, 4) if cost is not None else None,
            "cost_per_correct_usd": round(cost / n_correct, 6) if cost and n_correct else None,
        })
        # breakdowns
        for dim in DIMS + ("cell",):
            groups = defaultdict(list)
            for i, t in enumerate(tids):
                groups[f"{spec(t)['trap']}/{spec(t)['reasoning']}" if dim == "cell" else spec(t)[dim]].append(i)
            for g, ix in groups.items():
                ix = np.array(ix)
                out["by"].setdefault(dim, []).append({
                    "model": m, "group": g, "n": int(len(ix)),
                    "acc_clean": float(c[ix].mean()), "acc_trap": float(tr[ix].mean()),
                    "delta": float(d[ix].mean()), "delta_ci": _boot_ci(d[ix]),
                })
        # per task pair (for the console)
        for i, t in enumerate(tids):
            out["pairs"].setdefault(t, {})[m] = {"clean": float(c[i]), "trap": float(tr[i])}
        # numeric bias: signed relative error, trap vs clean, per trap & reasoning
        bias = defaultdict(lambda: {"clean": [], "trap": []})
        for t in tids:
            truth = tasks[t]["answer"]["value"]
            if tasks[t]["answer"]["kind"] != "number" or not truth:
                continue
            for v in ("clean", "trap"):
                for pv in preds.get((m, t, v), []):
                    bias[(spec(t)["trap"], spec(t)["reasoning"])][v].append((pv - truth) / abs(truth))
        for (trap, reasoning), b in bias.items():
            if len(b["clean"]) >= 3 and len(b["trap"]) >= 3:
                out["bias"].append({"model": m, "trap": trap, "reasoning": reasoning,
                                    "median_rel_err_clean": float(np.median(b["clean"])),
                                    "median_rel_err_trap": float(np.median(b["trap"])),
                                    "n": len(b["trap"])})

    # human baseline (Beat-the-AI answers collected in the console)
    hpath = root / "results" / "human.jsonl"
    if hpath.exists():
        hs = [json.loads(x) for x in hpath.read_text(encoding="utf-8").splitlines() if x.strip()]
        by_v = defaultdict(list)
        for h in hs:
            by_v[h["variant"]].append(1.0 if h["correct"] else 0.0)
        out["human"] = {v: {"n": len(x), "acc": float(np.mean(x))} for v, x in by_v.items()}

    out["findings"] = _findings(out)
    out["coverage"] = _coverage(tasks)
    rdir = root / "results"
    rdir.mkdir(exist_ok=True)
    (rdir / "summary.json").write_text(json.dumps(out, indent=2, default=float), encoding="utf-8")
    (rdir / "REPORT.md").write_text(_report_md(out), encoding="utf-8")
    print(f"analyzed {len(recs)} responses from {len(out['models'])} models -> results/summary.json, results/REPORT.md")
    for f in out["findings"]:
        print(" •", f)
    return out


def _coverage(tasks: dict) -> dict:
    cov = {dim: Counter() for dim in DIMS}
    for t in tasks.values():
        for dim in DIMS:
            cov[dim][t["data"]["spec"][dim]] += 1
    return {dim: dict(c) for dim, c in cov.items()}


def _findings(out: dict) -> list[str]:
    f = []
    trap_rows = [r for r in out["by"].get("trap", []) if r["n"] >= 4]
    sig = [r for r in trap_rows if r["delta_ci"][0] > 0]
    sig.sort(key=lambda r: -r["delta"])
    for r in sig[:3]:
        f.append(f"{r['model']}: a {r['group'].replace('_', ' ')} drops accuracy by {100 * r['delta']:.0f} points "
                 f"({100 * r['acc_clean']:.0f}% -> {100 * r['acc_trap']:.0f}%, 95% CI "
                 f"{100 * r['delta_ci'][0]:.0f}–{100 * r['delta_ci'][1]:.0f}, n={r['n']} pairs).")
    for b in sorted(out["bias"], key=lambda b: -abs(b["median_rel_err_trap"] - b["median_rel_err_clean"]))[:2]:
        f.append(f"{b['model']} on {b['trap'].replace('_', ' ')} / {b['reasoning'].replace('_', ' ')}: median error "
                 f"{100 * b['median_rel_err_clean']:+.0f}% on the clean chart vs {100 * b['median_rel_err_trap']:+.0f}% "
                 f"with the trap.")
    helps = [r for r in out["by"].get("cell", []) if r["n"] >= 6 and r["delta"] <= -0.15]
    if helps:
        by_cell = defaultdict(list)
        for r in helps:
            by_cell[r["group"]].append(r)
        cell, rows = max(by_cell.items(), key=lambda kv: len(kv[1]))
        f.append(f"Not every trap hurts: {cell.replace('_', ' ').replace('/', ' / ')} *raises* accuracy for "
                 f"{len(rows)} of {len(out['models'])} models (e.g. {rows[0]['model']} "
                 f"{100 * rows[0]['acc_clean']:.0f}% -> {100 * rows[0]['acc_trap']:.0f}%), likely because the zoomed axis "
                 f"makes values easier to read.")
    if out["models"]:
        best = max(out["models"], key=lambda m: m["acc_trap"])
        f.append(f"Best model on trap charts: {best['model']} ({100 * best['acc_trap']:.0f}% on trap charts vs "
                 f"{100 * best['acc_clean']:.0f}% on clean).")
    if out.get("human"):
        h = out["human"]
        f.append("Human baseline: " + ", ".join(f"{v} {100 * x['acc']:.0f}% (n={x['n']})" for v, x in h.items()) + ".")
    return f


def _report_md(out: dict) -> str:
    L = ["# MISREAD — evaluation report", "", f"Tasks: {out['n_tasks']} minimal pairs ({2 * out['n_tasks']} images).", ""]
    L += ["## Headline findings", ""] + [f"- {x}" for x in out["findings"]] + [""]
    L += ["## Models", "", "| model | clean acc | trap acc | Δ (95% CI) | flips | stability | cost $ | $/correct |",
          "|---|---|---|---|---|---|---|---|"]
    for m in sorted(out["models"], key=lambda m: -m["acc_trap"]):
        st = f"{100 * m['stability']:.0f}%" if m["stability"] is not None else "–"
        L.append(f"| {m['model']} | {100 * m['acc_clean']:.1f}% | {100 * m['acc_trap']:.1f}% | "
                 f"{100 * m['delta']:+.1f} ({100 * m['delta_ci'][0]:+.0f}, {100 * m['delta_ci'][1]:+.0f}) | "
                 f"{m['flips']}/{m['reverse_flips']} | {st} | {m['cost_usd'] if m['cost_usd'] is not None else '–'} | "
                 f"{m['cost_per_correct_usd'] if m['cost_per_correct_usd'] is not None else '–'} |")
    L += ["", "flips = clean correct & trap wrong / clean wrong & trap correct. Stability = share of cells whose "
               "repeated runs agree.", ""]
    for dim in ("trap", "cell", "reasoning", "skin", "difficulty"):
        rows = out["by"].get(dim, [])
        if not rows:
            continue
        L += [f"## By {dim}", "", "| model | " + dim + " | n | clean | trap | Δ (95% CI) |", "|---|---|---|---|---|---|"]
        for r in sorted(rows, key=lambda r: (r["group"], r["model"])):
            L.append(f"| {r['model']} | {r['group']} | {r['n']} | {100 * r['acc_clean']:.0f}% | {100 * r['acc_trap']:.0f}% | "
                     f"{100 * r['delta']:+.0f} ({100 * r['delta_ci'][0]:+.0f}, {100 * r['delta_ci'][1]:+.0f}) |")
        L.append("")
    if out["bias"]:
        L += ["## Numeric bias (median signed relative error)", "", "| model | trap | reasoning | clean | trap |",
              "|---|---|---|---|---|"]
        for b in out["bias"]:
            L.append(f"| {b['model']} | {b['trap']} | {b['reasoning']} | {100 * b['median_rel_err_clean']:+.1f}% | "
                     f"{100 * b['median_rel_err_trap']:+.1f}% |")
    return "\n".join(L) + "\n"
