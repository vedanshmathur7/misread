"""Build a static, read-only copy of the MISREAD console for GitHub Pages.

Every GET endpoint is frozen to a JSON file by calling the real FastAPI app, so the data is exactly what
`misread serve` returns. Two things need a server and are replaced in the browser by static/static-shim.js:
  * Factory "Generate pair" shows a pre-validated task from the committed 192 that matches the chosen
    domain / trap / chart / question (live generation needs matplotlib + OCR: run `make serve`).
  * Beat the AI grades in the browser with a simplified grader and does not record answers.

usage: uv run python scripts/build_static.py [out_dir]   (default: site/)
"""
from __future__ import annotations

import json
import shutil
import sys
from importlib import resources
from pathlib import Path

from fastapi.testclient import TestClient

from misread.server import make_app

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "site").resolve()

SHIM = r"""/* Static-site shim: answers the console's /api/* calls from frozen JSON files. */
(() => {
  const BASE = new URL(".", document.baseURI).href;
  const realFetch = window.fetch.bind(window);
  const j = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json" } });
  const get = async (p) => { const r = await realFetch(BASE + p); if (!r.ok) throw new Error(p + " " + r.status); return r.json(); };
  let manifest = null;
  const tasks = async () => (manifest ??= await get("api/tasks.json"));
  const b64 = async (url) => {
    const buf = new Uint8Array(await (await realFetch(url)).arrayBuffer());
    let s = ""; for (let i = 0; i < buf.length; i += 0x8000) s += String.fromCharCode(...buf.subarray(i, i + 0x8000));
    return btoa(s);
  };
  const num = (s) => {
    s = String(s).replace(/[₹,]/g, "").replace(/[−–]/g, "-").trim();
    const m = s.match(/-?\d*\.?\d+(?:e[+-]?\d+)?\s*([kKmM])?/);
    if (!m) return null;
    let v = parseFloat(m[0]); const suf = (m[1] || "").toLowerCase();
    if (suf === "k") v *= 1e3; else if (suf === "m") v *= 1e6;
    return v;
  };
  const grade = (ans, a) => {
    if (a.kind === "label") { const n = (x) => String(x).toLowerCase().replace(/\s+/g, " ").trim(); return n(ans) === n(a.value); }
    const v = a.kind === "integer" ? parseInt(String(ans).replace(/,/g, ""), 10) : num(ans);
    if (v == null || Number.isNaN(v)) return false;
    const tol = a.tolerance ?? (a.kind === "integer" ? 0 : Math.abs(a.value) * 1e-6);
    return Math.abs(v - a.value) <= tol + 1e-9;
  };
  window.fetch = async (input, opts = {}) => {
    const url = typeof input === "string" ? input : input.url;
    if (!url.startsWith("/api/")) return realFetch(input, opts);
    const path = url.slice(5);
    try {
      if (path === "taxonomy" || path === "overview" || path === "tasks") return j(await get(`api/${path}.json`));
      if (path.startsWith("task/")) return j(await get(`api/task/${path.slice(5)}.json`));
      if (path === "generate") {
        const q = JSON.parse(opts.body);
        const all = await tasks();
        const sc = (m) => (m.trap === q.trap) * 8 + (m.chart === q.chart) * 4 + (m.reasoning === q.reasoning) * 4 + (m.skin === q.skin) * 2 + (m.difficulty === q.difficulty);
        const best = Math.max(...all.map(sc));
        const pool = all.filter((m) => sc(m) === best);
        const m = pool[Math.floor(Math.random() * pool.length)];
        const t = await get(`api/task/${encodeURIComponent(m.task_id)}.json`);
        await new Promise((r) => setTimeout(r, 600));
        return j({ accepted: true, attempts: [], spec: t.data.spec, task_id: t.task_id, question: t.question, answer: t.answer,
          gates: t.gates, data: t.data, marks: t.marks,
          images: { clean: await b64(`${BASE}api/img/${m.task_id}/clean.png`), trap: await b64(`${BASE}api/img/${m.task_id}/trap.png`) } });
      }
      if (path === "human/next") {
        const all = await tasks();
        const m = all[Math.floor(Math.random() * all.length)];
        const t = await get(`api/task/${encodeURIComponent(m.task_id)}.json`);
        return j({ task_id: m.task_id, variant: Math.random() < 0.5 ? "clean" : "trap", question: t.question.text, kind: t.question.kind,
          options: t.answer.options, unit: t.answer.unit });
      }
      if (path === "human") {
        const q = JSON.parse(opts.body);
        const t = await get(`api/task/${encodeURIComponent(q.task_id)}.json`);
        return j({ ...q, correct: grade(q.answer, t.answer), truth: t.answer.value, tolerance: t.answer.tolerance,
          models: t.responses.filter((r) => r.variant === q.variant), marks: t.marks[q.variant] });
      }
    } catch (e) { return new Response(String(e), { status: 500 }); }
    return new Response("not found", { status: 404 });
  };
})();
"""

BANNER = ('<div style="background:#176EB8;color:#fff;font:500 13px/1.4 system-ui,sans-serif;padding:8px 16px;text-align:center">'
          'Static read-only demo of the MISREAD console. Factory shows pre-validated tasks from the committed 192; '
          'Beat the AI uses a simplified grader and stores nothing. For live generation run '
          '<code style="background:rgba(255,255,255,.18);padding:1px 5px;border-radius:4px">make serve</code> · '
          '<a style="color:#fff;text-decoration:underline" href="https://github.com/vedanshmathur7/misread">source on GitHub</a></div>')


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "static").mkdir(parents=True)
    (OUT / "api" / "task").mkdir(parents=True)
    client = TestClient(make_app(ROOT))
    con = resources.files("misread").joinpath("console")

    html = con.joinpath("index.html").read_text(encoding="utf-8")
    html = html.replace('href="/static/', 'href="static/').replace('<script src="/static/app.js">',
                                                                    '<script src="static/static-shim.js"></script>\n<script src="static/app.js">')
    html = html.replace("<body>", "<body>\n" + BANNER, 1)
    (OUT / "index.html").write_text(html, encoding="utf-8")
    (OUT / "static" / "style.css").write_text(con.joinpath("style.css").read_text(encoding="utf-8"), encoding="utf-8")
    app_js = con.joinpath("app.js").read_text(encoding="utf-8").replace("/api/img/", "api/img/")
    (OUT / "static" / "app.js").write_text(app_js, encoding="utf-8")
    (OUT / "static" / "static-shim.js").write_text(SHIM, encoding="utf-8")

    for name in ("taxonomy", "overview", "tasks"):
        r = client.get(f"/api/{name}")
        r.raise_for_status()
        (OUT / "api" / f"{name}.json").write_text(r.text, encoding="utf-8")
    tasks = json.loads((OUT / "api" / "tasks.json").read_text())
    for m in tasks:
        tid = m["task_id"]
        r = client.get(f"/api/task/{tid}")
        r.raise_for_status()
        (OUT / "api" / "task" / f"{tid}.json").write_text(r.text, encoding="utf-8")
        d = OUT / "api" / "img" / tid
        d.mkdir(parents=True)
        for v in ("clean", "trap"):
            shutil.copyfile(ROOT / "tasks" / tid / f"{v}.png", d / f"{v}.png")
    (OUT / ".nojekyll").write_text("")
    print(f"static site: {OUT} ({len(tasks)} tasks)")


if __name__ == "__main__":
    main()
