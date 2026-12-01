# MISREAD — evaluation report

Tasks: 192 minimal pairs (384 images).

## Headline findings

- qwen2.5-vl-7b: a log scale drops accuracy by 37 points (77% -> 40%, 95% CI 17–53, n=30 pairs).
- qwen2.5-vl-7b: a lookalike colors drops accuracy by 31 points (56% -> 25%, 95% CI 19–46, n=48 pairs).
- qwen2.5-vl-7b: a sparse grid drops accuracy by 26 points (71% -> 45%, 95% CI 12–40, n=42 pairs).
- qwen2.5-vl-7b on reversed time / delta: median error -6% on the clean chart vs -21% with the trap.
- qwen2.5-vl-7b on sparse grid / delta: median error +0% on the clean chart vs -12% with the trap.
- Most trap-robust model: qwen2.5-vl-7b (46% on trap charts vs 68% on clean).

## Models

| model | clean acc | trap acc | Δ (95% CI) | flips | stability | cost $ | $/correct |
|---|---|---|---|---|---|---|---|
| qwen2.5-vl-7b | 67.7% | 46.4% | +21.4 (+14, +29) | 50/9 | – | – | – |

flips = clean correct & trap wrong / clean wrong & trap correct. Stability = share of cells whose repeated runs agree.

## By trap

| model | trap | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| qwen2.5-vl-7b | dual_axis | 12 | 58% | 25% | +33 (+0, +67) |
| qwen2.5-vl-7b | log_scale | 30 | 77% | 40% | +37 (+17, +53) |
| qwen2.5-vl-7b | lookalike_colors | 48 | 56% | 25% | +31 (+19, +46) |
| qwen2.5-vl-7b | reversed_time | 24 | 54% | 38% | +17 (+0, +38) |
| qwen2.5-vl-7b | sparse_grid | 42 | 71% | 45% | +26 (+12, +40) |
| qwen2.5-vl-7b | truncated_axis | 36 | 83% | 94% | -11 (-25, +0) |

## By reasoning

| model | reasoning | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| qwen2.5-vl-7b | compare_pair | 12 | 100% | 100% | +0 (+0, +0) |
| qwen2.5-vl-7b | cross_count | 12 | 33% | 17% | +17 (-17, +50) |
| qwen2.5-vl-7b | delta | 30 | 83% | 53% | +30 (+10, +50) |
| qwen2.5-vl-7b | extremum | 18 | 67% | 33% | +33 (+11, +56) |
| qwen2.5-vl-7b | largest_jump | 18 | 33% | 28% | +6 (-17, +33) |
| qwen2.5-vl-7b | ratio | 24 | 83% | 67% | +17 (-4, +38) |
| qwen2.5-vl-7b | threshold_count | 12 | 17% | 17% | +0 (+0, +0) |
| qwen2.5-vl-7b | value_read | 66 | 74% | 45% | +29 (+15, +42) |

## By skin

| model | skin | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| qwen2.5-vl-7b | clinical | 64 | 75% | 48% | +27 (+14, +39) |
| qwen2.5-vl-7b | finance | 64 | 61% | 41% | +20 (+8, +33) |
| qwen2.5-vl-7b | operations | 64 | 67% | 50% | +17 (+5, +30) |

## By difficulty

| model | difficulty | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| qwen2.5-vl-7b | easy | 64 | 69% | 58% | +11 (-2, +23) |
| qwen2.5-vl-7b | hard | 64 | 62% | 39% | +23 (+11, +36) |
| qwen2.5-vl-7b | medium | 64 | 72% | 42% | +30 (+19, +42) |

## Numeric bias (median signed relative error)

| model | trap | reasoning | clean | trap |
|---|---|---|---|---|
| qwen2.5-vl-7b | log_scale | ratio | +0.1% | -6.9% |
| qwen2.5-vl-7b | log_scale | value_read | -0.8% | +0.0% |
| qwen2.5-vl-7b | reversed_time | delta | -5.7% | -21.4% |
| qwen2.5-vl-7b | sparse_grid | delta | +0.0% | -11.6% |
| qwen2.5-vl-7b | sparse_grid | value_read | -0.8% | -3.1% |
| qwen2.5-vl-7b | truncated_axis | delta | +0.0% | -2.8% |
| qwen2.5-vl-7b | truncated_axis | ratio | +0.9% | +0.2% |
| qwen2.5-vl-7b | truncated_axis | value_read | +0.0% | +0.1% |
| qwen2.5-vl-7b | lookalike_colors | value_read | -0.5% | +0.5% |
| qwen2.5-vl-7b | dual_axis | value_read | +0.1% | -0.8% |
