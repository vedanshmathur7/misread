"""Evaluation harness: run multimodal models on every (task, variant) and grade with the checker.

* Every call is cached in results/raw/<model>.jsonl keyed by (model, image sha, prompt, repeat),
  so runs are resumable and re-grading never costs money.
* Providers: anthropic (official SDK), gemini (REST), openai-compatible (OpenRouter / OpenAI / any
  OpenAI-style endpoint), and `import` for responses produced elsewhere (our Kaggle GPU notebook).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv

from .checker import grade

SYSTEM = (
    "You are answering a question about a chart image. Read the chart carefully. "
    "Write brief reasoning (at most 6 short lines), then finish with a final line exactly of the form\n"
    "ANSWER: <answer>"
)


def format_hint(q: dict, data: dict) -> str:
    k = q["kind"]
    if k == "number":
        if q["reasoning"] == "ratio":
            return "The final answer must be a single number (for example 1.8), no units."
        return (f"The final answer must be a single number in {data['unit']} without the unit"
                + (", negative if it decreased." if q["reasoning"] == "delta" else "."))
    if k == "integer":
        return "The final answer must be a single whole number."
    return f"The final answer must be exactly one {data['x_name']} label as printed on the chart."


def build_prompt(q: dict, data: dict) -> str:
    return f"{q['text']}\n\n{format_hint(q, data)}"


# ----------------------------------------------------------------------------- providers

class Provider:
    def __init__(self, cfg: dict):
        self.cfg = cfg

    def available(self) -> tuple[bool, str]:
        return True, ""

    def call(self, png: bytes, prompt: str) -> dict:
        raise NotImplementedError


class AnthropicProvider(Provider):
    def available(self):
        if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
            return True, ""
        return False, "ANTHROPIC_API_KEY not set"

    def call(self, png, prompt):
        import anthropic
        if not hasattr(self, "_client"):
            self._client = anthropic.Anthropic(max_retries=4, timeout=180.0)
        kwargs = {}
        if self.cfg.get("effort"):
            kwargs["output_config"] = {"effort": self.cfg["effort"]}
        r = self._client.messages.create(
            model=self.cfg["model"],
            max_tokens=int(self.cfg.get("max_tokens", 16000)),
            system=SYSTEM,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                             "data": base64.standard_b64encode(png).decode()}},
                {"type": "text", "text": prompt},
            ]}],
            **kwargs,
        )
        text = "".join(b.text for b in r.content if b.type == "text")
        return {"text": text, "in_tok": r.usage.input_tokens, "out_tok": r.usage.output_tokens,
                "stop": r.stop_reason, "request_id": getattr(r, "_request_id", None)}


class GeminiProvider(Provider):
    def available(self):
        k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        return (bool(k), "" if k else "GEMINI_API_KEY not set")

    def call(self, png, prompt):
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.cfg['model']}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": SYSTEM}]},
            "contents": [{"role": "user", "parts": [
                {"inline_data": {"mime_type": "image/png", "data": base64.b64encode(png).decode()}},
                {"text": prompt}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": int(self.cfg.get("max_tokens", 8192))},
        }
        r = _post_retry(url, body, headers={"x-goog-api-key": key})
        j = r.json()
        cands = j.get("candidates") or []
        text = "".join(p.get("text", "") for p in (cands[0].get("content", {}).get("parts", []) if cands else []))
        u = j.get("usageMetadata", {})
        return {"text": text, "in_tok": u.get("promptTokenCount"), "out_tok": u.get("candidatesTokenCount"),
                "stop": cands[0].get("finishReason") if cands else "none"}


class OpenAICompatProvider(Provider):
    def available(self):
        env = self.cfg.get("key_env", "OPENROUTER_API_KEY")
        return (bool(os.environ.get(env)), "" if os.environ.get(env) else f"{env} not set")

    def call(self, png, prompt):
        base = self.cfg.get("base_url", "https://openrouter.ai/api/v1")
        key = os.environ[self.cfg.get("key_env", "OPENROUTER_API_KEY")]
        body = {
            "model": self.cfg["model"],
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(png).decode()}},
                    {"type": "text", "text": prompt}]},
            ],
            "max_tokens": int(self.cfg.get("max_tokens", 4096)),
        }
        if self.cfg.get("temperature", 0) is not None:
            body["temperature"] = self.cfg.get("temperature", 0)
        r = _post_retry(f"{base}/chat/completions", body, headers={"Authorization": f"Bearer {key}"})
        j = r.json()
        ch = (j.get("choices") or [{}])[0]
        u = j.get("usage") or {}
        return {"text": (ch.get("message") or {}).get("content") or "", "in_tok": u.get("prompt_tokens"),
                "out_tok": u.get("completion_tokens"), "stop": ch.get("finish_reason")}


class ImportProvider(Provider):
    """Responses computed elsewhere (e.g. kaggle/ notebook) and dropped into results/raw/<id>.jsonl."""

    def available(self):
        return False, "import-only (run kaggle/open_vlm_eval.py on a Kaggle GPU, then `misread eval --import`)"


PROVIDERS = {"anthropic": AnthropicProvider, "gemini": GeminiProvider, "openai_compat": OpenAICompatProvider,
             "import": ImportProvider}


def _post_retry(url, body, headers, tries=5):
    delay = 2.0
    for i in range(tries):
        try:
            r = httpx.post(url, json=body, headers=headers, timeout=180)
            if r.status_code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(float(r.headers.get("retry-after", delay)))
                delay *= 2
                continue
            r.raise_for_status()
            return r
        except (httpx.TransportError,) as e:
            if i == tries - 1:
                raise
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("unreachable")


# ----------------------------------------------------------------------------- task loading

def load_tasks(root: Path) -> list[dict]:
    tdir = Path(root) / "tasks"
    out = []
    for line in (tdir / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        m = json.loads(line)
        d = tdir / m["task_id"]
        out.append({
            "task_id": m["task_id"], "dir": d,
            "data": json.loads((d / "data.json").read_text(encoding="utf-8")),
            "question": json.loads((d / "question.json").read_text(encoding="utf-8")),
            "answer": json.loads((d / "answer.json").read_text(encoding="utf-8")),
        })
    return out


def cache_key(model_id: str, png: bytes, prompt: str, repeat: int) -> str:
    h = hashlib.sha256()
    for part in (model_id.encode(), hashlib.sha256(png).digest(), prompt.encode(), str(repeat).encode()):
        h.update(part)
    return h.hexdigest()[:32]


def run_eval(root: Path, models_path: Path, only=None, repeats=None, limit=None, workers=6):
    load_dotenv(Path(root) / ".env")
    cfg = yaml.safe_load(Path(models_path).read_text(encoding="utf-8"))
    tasks = load_tasks(root)
    if limit:
        tasks = tasks[:limit]
    raw_dir = Path(root) / "results" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    for mc in cfg["models"]:
        if only and mc["id"] not in only:
            continue
        prov = PROVIDERS[mc["provider"]](mc)
        ok, why = prov.available()
        if not ok:
            print(f"[skip] {mc['id']}: {why}")
            continue
        reps = repeats or int(mc.get("repeats", 1))
        path = raw_dir / f"{mc['id']}.jsonl"
        done = set()
        if path.exists():
            for ln in path.read_text(encoding="utf-8").splitlines():
                try:
                    rec = json.loads(ln)
                    if not rec.get("error"):
                        done.add(rec["key"])
                except json.JSONDecodeError:
                    pass
        jobs = []
        for t in tasks:
            prompt = build_prompt(t["question"], t["data"])
            for variant in ("clean", "trap"):
                png = (t["dir"] / f"{variant}.png").read_bytes()
                for r in range(reps):
                    key = cache_key(mc["id"], png, prompt, r)
                    if key not in done:
                        jobs.append((t, variant, r, png, prompt, key))
        print(f"[run] {mc['id']}: {len(jobs)} calls to make ({len(done)} cached)")
        lock = threading.Lock()
        n_ok = n_err = 0
        t0 = time.time()

        def work(job):
            t, variant, r, png, prompt, key = job
            st = time.time()
            try:
                out = prov.call(png, prompt)
                err = None
            except Exception as e:  # noqa: BLE001 - we log every failure and keep going
                out, err = {"text": ""}, f"{type(e).__name__}: {str(e)[:300]}"
            g = grade(out.get("text", ""), t["answer"])
            return {"key": key, "model": mc["id"], "task_id": t["task_id"], "variant": variant, "repeat": r,
                    "latency_s": round(time.time() - st, 2), "error": err, **out, **g}

        with ThreadPoolExecutor(max_workers=int(mc.get("workers", workers))) as ex, open(path, "a", encoding="utf-8") as fh:
            futs = [ex.submit(work, j) for j in jobs]
            for i, f in enumerate(as_completed(futs), 1):
                rec = f.result()
                with lock:
                    fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
                    fh.flush()
                n_err += bool(rec["error"])
                n_ok += not rec["error"]
                if i % 25 == 0 or i == len(futs):
                    print(f"   {mc['id']}: {i}/{len(futs)} done, errors={n_err}, {time.time() - t0:.0f}s")
