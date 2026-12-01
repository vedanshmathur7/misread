"""The factory: spec -> data -> question/answer -> minimal-pair images -> gates -> task package."""
from __future__ import annotations

import json
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import qa
from .gates import GATES, ocr_check, run_gates, sha
from .render import render
from .sampler import TaskSpec, list_skins, sample
from .taxonomy import all_cells

DIFFS = ("easy", "medium", "hard")
MAX_ATTEMPTS = 40

_OCR = None


def get_ocr():
    """Lazy per-process OCR engine. Returns callable(png_bytes) -> [joined lowercase text]."""
    global _OCR
    if _OCR is None:
        import tempfile

        import rapidocr_onnxruntime
        import yaml
        from rapidocr_onnxruntime import RapidOCR

        # one ONNX thread per worker process: the factory already parallelises across processes
        cfg_path = Path(rapidocr_onnxruntime.__file__).parent / "config.yaml"
        cfg = yaml.safe_load(cfg_path.read_text())
        for sec in cfg.values():
            if isinstance(sec, dict):
                for k in ("intra_op_num_threads", "inter_op_num_threads"):
                    if k in sec:
                        sec[k] = 1
        for sec in ("Det", "Cls", "Rec"):  # keep the package's model paths (relative to its folder)
            if sec in cfg and isinstance(cfg[sec].get("model_path"), str) and not Path(cfg[sec]["model_path"]).is_absolute():
                cfg[sec]["model_path"] = str(cfg_path.parent / cfg[sec]["model_path"])
        tmp = Path(tempfile.gettempdir()) / f"misread_ocr_{os.getpid()}.yaml"
        tmp.write_text(yaml.safe_dump(cfg))
        eng = RapidOCR(config_path=str(tmp))

        def _run(png: bytes):
            res, _ = eng(png)
            joined = "".join((r[1] or "") for r in (res or [])).lower().replace(" ", "")
            return [joined]
        _OCR = _run
    return _OCR


def build(spec: TaskSpec, use_ocr: bool = True) -> dict:
    """Try to build one task. Returns a dict with accepted flag, reasons and (if accepted) artifacts."""
    try:
        data, q = sample(spec)
    except (ValueError, KeyError, IndexError) as e:
        return {"accepted": False, "stage": "sample", "reasons": [f"sample: {e}"]}
    why = qa.is_degenerate(data, q)
    if why:
        return {"accepted": False, "stage": "degenerate", "reasons": [why]}

    truth = qa.solve(data, q)
    answer = {"kind": q["kind"], "value": truth, "unit": data["unit"], "signed": q["reasoning"] == "delta"}
    if q["kind"] == "label":
        answer["options"] = q["options"]
    data_hash = sha(data)  # ground truth frozen BEFORE rendering

    images, metas = {}, {}
    for v in ("clean", spec.trap):
        png, meta = render(data, v)
        images["clean" if v == "clean" else "trap"] = png
        metas["clean" if v == "clean" else "trap"] = meta

    gates = run_gates(data, q, answer, images, metas, data_hash)
    failed = [g for g in GATES if not gates[g]["pass"]]
    if not failed and use_ocr:  # slowest check last, only for otherwise-valid tasks
        probs = ocr_check(images, metas, get_ocr())
        gates["G4_render_matches"]["ocr"] = "; ".join(probs) or "all printed labels read back by OCR"
        if probs:
            gates["G4_render_matches"]["pass"] = False
            gates["G4_render_matches"]["detail"] = "; ".join(probs)
            failed = ["G4_render_matches"]
    out = {"accepted": not failed, "stage": "gates", "reasons": [f"{g}: {gates[g]['detail']}" for g in failed],
           "failed_gates": failed, "task_id": spec.task_id}
    if not failed:
        out.update({"data": data, "question": q, "answer": answer, "images": images, "metas": metas,
                    "gates": gates, "data_hash": data_hash})
    return out


def write_task(root: Path, built: dict) -> dict:
    d = root / built["task_id"]
    d.mkdir(parents=True, exist_ok=True)
    # data-first: ground truth files are written before any image
    for name in ("data", "question", "answer"):
        (d / f"{name}.json").write_text(json.dumps(built[name], indent=2, ensure_ascii=False), encoding="utf-8")
    for v in ("clean", "trap"):
        (d / f"{v}.png").write_bytes(built["images"][v])
        (d / f"meta_{v}.json").write_text(json.dumps(built["metas"][v]), encoding="utf-8")
    (d / "gates.json").write_text(json.dumps(built["gates"], indent=2), encoding="utf-8")
    spec = built["data"]["spec"]
    return {
        "task_id": built["task_id"], **spec,
        "question": built["question"]["text"], "kind": built["answer"]["kind"],
        "answer": built["answer"]["value"], "tolerance": built["answer"].get("tolerance"),
        "data_sha256": built["data_hash"],
        "png_sha256": {v: sha(built["images"][v]) for v in ("clean", "trap")},
    }


def _init_worker():
    for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[k] = "1"


def _slot_job(args):
    slot, cell, skin, diff, seed0, use_ocr = args
    trap, chart, reasoning = cell
    rejects = Counter()
    for attempt in range(MAX_ATTEMPTS):
        spec = TaskSpec(skin, chart, trap, reasoning, diff, seed0 + slot * 1000 + attempt)
        b = build(spec, use_ocr=use_ocr)
        if b["accepted"]:
            return slot, b, attempt + 1, rejects
        for g in b.get("failed_gates") or [b["stage"]]:
            rejects[g] += 1
    return slot, None, MAX_ATTEMPTS, rejects


def plan_slots(n: int) -> list[tuple]:
    """Round-robin over every (trap, chart, reasoning) x skin cell so coverage is balanced."""
    cells = all_cells()
    skins = list_skins()
    grid = [(c, s) for c in cells for s in skins]
    slots = []
    for i in range(n):
        c, s = grid[i % len(grid)]
        diff = DIFFS[(i + i // len(grid)) % 3]
        slots.append((i, c, s, diff))
    return slots


def generate(n: int, out: Path, seed0: int = 1000, use_ocr: bool = True, workers: int | None = None,
             log=print) -> dict:
    out = Path(out)
    (out / "tasks").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    slots = plan_slots(n)
    workers = workers or max(1, (os.cpu_count() or 2) - 2)
    manifest, rej_total, attempts_total, failed_slots = [], Counter(), 0, []
    jobs = [(i, c, s, d, seed0, use_ocr) for (i, c, s, d) in slots]
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as ex:
        futs = [ex.submit(_slot_job, j) for j in jobs]
        for k, f in enumerate(as_completed(futs), 1):
            slot, b, attempts, rejects = f.result()
            attempts_total += attempts
            rej_total.update(rejects)
            if b is None:
                failed_slots.append(slots[slot])
            else:
                manifest.append(write_task(out / "tasks", b))
            if k % 20 == 0 or k == len(futs):
                log(f"  {k}/{len(futs)} slots  accepted={len(manifest)}  attempts={attempts_total}  "
                    f"{time.time() - t0:.0f}s")
    manifest.sort(key=lambda r: r["task_id"])
    with open(out / "tasks" / "manifest.jsonl", "w", encoding="utf-8") as fh:
        for r in manifest:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    report = {
        "requested": n, "accepted": len(manifest), "attempts": attempts_total,
        "acceptance_rate": round(len(manifest) / max(1, attempts_total), 4),
        "rejections_by_gate": dict(rej_total.most_common()),
        "unfilled_slots": [{"trap": c[0], "chart": c[1], "reasoning": c[2], "skin": s, "difficulty": d}
                           for (_, c, s, d) in failed_slots],
        "seconds": round(time.time() - t0, 1), "seed0": seed0, "ocr": use_ocr,
    }
    (out / "evidence").mkdir(parents=True, exist_ok=True)
    (out / "evidence" / "factory_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
