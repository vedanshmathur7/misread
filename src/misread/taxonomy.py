"""The MISREAD task space.

A task is (skin, chart, trap, reasoning, difficulty, seed). Every task is rendered twice from the
same data: a CLEAN reference chart and a TRAP chart that differs in exactly one design decision.
Only (chart, reasoning) combinations where the trap is *expected to matter* are allowed, so each
cell of the matrix is a deliberate hypothesis about how charts mislead readers.
"""
from __future__ import annotations

CHARTS = ("bar", "grouped_bar", "stacked_bar", "line")

TRAPS = {
    "truncated_axis": "Bar baseline starts far above zero, so bar lengths stop being proportional to values.",
    "dual_axis": "Two series in the SAME unit drawn on two different y-axes, so visual crossings are not real crossings.",
    "log_scale": "Logarithmic y-axis: equal visual steps are equal ratios, not equal amounts.",
    "lookalike_colors": "Series colours are near-identical shades and legend order differs from line order.",
    "sparse_grid": "No gridlines and only a few y-axis ticks, so values must be interpolated by eye.",
    "reversed_time": "Time axis runs newest-to-oldest (right-to-left chronology), as in some reports.",
}

REASONING = {
    "value_read": "Read one value off the chart.",
    "extremum": "Find where a series is highest or lowest.",
    "compare_pair": "Decide which of two marks is larger.",
    "delta": "Compute the signed change between two time points.",
    "ratio": "Estimate how many times larger one value is than another.",
    "threshold_count": "Count points outside a normal range / below a target line.",
    "cross_count": "Count time points where one series is above another.",
    "largest_jump": "Find the period with the largest absolute increase.",
}

# trap -> list of (chart, reasoning) cells where that trap is a meaningful hypothesis.
CELLS: dict[str, list[tuple[str, str]]] = {
    "truncated_axis": [("bar", "ratio"), ("bar", "compare_pair"), ("bar", "value_read"), ("bar", "delta"),
                       ("grouped_bar", "ratio"), ("grouped_bar", "value_read")],
    "dual_axis": [("line", "cross_count"), ("line", "value_read")],
    "log_scale": [("line", "largest_jump"), ("line", "value_read"), ("line", "ratio"),
                  ("bar", "ratio"), ("bar", "value_read")],
    "lookalike_colors": [("line", "value_read"), ("line", "extremum"), ("line", "threshold_count"),
                         ("line", "cross_count"), ("grouped_bar", "extremum"), ("grouped_bar", "value_read"),
                         ("stacked_bar", "value_read"), ("stacked_bar", "extremum")],
    "sparse_grid": [("line", "value_read"), ("line", "threshold_count"), ("line", "delta"),
                    ("bar", "value_read"), ("bar", "delta"),
                    ("stacked_bar", "value_read"), ("stacked_bar", "compare_pair")],
    "reversed_time": [("line", "largest_jump"), ("line", "delta"), ("bar", "largest_jump"), ("bar", "delta")],
}

DIFFICULTY = {
    #           points  series(multi)  noise
    "easy":   {"n_points": 6, "n_series": 2, "vol": 0.10},
    "medium": {"n_points": 8, "n_series": 2, "vol": 0.16},
    "hard":   {"n_points": 11, "n_series": 3, "vol": 0.22},
}

# Answer kinds per reasoning type
ANSWER_KIND = {
    "value_read": "number", "delta": "number", "ratio": "number",
    "extremum": "label", "compare_pair": "label", "largest_jump": "label",
    "threshold_count": "integer", "cross_count": "integer",
}

# Reasoning types that need a time-ordered x-axis
NEEDS_TIME = {"delta", "largest_jump", "threshold_count", "cross_count"}


def all_cells() -> list[tuple[str, str, str]]:
    """(trap, chart, reasoning) triples in a stable order."""
    return [(t, c, r) for t, cells in CELLS.items() for (c, r) in cells]
