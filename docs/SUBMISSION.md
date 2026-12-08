# Hack2skill submission fields (paste-ready; fill the [brackets] after evaluation)

## Prototype Brief (≤ 1024 chars)
MISREAD is a reusable Visual Task Factory that generates real-world decision charts (clinical vitals, finance, operations) with exact, data-first ground truth and tests multimodal models on them. Every task is a minimal pair: the same data drawn as a clean chart and with ONE common design trap (truncated axis, dual axis, log scale, look-alike colours, sparse grid, reversed time). Same question, same answer, so if a model is right on clean but wrong on trap, the trap caused it. Eight automated gates (two independent solvers, pixel+OCR render check, a ±5px perceptual-robustness certificate that also derives tolerances, grounding, byte-identical determinism, grader self-test) certify all 192 tasks. Result over 1,920 answers from 5 open VLMs: every model loses accuracy on traps (5–21 points, all 95% CIs above zero); a log scale costs top models 33–40 points and a reversed time axis flips spikes into drops. A web console lets anyone generate, validate, explore and Beat the AI.

## Technology Stack (≤ 1024 chars)
Python 3.12, uv; matplotlib + numpy (deterministic data-first rendering); RapidOCR/ONNX (render verification gate); FastAPI + vanilla JS/SVG console (no build step); pytest (45 tests); Docker. Evaluation: open-weights VLMs (Qwen3-VL-8B, Qwen2.5-VL-7B/3B, InternVL3-8B, SmolVLM2-2.2B) on free Kaggle T4 GPUs via Hugging Face transformers; adapters for the official Anthropic Python SDK (Claude), Google Gemini API and OpenAI-compatible endpoints (OpenRouter). Statistics: paired minimal-pair deltas with task-level bootstrap 95% CIs, flip counts, numeric bias, repeat stability, cost per correct answer. Development assisted by Claude Code (declared).

## GitHub
https://github.com/vedanshmathur7/misread  (public)

## Demo video
https://youtu.be/Mtcee8EU05o (unlisted, 3:25). Same video in the repo: docs/misread-demo.mp4.

## Deploy link
https://vedanshmathur7.github.io/misread/ (static read-only console on GitHub Pages; built by scripts/build_static.py)

## Solution deck (PDF ≤ 5 MB)
docs/MISREAD_solution_deck.pdf (1.3 MB, official template, 12 slides). Upload this file in the form.
