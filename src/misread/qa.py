"""Answer engine #1 (vectorised). Computes the ground-truth answer from data only.

`solve` accepts an optional `values` override so the robustness gate can ask:
"would the answer change if a careful reader misjudged every mark by a few pixels?"
"""
from __future__ import annotations

import numpy as np


def solve(data: dict, question: dict, values: list[list[float]] | None = None):
    V = np.array(values if values is not None else [s["values"] for s in data["series"]], dtype=float)
    x = data["x"]
    p = question["params"]
    r = question["reasoning"]
    s = V[p["series"]] if "series" in p else None

    if r == "value_read":
        return float(s[p["x"]])
    if r == "extremum":
        i = int(np.argmax(s)) if p["which"] == "highest" else int(np.argmin(s))
        return x[i]
    if r == "compare_pair":
        i, j = p["x"]
        return x[i] if s[i] > s[j] else x[j]
    if r == "delta":
        i, j = p["x"]
        return float(s[j] - s[i])
    if r == "ratio":
        if p.get("mode") == "series":
            return float(V[p["a"], p["x"]] / V[p["b"], p["x"]])
        return float(s[p["a"]] / s[p["b"]])
    if r == "threshold_count":
        ref = data["reference"]
        if p["rule"] == "outside_band":
            return int(np.sum((s < ref["lo"]) | (s > ref["hi"])))
        return int(np.sum(s < ref["value"]))
    if r == "cross_count":
        return int(np.sum(V[p["a"]] > V[p["b"]]))
    if r == "largest_jump":
        d = np.diff(s)
        return x[int(np.argmax(d)) + 1]
    raise ValueError(r)


def is_degenerate(data: dict, question: dict) -> str | None:
    """Reject trivially uninteresting tasks (e.g. count = 0 or all points)."""
    r = question["reasoning"]
    ans = solve(data, question)
    n = len(data["x"])
    if r in ("threshold_count", "cross_count") and (ans == 0 or ans == n):
        return f"count is {ans} of {n} (trivial)"
    if r == "ratio" and not (1.15 <= ans <= 6.0):
        return f"ratio {ans:.2f} outside [1.15, 6]"
    if r == "largest_jump":
        V = np.array(question and data["series"][question["params"]["series"]]["values"], float)
        if np.max(np.diff(V)) <= 0:
            return "series never increases"
    if r == "delta" and abs(ans) < 1e-9:
        return "zero change"
    return None
