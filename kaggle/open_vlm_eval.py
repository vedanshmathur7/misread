"""Runs open-weights vision-language models on the MISREAD task bundle using a Kaggle GPU (T4 x2).

Self-contained on purpose: it only needs the exported bundle (prompts.jsonl + images/) attached as a
Kaggle dataset. Writes /kaggle/working/<model_id>.jsonl with one raw response per (task, variant, repeat).
Grading happens locally (`misread kaggle-import`) with the same checker used for API models.
"""
import glob
import json
import os
import subprocess
import sys
import time

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers>=4.57", "accelerate",
                "qwen-vl-utils", "num2words"], check=False)

import torch  # noqa: E402
from PIL import Image  # noqa: E402
from transformers import AutoModelForImageTextToText, AutoProcessor  # noqa: E402

# Set MISREAD_MODELS to run a subset; weights are kept mostly on GPU 1 so GPU 0 has room for
# activations (LLaVA-OneVision's multi-tile image encoding OOM'd with the default placement).
ALL_MODELS = {
    "qwen2.5-vl-7b": "Qwen/Qwen2.5-VL-7B-Instruct",
    "qwen2.5-vl-3b": "Qwen/Qwen2.5-VL-3B-Instruct",
    "llava-ov-7b": "llava-hf/llava-onevision-qwen2-7b-ov-hf",
    "qwen3-vl-8b": "Qwen/Qwen3-VL-8B-Instruct",
    "internvl3-8b": "OpenGVLab/InternVL3-8B-hf",
    "smolvlm2-2b": "HuggingFaceTB/SmolVLM2-2.2B-Instruct",
}
DEFAULT_RUN = "qwen2.5-vl-3b,llava-ov-7b"  # overwritten per kernel by `misread kaggle-export --models`
RUN = os.environ.get("MISREAD_MODELS", DEFAULT_RUN).split(",")
MODELS = [(m, ALL_MODELS[m]) for m in RUN]
SYSTEM = (
    "You are answering a question about a chart image. Read the chart carefully. "
    "Write brief reasoning (at most 6 short lines), then finish with a final line exactly of the form\n"
    "ANSWER: <answer>"
)
REPEATS = 1  # greedy decoding is deterministic, so one pass is enough

root = None
for cand in glob.glob("/kaggle/input/*"):
    if os.path.exists(os.path.join(cand, "prompts.jsonl")):
        root = cand
if root is None:
    root = os.path.dirname(glob.glob("/kaggle/input/**/prompts.jsonl", recursive=True)[0])
items = [json.loads(line) for line in open(os.path.join(root, "prompts.jsonl"), encoding="utf-8")]
# Kaggle may extract images.zip into a nested folder, so index every png by file name
IMG = {os.path.basename(p): p for p in glob.glob("/kaggle/input/**/*.png", recursive=True)}
print(f"indexed {len(IMG)} images", flush=True)
print(f"{len(items)} prompts from {root}; GPUs: {torch.cuda.device_count()}", flush=True)

def generate(model, processor, img, prompt):
    """Universal chat-template path (works for Qwen2.5/3-VL, InternVL-hf, SmolVLM, LLaVA-OV, Gemma 3);
    falls back to a user-only message for templates without a system role."""
    def run(msgs):
        inputs = processor.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True,
                                               return_dict=True, return_tensors="pt")
        inputs = inputs.to(model.device, dtype=torch.float16)
        with torch.no_grad():
            gen = model.generate(**inputs, max_new_tokens=400, do_sample=False)
        return processor.batch_decode(gen[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
    try:
        return run([{"role": "system", "content": [{"type": "text", "text": SYSTEM}]},
                    {"role": "user", "content": [{"type": "image", "image": img}, {"type": "text", "text": prompt}]}])
    except Exception:
        return run([{"role": "user", "content": [{"type": "image", "image": img},
                                                 {"type": "text", "text": SYSTEM + "\n\n" + prompt}]}])


for model_id, hf_name in MODELS:
    out_path = f"/kaggle/working/{model_id}.jsonl"
    done = set()
    if os.path.exists(out_path):
        done = {(r["task_id"], r["variant"], r["repeat"]) for r in map(json.loads, open(out_path))}
    t0 = time.time()
    try:
        processor = AutoProcessor.from_pretrained(hf_name)
        n_gpu = torch.cuda.device_count()
        max_mem = {0: "5GiB", 1: "13GiB"} if n_gpu > 1 else None
        model = AutoModelForImageTextToText.from_pretrained(hf_name, torch_dtype=torch.float16, device_map="auto",
                                                            max_memory=max_mem)
        model.eval()
    except Exception as e:  # keep going with the next model
        print(f"!! could not load {hf_name}: {e}", flush=True)
        continue
    n_calls = n_err = 0
    with open(out_path, "a", encoding="utf-8") as fh:
        for i, it in enumerate(items):
            if n_calls >= 6 and n_err == n_calls:  # model is broken here; don't burn GPU hours on it
                print(f"!! {model_id}: first {n_calls} calls all failed, skipping model", flush=True)
                break
            for variant in ("clean", "trap"):
                for r in range(REPEATS):
                    if (it["task_id"], variant, r) in done:
                        continue
                    img = Image.open(IMG[f"{it['task_id']}__{variant}.png"]).convert("RGB")
                    msgs = [
                        {"role": "system", "content": [{"type": "text", "text": SYSTEM}]},
                        {"role": "user", "content": [{"type": "image"}, {"type": "text", "text": it["prompt"]}]},
                    ]
                    st = time.time()
                    try:
                        text = generate(model, processor, img, it["prompt"])
                        err = None
                    except Exception as e:  # log and continue
                        text, err = "", f"{type(e).__name__}: {str(e)[:300]}"
                    n_calls += 1
                    n_err += err is not None
                    fh.write(json.dumps({"model": model_id, "task_id": it["task_id"], "variant": variant,
                                         "repeat": r, "text": text, "error": err,
                                         "latency_s": round(time.time() - st, 2)}) + "\n")
                    fh.flush()
            if i % 20 == 0:
                print(f"{model_id}: {i + 1}/{len(items)} tasks, {time.time() - t0:.0f}s", flush=True)
    del model
    import gc
    gc.collect()
    torch.cuda.empty_cache()
print("done", flush=True)
