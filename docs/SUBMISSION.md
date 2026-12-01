# Hack2skill submission fields (paste-ready; fill the [brackets] after evaluation)

## Prototype Brief (≤ 1024 chars)
MISREAD is a reusable Visual Task Factory that generates real-world decision charts (clinical vitals, finance, operations) with exact, data-first ground truth and tests frontier multimodal models on them. Every task is a minimal pair: the same data drawn as a clean chart and with ONE common design trap (truncated axis, dual axis, log scale, look-alike colours, sparse grid, reversed time). Same question, same answer. If a model is right on clean but wrong on trap, the trap caused it. Eight automated gates (two independent solvers, pixel+OCR render check, a ±5px perceptual-robustness certificate that also derives tolerances, grounding, byte-identical determinism, grader self-test) certify every task. [192] tasks span 3 domains × 4 chart types × 6 traps × 8 reasoning types. Result: [headline finding]. A web console lets anyone generate, validate, explore and "Beat the AI" live. One command reproduces it all.

## Technology Stack (≤ 1024 chars)
Python 3.12, uv; matplotlib + numpy (deterministic data-first rendering); RapidOCR/ONNX (render verification gate); FastAPI + vanilla JS/SVG console (no build step); pytest (44 tests); Docker. Evaluation: official Anthropic Python SDK (Claude Opus/Sonnet/Haiku 5.5), Google Gemini API, OpenAI-compatible endpoints (OpenRouter), open-weights VLMs (Qwen2.5-VL-7B, LLaVA-OneVision-7B) run on Kaggle T4 GPUs via Hugging Face transformers. Statistics: paired minimal-pair deltas with task-level bootstrap 95% CIs, flip rates, repeat stability, cost per correct answer. Development assisted by Claude Code (declared).

## GitHub
https://github.com/<you>/misread  (must be PUBLIC)

## Demo video
YouTube unlisted link (3–4 min), script in PLAN.md §7
