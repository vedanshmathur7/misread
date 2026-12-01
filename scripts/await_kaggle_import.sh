#!/usr/bin/env bash
# Wait for a Kaggle kernel to finish, then import its usable outputs, re-analyze, update README, commit & push.
# Usage: scripts/await_kaggle_import.sh <owner/kernel-slug> [max_checks]
set -u
KERNEL="$1"; MAX="${2:-72}"
cd "$(dirname "$0")/.."
OUT="$(mktemp -d)"
for i in $(seq 1 "$MAX"); do
  s=$(timeout 60 kaggle kernels status "$KERNEL" 2>&1 | grep -v outdated)
  echo "$(date +%H:%M) $s"
  case "$s" in
    *COMPLETE*|*ERROR*|*CANCEL*) break ;;
  esac
  sleep 300
done
timeout 600 kaggle kernels output "$KERNEL" -p "$OUT" 2>&1 | grep -v outdated | tail -5
mkdir -p "$OUT/ok"
# only import models whose run mostly succeeded
python3 - "$OUT" <<'EOF'
import json, glob, shutil, sys, os
out = sys.argv[1]
for f in glob.glob(os.path.join(out, "*.jsonl")):
    rows = [json.loads(l) for l in open(f)]
    errs = sum(1 for r in rows if r.get("error"))
    ok = rows and errs / len(rows) < 0.2
    print(os.path.basename(f), len(rows), "rows", errs, "errors ->", "import" if ok else "skip")
    if ok:
        shutil.copy(f, os.path.join(out, "ok"))
EOF
if ls "$OUT"/ok/*.jsonl >/dev/null 2>&1; then
  uv run misread kaggle-import --outputs "$OUT/ok"
  uv run misread analyze
  uv run python scripts/readme_results.py
  git add -A
  git commit -q -m "Add Kaggle results from $KERNEL

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01RPVtxJbs9H8aJsjt5T1awV" && GIT_TERMINAL_PROMPT=0 timeout 120 git push -q
  git log --oneline | head -1
else
  echo "no usable outputs to import"
fi
