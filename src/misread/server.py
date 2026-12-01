"""MISREAD Console backend: serves the static UI and a small JSON API."""
from __future__ import annotations

import base64
import json
import random
from importlib import resources
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from .checker import grade
from .factory import build
from .gates import GATES
from .sampler import TaskSpec, list_skins, load_skin
from .taxonomy import CELLS, DIFFICULTY, REASONING, TRAPS


class GenReq(BaseModel):
    skin: str
    chart: str
    trap: str
    reasoning: str
    difficulty: str = "medium"
    seed: int | None = None


class HumanReq(BaseModel):
    task_id: str
    variant: str
    answer: str
    name: str | None = None


def make_app(root: Path) -> FastAPI:
    root = Path(root).resolve()
    tdir = root / "tasks"
    app = FastAPI(title="MISREAD Console")
    static = resources.files("misread").joinpath("console")

    def manifest() -> list[dict]:
        p = tdir / "manifest.jsonl"
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]

    def summary() -> dict | None:
        p = root / "results" / "summary.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def responses_for(task_id: str) -> list[dict]:
        out = []
        raw = root / "results" / "raw"
        if raw.exists():
            for f in raw.glob("*.jsonl"):
                for line in f.read_text(encoding="utf-8").splitlines():
                    if task_id in line:
                        r = json.loads(line)
                        if r.get("task_id") == task_id and not r.get("error"):
                            out.append({k: r.get(k) for k in ("model", "variant", "repeat", "final", "pred", "correct", "text")})
        return out

    @app.get("/", response_class=HTMLResponse)
    def index():
        return static.joinpath("index.html").read_text(encoding="utf-8")

    @app.get("/static/{name}")
    def static_file(name: str):
        f = static.joinpath(name)
        if not f.is_file():
            raise HTTPException(404)
        return FileResponse(str(f))

    @app.get("/api/taxonomy")
    def taxonomy():
        return {
            "skins": [{"id": s, "display": load_skin(s)["display"], "why": load_skin(s)["why_it_matters"]} for s in list_skins()],
            "traps": TRAPS, "reasoning": REASONING, "difficulty": list(DIFFICULTY),
            "cells": {t: [list(c) for c in cells] for t, cells in CELLS.items()}, "gates": GATES,
        }

    @app.get("/api/overview")
    def overview():
        fr = root / "evidence" / "factory_report.json"
        return {"n_tasks": len(manifest()),
                "factory": json.loads(fr.read_text()) if fr.exists() else None,
                "summary": summary()}

    @app.get("/api/tasks")
    def tasks():
        s = summary() or {}
        pairs = s.get("pairs", {})
        return [{**m, "results": pairs.get(m["task_id"], {})} for m in manifest()]

    @app.get("/api/task/{task_id}")
    def task(task_id: str):
        d = tdir / task_id
        if not d.is_dir() or "/" in task_id or ".." in task_id:
            raise HTTPException(404)
        rd = lambda n: json.loads((d / n).read_text(encoding="utf-8"))  # noqa: E731
        meta = {v: rd(f"meta_{v}.json") for v in ("clean", "trap")}
        return {"task_id": task_id, "data": rd("data.json"), "question": rd("question.json"),
                "answer": rd("answer.json"), "gates": rd("gates.json"),
                "marks": {v: meta[v]["marks"] for v in meta}, "responses": responses_for(task_id)}

    @app.get("/api/img/{task_id}/{variant}.png")
    def img(task_id: str, variant: str):
        if variant not in ("clean", "trap") or "/" in task_id or ".." in task_id:
            raise HTTPException(404)
        f = tdir / task_id / f"{variant}.png"
        if not f.exists():
            raise HTTPException(404)
        return FileResponse(str(f), media_type="image/png")

    @app.post("/api/generate")
    def generate(req: GenReq):
        if (req.chart, req.reasoning) not in [tuple(c) for c in CELLS.get(req.trap, [])]:
            raise HTTPException(400, "that chart/question type is not a valid cell for this trap")
        seed0 = req.seed if req.seed is not None else random.randint(0, 10_000_000)
        attempts = []
        for i in range(25):
            spec = TaskSpec(req.skin, req.chart, req.trap, req.reasoning, req.difficulty, seed0 + i)
            b = build(spec, use_ocr=True)
            if b["accepted"]:
                return {
                    "accepted": True, "attempts": attempts, "spec": spec.to_dict(), "task_id": spec.task_id,
                    "question": b["question"], "answer": b["answer"], "gates": b["gates"], "data": b["data"],
                    "images": {v: base64.b64encode(b["images"][v]).decode() for v in ("clean", "trap")},
                    "marks": {v: b["metas"][v]["marks"] for v in ("clean", "trap")},
                }
            attempts.append({"seed": spec.seed, "stage": b["stage"], "reasons": b["reasons"][:2]})
        return {"accepted": False, "attempts": attempts}

    @app.get("/api/human/next")
    def human_next():
        ms = manifest()
        if not ms:
            raise HTTPException(404, "no tasks")
        m = random.choice(ms)
        v = random.choice(["clean", "trap"])
        q = json.loads((tdir / m["task_id"] / "question.json").read_text(encoding="utf-8"))
        a = json.loads((tdir / m["task_id"] / "answer.json").read_text(encoding="utf-8"))
        return {"task_id": m["task_id"], "variant": v, "question": q["text"], "kind": q["kind"],
                "options": a.get("options"), "unit": a.get("unit")}

    @app.post("/api/human")
    def human(req: HumanReq):
        d = tdir / req.task_id
        if not d.is_dir() or req.variant not in ("clean", "trap"):
            raise HTTPException(404)
        ans = json.loads((d / "answer.json").read_text(encoding="utf-8"))
        g = grade(f"ANSWER: {req.answer}", ans)
        rec = {"task_id": req.task_id, "variant": req.variant, "answer": req.answer, "correct": g["correct"],
               "pred": g["pred"], "name": (req.name or "")[:40]}
        (root / "results").mkdir(exist_ok=True)
        with open(root / "results" / "human.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        models = [r for r in responses_for(req.task_id) if r["variant"] == req.variant]
        meta = json.loads((d / f"meta_{req.variant}.json").read_text(encoding="utf-8"))
        return {**rec, "truth": ans["value"], "tolerance": ans.get("tolerance"), "models": models,
                "marks": meta["marks"]}

    return app
