# MISREAD: technical explanation

## 1. Problem framing
**Which visual capability matters?** Reading *decision charts* correctly: the trend lines, bars and reference bands
in clinical monitoring, management reporting and operations dashboards. AI assistants increasingly summarise these
from screenshots, and the people acting on the summary never see the chart. A misread such as "readings were in
range on 2 days" when it was 5, or "revenue doubled" from a truncated axis, propagates silently.

**Why synthetic?** Real chart datasets (ChartQA, PlotQA) have no control over *design*, so they cannot explain why a
model fails, and they leak into training corpora. Generating charts lets us (a) know the answer exactly, (b) vary one
design decision at a time, and (c) make unlimited fresh, contamination-free tasks.

## 2. Pipeline (each stage is a pure function of the spec, so everything is reproducible)
```
TaskSpec(skin, chart, trap, reasoning, difficulty, seed)
  -> sampler.sample        data.json + question  (ground truth exists before any pixel)
  -> qa.solve              verified answer (solver 1, numpy)
  -> sha(data)             freeze the ground truth
  -> render(clean), render(trap)   PNG + meta (pixel position of every mark and label, ±5px reading envelope)
  -> gates G1–G8           accept / reject with reason; retry with the next seed
  -> write task folder     data/question/answer JSON first, then images, gates.json, manifest row
```
`factory.generate` plans *slots* round-robin over every (trap, chart, reasoning) cell × domain, with difficulty
rotating, so coverage is balanced by design rather than by luck. Slots run in parallel processes.

## 3. Key design decisions & why
| decision | why |
|---|---|
| **Minimal pairs** (clean vs exactly one trap) | Turns "the model failed" into "this design choice caused the failure". Analysed as a paired difference with task-level bootstrap CIs and flip counts. |
| **Trap ↔ question pairing table** (`taxonomy.CELLS`) | A trap only matters for certain operations (truncation distorts ratios, dual axes distort crossings, log scales distort absolute jumps). Random pairing would dilute the effect and waste budget. |
| **Data-first + hash** | Ground truth can never be "fixed up" to match a picture. |
| **Two independent solvers** | A bug in one answer implementation can't silently become ground truth. |
| **Perceptual robustness certificate (G5)** | The strongest validity guard. Each mark's top is perturbed within ±5 px (converted to data units via the axis transform, so it is correct for log and twin axes) with 400 random + corner samples. Label and count answers must be invariant. Numeric tolerances are *derived* from the same envelope, so a careful human can always be within tolerance, and we never mark a model wrong for honest pixel-level imprecision. |
| **Pixel + OCR verification (G4)** | Catches renderer bugs: marks off-canvas, wrong colours, mis-ordered geometry, unreadable labels. OCR runs last because it is the slowest gate. |
| **Grader self-test (G8)** | The analogue of mutation testing. Proves the checker rejects near misses (`Day 1` vs `Day 11`, +2.5× tolerance) and accepts legitimate formats (commas, units, `K`/`M`, scientific notation). It caught two real checker bugs during development. |
| **Deterministic rendering (G7)** | Fixed DPI, bundled font, stripped PNG metadata, so byte-identical output across runs. |
| **Answer format via a final `ANSWER:` line** | Lets models reason briefly while keeping grading mechanical, with no LLM judge in the loop. |
| **Effort pinned to `medium` for every Claude model** | A like-for-like comparison (defaults differ per model). |

## 4. Assumptions
* A careful human reads a mark within ±5 px on a 900×540 chart. The console's *Beat the AI* tab records people's
  answers to the same tasks (results/human.jsonl), so the assumption can be tested empirically; no human
  baseline has been collected for this submission yet.
* Reference bands and target lines are labelled with their numeric values in the legend, so they are treated as exact.
* Clinical ranges are illustrative and synthetic. **This is not medical guidance.** No real patient data is used.

## 5. Variation strategy (what makes two tasks meaningfully different)
Variation is produced on independent axes that change **behaviour**, not wording:
1. *Reasoning operation* (8 types): read, argmax/argmin, compare, difference, ratio, threshold counting, cross-series counting, largest increase.
2. *Visual encoding* (4 chart types × 6 traps): each trap has a distinct failure mechanism.
3. *Domain semantics* (3 skins): units, magnitudes, reference bands and targets, vocabulary.
4. *Difficulty*: points (6/8/11), series (1–3), volatility.
5. *Data*: seeded generators per reasoning type (e.g. crossing series for count-where-A>B, exponential growth for log scale).
The coverage matrix is reported in the console (Findings → Coverage).

## 6. Reused components
matplotlib (rendering), numpy, RapidOCR (ONNX OCR for G4), FastAPI/uvicorn (console), httpx, the official Anthropic
Python SDK, Hugging Face transformers (Kaggle notebook only). No existing benchmark data is used.

## 7. Models and tools (declared)
* **Evaluated models (in the results):** open-weights VLMs run on free Kaggle T4 GPUs (`kaggle/open_vlm_eval.py`):
  Qwen3-VL-8B, Qwen2.5-VL-7B, Qwen2.5-VL-3B, InternVL3-8B and SmolVLM2-2.2B (all 192 pairs, 1,920 graded answers,
  greedy decoding).
* **Supported but not yet in the results:** adapters for hosted frontier models in `models.yaml` / `evaluate.py`:
  Claude via the Anthropic API, Gemini via the Google API, and any OpenAI-compatible endpoint via OpenRouter. No paid
  API credits were available during the build, so no hosted frontier model has a full run yet (see §8 for the partial
  free-tier Gemini attempt). With a key set, `uv run misread eval --only <model-id>` adds one and `misread analyze`
  regenerates every table.
* **Development tools:** Claude Code was used as a coding assistant to write and review this repository.
* **No model is used to create ground truth.** Answers come only from data and solvers.

## 8. Manual interventions & failed runs
LLaVA-OneVision-7B was attempted twice on Kaggle T4s and ran out of GPU memory both times (its any-resolution image tiling of 900×540 charts exceeds a 15 GB T4 even with weights moved to the second GPU); it is excluded rather than run at a reduced resolution that would differ from the other models. A free-tier Gemini run was stopped after 9 responses (20 requests/day quota); it is kept in `results/partial/` and excluded from analysis.

None in the generated outputs. Every task is produced by `misread generate`. Any manual change would be logged here.

## 9. A trap that did not behave as expected
The truncated axis is the textbook "misleading chart". In our data it did **not** hurt strong models: on
*value read* questions it raised accuracy for 3 of 5 models (e.g. InternVL3-8B 50% → 83%), and on *ratio* questions
only Qwen2.5-VL-3B dropped (83% → 58%). The likely reason is that a zoomed axis gives finer resolution for reading a
single value, while models compute ratios from the printed tick values rather than bar heights. We report this as is,
because a factory that only confirms its hypotheses would not be a measurement tool. The per-cell table is in
`results/REPORT.md` → *By cell*.

## 10. Limitations & next steps
* Charts are matplotlib-styled; adding Plotly/Excel-like and screenshot-noise renderers would widen visual diversity.
* Six traps cover the most common chart-design pitfalls. Further candidates: 3D bars, pie charts, smoothing that hides spikes.
* The ±5 px assumption is global. Per-chart-type values could be fitted from the human baseline.
