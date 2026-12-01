# MISREAD — evaluation report

Tasks: 192 minimal pairs (384 images).

## Headline findings

- qwen2.5-vl-7b: a log scale drops accuracy by 37 points (77% -> 40%, 95% CI 17–53, n=30 pairs).
- qwen2.5-vl-7b: a lookalike colors drops accuracy by 31 points (56% -> 25%, 95% CI 19–46, n=48 pairs).
- qwen2.5-vl-3b: a sparse grid drops accuracy by 26 points (60% -> 33%, 95% CI 10–43, n=42 pairs).
- qwen2.5-vl-3b on truncated axis / delta: median error +14% on the clean chart vs +71% with the trap.
- qwen2.5-vl-7b on reversed time / delta: median error -6% on the clean chart vs -21% with the trap.
- Most trap-robust model: qwen2.5-vl-7b (46% on trap charts vs 68% on clean).

## Models

| model | clean acc | trap acc | Δ (95% CI) | flips | stability | cost $ | $/correct |
|---|---|---|---|---|---|---|---|
| qwen2.5-vl-7b | 67.7% | 46.4% | +21.4 (+14, +29) | 50/9 | – | – | – |
| qwen2.5-vl-3b | 60.4% | 43.8% | +16.7 (+10, +24) | 44/12 | – | – | – |

flips = clean correct & trap wrong / clean wrong & trap correct. Stability = share of cells whose repeated runs agree.

## By trap

| model | trap | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| qwen2.5-vl-3b | dual_axis | 12 | 42% | 33% | +8 (-17, +33) |
| qwen2.5-vl-7b | dual_axis | 12 | 58% | 25% | +33 (+0, +67) |
| qwen2.5-vl-3b | log_scale | 30 | 80% | 60% | +20 (-3, +40) |
| qwen2.5-vl-7b | log_scale | 30 | 77% | 40% | +37 (+17, +53) |
| qwen2.5-vl-3b | lookalike_colors | 48 | 46% | 31% | +15 (+4, +25) |
| qwen2.5-vl-7b | lookalike_colors | 48 | 56% | 25% | +31 (+19, +46) |
| qwen2.5-vl-3b | reversed_time | 24 | 46% | 38% | +8 (-8, +25) |
| qwen2.5-vl-7b | reversed_time | 24 | 54% | 38% | +17 (+0, +38) |
| qwen2.5-vl-3b | sparse_grid | 42 | 60% | 33% | +26 (+10, +43) |
| qwen2.5-vl-7b | sparse_grid | 42 | 71% | 45% | +26 (+12, +40) |
| qwen2.5-vl-3b | truncated_axis | 36 | 81% | 67% | +14 (-3, +31) |
| qwen2.5-vl-7b | truncated_axis | 36 | 83% | 94% | -11 (-25, +0) |

## By reasoning

| model | reasoning | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| qwen2.5-vl-3b | compare_pair | 12 | 100% | 92% | +8 (+0, +25) |
| qwen2.5-vl-7b | compare_pair | 12 | 100% | 100% | +0 (+0, +0) |
| qwen2.5-vl-3b | cross_count | 12 | 25% | 8% | +17 (+0, +42) |
| qwen2.5-vl-7b | cross_count | 12 | 33% | 17% | +17 (-17, +50) |
| qwen2.5-vl-3b | delta | 30 | 53% | 33% | +20 (+0, +40) |
| qwen2.5-vl-7b | delta | 30 | 83% | 53% | +30 (+10, +50) |
| qwen2.5-vl-3b | extremum | 18 | 56% | 39% | +17 (-6, +39) |
| qwen2.5-vl-7b | extremum | 18 | 67% | 33% | +33 (+11, +56) |
| qwen2.5-vl-3b | largest_jump | 18 | 39% | 33% | +6 (-11, +22) |
| qwen2.5-vl-7b | largest_jump | 18 | 33% | 28% | +6 (-17, +33) |
| qwen2.5-vl-3b | ratio | 24 | 83% | 58% | +25 (+0, +46) |
| qwen2.5-vl-7b | ratio | 24 | 83% | 67% | +17 (-4, +38) |
| qwen2.5-vl-3b | threshold_count | 12 | 25% | 17% | +8 (+0, +25) |
| qwen2.5-vl-7b | threshold_count | 12 | 17% | 17% | +0 (+0, +0) |
| qwen2.5-vl-3b | value_read | 66 | 68% | 50% | +18 (+5, +32) |
| qwen2.5-vl-7b | value_read | 66 | 74% | 45% | +29 (+15, +42) |

## By skin

| model | skin | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| qwen2.5-vl-3b | clinical | 64 | 67% | 45% | +22 (+9, +34) |
| qwen2.5-vl-7b | clinical | 64 | 75% | 48% | +27 (+14, +39) |
| qwen2.5-vl-3b | finance | 64 | 61% | 53% | +8 (-3, +19) |
| qwen2.5-vl-7b | finance | 64 | 61% | 41% | +20 (+8, +33) |
| qwen2.5-vl-3b | operations | 64 | 53% | 33% | +20 (+8, +33) |
| qwen2.5-vl-7b | operations | 64 | 67% | 50% | +17 (+5, +30) |

## By difficulty

| model | difficulty | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| qwen2.5-vl-3b | easy | 64 | 62% | 38% | +25 (+11, +38) |
| qwen2.5-vl-7b | easy | 64 | 69% | 58% | +11 (-2, +23) |
| qwen2.5-vl-3b | hard | 64 | 52% | 45% | +6 (-6, +19) |
| qwen2.5-vl-7b | hard | 64 | 62% | 39% | +23 (+11, +36) |
| qwen2.5-vl-3b | medium | 64 | 67% | 48% | +19 (+8, +31) |
| qwen2.5-vl-7b | medium | 64 | 72% | 42% | +30 (+19, +42) |

## Numeric bias (median signed relative error)

| model | trap | reasoning | clean | trap |
|---|---|---|---|---|
| qwen2.5-vl-3b | log_scale | ratio | +1.8% | -2.6% |
| qwen2.5-vl-3b | log_scale | value_read | -0.4% | -3.2% |
| qwen2.5-vl-3b | reversed_time | delta | -3.5% | -1.0% |
| qwen2.5-vl-3b | sparse_grid | delta | +0.0% | -2.8% |
| qwen2.5-vl-3b | sparse_grid | value_read | -0.9% | -0.3% |
| qwen2.5-vl-3b | truncated_axis | delta | +14.0% | +70.5% |
| qwen2.5-vl-3b | truncated_axis | ratio | +1.7% | +2.6% |
| qwen2.5-vl-3b | truncated_axis | value_read | -0.7% | +0.0% |
| qwen2.5-vl-3b | lookalike_colors | value_read | -1.6% | +0.0% |
| qwen2.5-vl-3b | dual_axis | value_read | -0.3% | -0.3% |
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
