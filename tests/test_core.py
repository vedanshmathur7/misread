import pytest

from misread import qa
from misread.checker import grade, parse_label, parse_number
from misread.factory import build
from misread.gates import sha, solver2
from misread.render import render
from misread.sampler import TaskSpec, sample
from misread.taxonomy import all_cells


@pytest.mark.parametrize("text,expected", [
    ("ANSWER: 1,250", 1250.0), ("ANSWER: ₹ 1,250 lakh", 1250.0), ("ANSWER: 5.63e+06", 5.63e6),
    ("ANSWER: 50K", 50000.0), ("ANSWER: 1.2M users", 1.2e6), ("ANSWER: −12", -12.0), ("ANSWER: 7 mmHg", 7.0),
])
def test_parse_number(text, expected):
    from misread.checker import extract_final
    assert parse_number(extract_final(text)) == pytest.approx(expected)


def test_delta_sign_words():
    assert parse_number("dropped by 12", want_negative_hint=True) == -12


def test_label_prefix_confusion():
    opts = ["Day 1", "Day 11", "Mon", "Mon 2"]
    assert parse_label("Day 1", opts) == "Day 1"
    assert parse_label("Day 11", opts) == "Day 11"
    assert parse_label("It was Mon 2.", opts) == "Mon 2"
    assert parse_label("either Day 1 or Day 11", opts) is None  # ambiguous answers are wrong


def test_grade_tolerance():
    a = {"kind": "number", "value": 100.0, "tolerance": 2.0}
    assert grade("ANSWER: 101.5", a)["correct"]
    assert not grade("ANSWER: 103", a)["correct"]


@pytest.mark.parametrize("cell", all_cells())
def test_two_solvers_agree_every_cell(cell):
    trap, chart, reasoning = cell
    for seed in range(3):
        try:
            data, q = sample(TaskSpec("finance", chart, trap, reasoning, "medium", seed))
        except (ValueError, KeyError):
            continue
        a1, a2 = qa.solve(data, q), solver2(data, q)
        assert (a1 == pytest.approx(a2)) if isinstance(a1, float) else a1 == a2


def test_render_is_deterministic_and_pair_differs():
    data, _ = sample(TaskSpec("clinical", "line", "dual_axis", "cross_count", "medium", 3))
    c1, _ = render(data, "clean")
    c2, _ = render(data, "clean")
    t1, _ = render(data, "dual_axis")
    assert sha(c1) == sha(c2)
    assert sha(c1) != sha(t1)


def test_build_accepts_and_is_reproducible():
    spec = TaskSpec("operations", "bar", "sparse_grid", "delta", "easy", 11)
    for s in range(spec.seed, spec.seed + 20):
        b = build(TaskSpec(spec.skin, spec.chart, spec.trap, spec.reasoning, spec.difficulty, s), use_ocr=False)
        if b["accepted"]:
            b2 = build(TaskSpec(spec.skin, spec.chart, spec.trap, spec.reasoning, spec.difficulty, s), use_ocr=False)
            assert sha(b["images"]["trap"]) == sha(b2["images"]["trap"])
            assert b["answer"] == b2["answer"]
            assert all(g["pass"] for g in b["gates"].values())
            return
    pytest.fail("no accepted task in 20 seeds")
