"""End-to-end check of evaluate-cache format -> analyze, using a scripted fake model in a temp dir."""
import json
import shutil
from pathlib import Path

from misread.analyze import analyze
from misread.checker import grade
from misread.evaluate import build_prompt, cache_key, load_tasks

ROOT = Path(__file__).resolve().parents[1]


def test_analyze_detects_a_trap_effect(tmp_path):
    src = ROOT / "tasks"
    rows = [json.loads(x) for x in (src / "manifest.jsonl").read_text().splitlines()][:24]
    (tmp_path / "tasks").mkdir()
    for r in rows:
        shutil.copytree(src / r["task_id"], tmp_path / "tasks" / r["task_id"])
    (tmp_path / "tasks" / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    raw = tmp_path / "results" / "raw"
    raw.mkdir(parents=True)
    recs = []
    for t in load_tasks(tmp_path):
        truth = t["answer"]["value"]
        for v in ("clean", "trap"):
            # scripted model: always right on clean, always wrong on trap
            if v == "clean":
                text = f"ANSWER: {truth}"
            elif t["answer"]["kind"] == "label":
                text = "ANSWER: " + next(o for o in t["answer"]["options"] if o != truth)
            else:
                text = f"ANSWER: {truth * 3 + 7}"
            g = grade(text, t["answer"])
            png = (t["dir"] / f"{v}.png").read_bytes()
            recs.append({"key": cache_key("fake", png, build_prompt(t["question"], t["data"]), 0), "model": "fake",
                         "task_id": t["task_id"], "variant": v, "repeat": 0, "text": text, "error": None, **g})
    (raw / "fake.jsonl").write_text("".join(json.dumps(r, default=str) + "\n" for r in recs))
    out = analyze(tmp_path)
    m = out["models"][0]
    assert m["acc_clean"] == 1.0 and m["acc_trap"] == 0.0
    assert m["delta_ci"][0] > 0.9 and m["flips"] == len(rows)
    assert (tmp_path / "results" / "REPORT.md").exists()
