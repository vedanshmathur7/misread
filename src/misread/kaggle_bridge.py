"""Bridge to Kaggle GPUs for open-weights models (no heavy compute runs locally).

export: tasks/ -> kaggle/_build/dataset (prompts.jsonl + images/) + kernel folder, ready for
        `kaggle datasets create` and `kaggle kernels push`.
import: Kaggle kernel output (<model>.jsonl) -> graded records in results/raw/<model>.jsonl
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .checker import grade
from .evaluate import build_prompt, cache_key, load_tasks

DATASET_SLUG = "misread-tasks"
KERNEL_SLUG = "misread-open-vlm-eval"


def export_kernel(root: Path, username: str, models: str, slug: str) -> Path:
    """Write a kernel folder that runs `models` (comma-separated ids) against the existing dataset."""
    root = Path(root)
    kn = root / "kaggle" / "_build" / slug
    shutil.rmtree(kn, ignore_errors=True)
    kn.mkdir(parents=True)
    code = (root / "kaggle" / "open_vlm_eval.py").read_text(encoding="utf-8")
    code = code.replace('DEFAULT_RUN = "qwen2.5-vl-3b,llava-ov-7b"', f'DEFAULT_RUN = "{models}"')
    (kn / "open_vlm_eval.py").write_text(code, encoding="utf-8")
    (kn / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{username}/{slug}", "title": slug.replace("-", " "), "code_file": "open_vlm_eval.py",
        "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True,
        "enable_internet": True, "dataset_sources": [f"{username}/{DATASET_SLUG}"],
        "machine_shape": "NvidiaTeslaT4"}, indent=2))
    return kn


def export(root: Path, username: str) -> Path:
    root = Path(root)
    build = root / "kaggle" / "_build"
    ds, kn = build / "dataset", build / "kernel"
    shutil.rmtree(build, ignore_errors=True)
    (ds / "images").mkdir(parents=True)
    kn.mkdir(parents=True)
    with open(ds / "prompts.jsonl", "w", encoding="utf-8") as fh:
        for t in load_tasks(root):
            fh.write(json.dumps({"task_id": t["task_id"], "prompt": build_prompt(t["question"], t["data"])}) + "\n")
            for v in ("clean", "trap"):
                shutil.copy(t["dir"] / f"{v}.png", ds / "images" / f"{t['task_id']}__{v}.png")
    (ds / "dataset-metadata.json").write_text(json.dumps({
        "title": "MISREAD tasks", "id": f"{username}/{DATASET_SLUG}",
        "licenses": [{"name": "CC0-1.0"}]}, indent=2))
    shutil.copy(root / "kaggle" / "open_vlm_eval.py", kn / "open_vlm_eval.py")
    (kn / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{username}/{KERNEL_SLUG}", "title": "MISREAD open VLM eval", "code_file": "open_vlm_eval.py",
        "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True,
        "enable_internet": True, "dataset_sources": [f"{username}/{DATASET_SLUG}"],
        "machine_shape": "NvidiaTeslaT4"}, indent=2))
    return build


def import_outputs(root: Path, out_dir: Path) -> dict:
    root = Path(root)
    tasks = {t["task_id"]: t for t in load_tasks(root)}
    raw = root / "results" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    counts = {}
    for f in sorted(Path(out_dir).glob("*.jsonl")):
        recs = []
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            t = tasks.get(r["task_id"])
            if t is None:
                continue
            png = (t["dir"] / f"{r['variant']}.png").read_bytes()
            prompt = build_prompt(t["question"], t["data"])
            g = grade(r.get("text", ""), t["answer"])
            recs.append({"key": cache_key(r["model"], png, prompt, r["repeat"]), **r, **g,
                         "in_tok": None, "out_tok": None, "source": "kaggle"})
        (raw / f.name).write_text("".join(json.dumps(x, default=str) + "\n" for x in recs), encoding="utf-8")
        counts[f.stem] = len(recs)
    return counts
