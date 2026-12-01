"""misread CLI.

  misread generate --n 192 --out .          build the task set (+ evidence/factory_report.json)
  misread eval --models models.yaml         run multimodal models on the tasks (cached, resumable)
  misread analyze                           metrics, minimal-pair deltas, findings -> results/
  misread serve                             web console on http://127.0.0.1:8000
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(prog="misread")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="generate validated minimal-pair tasks")
    g.add_argument("--n", type=int, default=192)
    g.add_argument("--out", type=Path, default=Path("."))
    g.add_argument("--seed", type=int, default=1000)
    g.add_argument("--no-ocr", action="store_true")
    g.add_argument("--workers", type=int, default=None)

    e = sub.add_parser("eval", help="evaluate models on tasks")
    e.add_argument("--root", type=Path, default=Path("."))
    e.add_argument("--models", type=Path, default=Path("models.yaml"))
    e.add_argument("--only", nargs="*", default=None, help="model ids to run")
    e.add_argument("--repeats", type=int, default=None)
    e.add_argument("--limit", type=int, default=None)
    e.add_argument("--workers", type=int, default=6)

    a = sub.add_parser("analyze", help="compute metrics and findings")
    a.add_argument("--root", type=Path, default=Path("."))

    ke = sub.add_parser("kaggle-export", help="bundle tasks for the Kaggle GPU notebook")
    ke.add_argument("--root", type=Path, default=Path("."))
    ke.add_argument("--username", required=True)
    ke.add_argument("--models", default=None, help="only write a new kernel folder for these model ids")
    ke.add_argument("--slug", default="misread-open-vlm-eval-b")
    ki = sub.add_parser("kaggle-import", help="grade Kaggle notebook outputs")
    ki.add_argument("--root", type=Path, default=Path("."))
    ki.add_argument("--outputs", type=Path, required=True)

    s = sub.add_parser("serve", help="run the web console")
    s.add_argument("--root", type=Path, default=Path("."))
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--host", default="127.0.0.1")

    args = ap.parse_args(argv)
    if args.cmd == "generate":
        from .factory import generate
        print(f"Generating {args.n} minimal-pair tasks -> {args.out / 'tasks'}")
        rep = generate(args.n, args.out, seed0=args.seed, use_ocr=not args.no_ocr, workers=args.workers)
        print(json.dumps({k: rep[k] for k in ("requested", "accepted", "attempts", "acceptance_rate", "seconds")}))
        print("rejections by gate:", rep["rejections_by_gate"])
    elif args.cmd == "eval":
        from .evaluate import run_eval
        run_eval(args.root, args.models, only=args.only, repeats=args.repeats, limit=args.limit, workers=args.workers)
    elif args.cmd == "analyze":
        from .analyze import analyze
        analyze(args.root)
    elif args.cmd == "kaggle-export":
        from .kaggle_bridge import export, export_kernel
        if args.models:
            print("kernel at", export_kernel(args.root, args.username, args.models, args.slug))
        else:
            print("bundle at", export(args.root, args.username))
    elif args.cmd == "kaggle-import":
        from .kaggle_bridge import import_outputs
        print(import_outputs(args.root, args.outputs))
    elif args.cmd == "serve":
        import uvicorn
        from .server import make_app
        uvicorn.run(make_app(args.root), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
