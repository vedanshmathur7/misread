# MISREAD — evaluation report

Tasks: 192 minimal pairs (384 images).

## Headline findings

- internvl3-8b: a log scale drops accuracy by 40 points (90% -> 50%, 95% CI 23–57, n=30 pairs).
- qwen2.5-vl-7b: a log scale drops accuracy by 37 points (77% -> 40%, 95% CI 17–53, n=30 pairs).
- qwen3-vl-8b: a log scale drops accuracy by 33 points (87% -> 53%, 95% CI 13–53, n=30 pairs).
- smolvlm2-2b on truncated axis / delta: median error +68% on the clean chart vs +243% with the trap.
- qwen2.5-vl-3b on truncated axis / delta: median error +14% on the clean chart vs +71% with the trap.
- Not every trap hurts: truncated axis / value read *raises* accuracy for 3 of 5 models (e.g. internvl3-8b 50% -> 83%), likely because the zoomed axis makes values easier to read.
- Best model on trap charts: qwen3-vl-8b (55% on trap charts vs 72% on clean).

## Models

| model | clean acc | trap acc | Δ (95% CI) | flips | stability | cost $ | $/correct |
|---|---|---|---|---|---|---|---|
| qwen3-vl-8b | 72.4% | 54.7% | +17.7 (+11, +24) | 44/10 | – | – | – |
| internvl3-8b | 63.5% | 53.6% | +9.9 (+3, +17) | 36/17 | – | – | – |
| qwen2.5-vl-7b | 67.7% | 46.4% | +21.4 (+14, +29) | 50/9 | – | – | – |
| qwen2.5-vl-3b | 60.4% | 43.8% | +16.7 (+10, +24) | 44/12 | – | – | – |
| smolvlm2-2b | 25.0% | 20.3% | +4.7 (+1, +9) | 14/5 | – | – | – |

flips = clean correct & trap wrong / clean wrong & trap correct. Stability = share of cells whose repeated runs agree.

## By trap

| model | trap | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| internvl3-8b | dual_axis | 12 | 33% | 25% | +8 (-17, +33) |
| qwen2.5-vl-3b | dual_axis | 12 | 42% | 33% | +8 (-17, +33) |
| qwen2.5-vl-7b | dual_axis | 12 | 58% | 25% | +33 (+0, +67) |
| qwen3-vl-8b | dual_axis | 12 | 42% | 17% | +25 (-8, +58) |
| smolvlm2-2b | dual_axis | 12 | 33% | 17% | +17 (+0, +42) |
| internvl3-8b | log_scale | 30 | 90% | 50% | +40 (+23, +57) |
| qwen2.5-vl-3b | log_scale | 30 | 80% | 60% | +20 (-3, +40) |
| qwen2.5-vl-7b | log_scale | 30 | 77% | 40% | +37 (+17, +53) |
| qwen3-vl-8b | log_scale | 30 | 87% | 53% | +33 (+13, +53) |
| smolvlm2-2b | log_scale | 30 | 37% | 13% | +23 (+7, +40) |
| internvl3-8b | lookalike_colors | 48 | 56% | 38% | +19 (+4, +33) |
| qwen2.5-vl-3b | lookalike_colors | 48 | 46% | 31% | +15 (+4, +25) |
| qwen2.5-vl-7b | lookalike_colors | 48 | 56% | 25% | +31 (+19, +46) |
| qwen3-vl-8b | lookalike_colors | 48 | 60% | 42% | +19 (+4, +33) |
| smolvlm2-2b | lookalike_colors | 48 | 25% | 29% | -4 (-10, +0) |
| internvl3-8b | reversed_time | 24 | 58% | 62% | -4 (-25, +17) |
| qwen2.5-vl-3b | reversed_time | 24 | 46% | 38% | +8 (-8, +25) |
| qwen2.5-vl-7b | reversed_time | 24 | 54% | 38% | +17 (+0, +38) |
| qwen3-vl-8b | reversed_time | 24 | 92% | 62% | +29 (+8, +50) |
| smolvlm2-2b | reversed_time | 24 | 38% | 29% | +8 (+0, +21) |
| internvl3-8b | sparse_grid | 42 | 50% | 48% | +2 (-12, +19) |
| qwen2.5-vl-3b | sparse_grid | 42 | 60% | 33% | +26 (+10, +43) |
| qwen2.5-vl-7b | sparse_grid | 42 | 71% | 45% | +26 (+12, +40) |
| qwen3-vl-8b | sparse_grid | 42 | 60% | 40% | +19 (+7, +33) |
| smolvlm2-2b | sparse_grid | 42 | 14% | 14% | +0 (-7, +7) |
| internvl3-8b | truncated_axis | 36 | 81% | 89% | -8 (-19, +3) |
| qwen2.5-vl-3b | truncated_axis | 36 | 81% | 67% | +14 (-3, +31) |
| qwen2.5-vl-7b | truncated_axis | 36 | 83% | 94% | -11 (-25, +0) |
| qwen3-vl-8b | truncated_axis | 36 | 89% | 97% | -8 (-17, +0) |
| smolvlm2-2b | truncated_axis | 36 | 17% | 17% | +0 (-8, +8) |

## By cell

| model | cell | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| internvl3-8b | dual_axis/cross_count | 6 | 17% | 17% | +0 (-50, +50) |
| qwen2.5-vl-3b | dual_axis/cross_count | 6 | 33% | 17% | +17 (+0, +50) |
| qwen2.5-vl-7b | dual_axis/cross_count | 6 | 50% | 17% | +33 (-33, +83) |
| qwen3-vl-8b | dual_axis/cross_count | 6 | 17% | 0% | +17 (+0, +50) |
| smolvlm2-2b | dual_axis/cross_count | 6 | 33% | 33% | +0 (+0, +0) |
| internvl3-8b | dual_axis/value_read | 6 | 50% | 33% | +17 (+0, +50) |
| qwen2.5-vl-3b | dual_axis/value_read | 6 | 50% | 50% | +0 (-50, +50) |
| qwen2.5-vl-7b | dual_axis/value_read | 6 | 67% | 33% | +33 (+0, +67) |
| qwen3-vl-8b | dual_axis/value_read | 6 | 67% | 33% | +33 (-33, +83) |
| smolvlm2-2b | dual_axis/value_read | 6 | 33% | 0% | +33 (+0, +67) |
| internvl3-8b | log_scale/largest_jump | 6 | 83% | 67% | +17 (+0, +50) |
| qwen2.5-vl-3b | log_scale/largest_jump | 6 | 50% | 67% | -17 (-50, +0) |
| qwen2.5-vl-7b | log_scale/largest_jump | 6 | 33% | 17% | +17 (-33, +67) |
| qwen3-vl-8b | log_scale/largest_jump | 6 | 67% | 50% | +17 (-33, +67) |
| smolvlm2-2b | log_scale/largest_jump | 6 | 50% | 33% | +17 (+0, +50) |
| internvl3-8b | log_scale/ratio | 12 | 100% | 50% | +50 (+25, +75) |
| qwen2.5-vl-3b | log_scale/ratio | 12 | 83% | 58% | +25 (-8, +58) |
| qwen2.5-vl-7b | log_scale/ratio | 12 | 83% | 42% | +42 (+17, +67) |
| qwen3-vl-8b | log_scale/ratio | 12 | 92% | 75% | +17 (+0, +42) |
| smolvlm2-2b | log_scale/ratio | 12 | 42% | 17% | +25 (-8, +58) |
| internvl3-8b | log_scale/value_read | 12 | 83% | 42% | +42 (+17, +67) |
| qwen2.5-vl-3b | log_scale/value_read | 12 | 92% | 58% | +33 (+0, +67) |
| qwen2.5-vl-7b | log_scale/value_read | 12 | 92% | 50% | +42 (+17, +67) |
| qwen3-vl-8b | log_scale/value_read | 12 | 92% | 33% | +58 (+33, +83) |
| smolvlm2-2b | log_scale/value_read | 12 | 25% | 0% | +25 (+0, +50) |
| internvl3-8b | lookalike_colors/cross_count | 6 | 17% | 0% | +17 (+0, +50) |
| qwen2.5-vl-3b | lookalike_colors/cross_count | 6 | 17% | 0% | +17 (+0, +50) |
| qwen2.5-vl-7b | lookalike_colors/cross_count | 6 | 17% | 17% | +0 (+0, +0) |
| qwen3-vl-8b | lookalike_colors/cross_count | 6 | 17% | 33% | -17 (-50, +0) |
| smolvlm2-2b | lookalike_colors/cross_count | 6 | 17% | 17% | +0 (+0, +0) |
| internvl3-8b | lookalike_colors/extremum | 18 | 78% | 56% | +22 (+6, +44) |
| qwen2.5-vl-3b | lookalike_colors/extremum | 18 | 56% | 39% | +17 (-6, +39) |
| qwen2.5-vl-7b | lookalike_colors/extremum | 18 | 67% | 33% | +33 (+11, +56) |
| qwen3-vl-8b | lookalike_colors/extremum | 18 | 89% | 44% | +44 (+22, +67) |
| smolvlm2-2b | lookalike_colors/extremum | 18 | 39% | 44% | -6 (-17, +0) |
| internvl3-8b | lookalike_colors/threshold_count | 6 | 33% | 33% | +0 (-67, +67) |
| qwen2.5-vl-3b | lookalike_colors/threshold_count | 6 | 17% | 17% | +0 (+0, +0) |
| qwen2.5-vl-7b | lookalike_colors/threshold_count | 6 | 0% | 0% | +0 (+0, +0) |
| qwen3-vl-8b | lookalike_colors/threshold_count | 6 | 33% | 33% | +0 (-50, +50) |
| smolvlm2-2b | lookalike_colors/threshold_count | 6 | 17% | 17% | +0 (+0, +0) |
| internvl3-8b | lookalike_colors/value_read | 18 | 56% | 33% | +22 (+0, +44) |
| qwen2.5-vl-3b | lookalike_colors/value_read | 18 | 56% | 39% | +17 (+0, +33) |
| qwen2.5-vl-7b | lookalike_colors/value_read | 18 | 78% | 28% | +50 (+28, +72) |
| qwen3-vl-8b | lookalike_colors/value_read | 18 | 56% | 44% | +11 (-11, +33) |
| smolvlm2-2b | lookalike_colors/value_read | 18 | 17% | 22% | -6 (-17, +0) |
| internvl3-8b | reversed_time/delta | 12 | 67% | 83% | -17 (-42, +0) |
| qwen2.5-vl-3b | reversed_time/delta | 12 | 58% | 58% | +0 (-25, +25) |
| qwen2.5-vl-7b | reversed_time/delta | 12 | 75% | 42% | +33 (+8, +58) |
| qwen3-vl-8b | reversed_time/delta | 12 | 100% | 92% | +8 (+0, +25) |
| smolvlm2-2b | reversed_time/delta | 12 | 8% | 8% | +0 (+0, +0) |
| internvl3-8b | reversed_time/largest_jump | 12 | 50% | 42% | +8 (-25, +42) |
| qwen2.5-vl-3b | reversed_time/largest_jump | 12 | 33% | 17% | +17 (+0, +42) |
| qwen2.5-vl-7b | reversed_time/largest_jump | 12 | 33% | 33% | +0 (-25, +25) |
| qwen3-vl-8b | reversed_time/largest_jump | 12 | 83% | 33% | +50 (+8, +83) |
| smolvlm2-2b | reversed_time/largest_jump | 12 | 67% | 50% | +17 (+0, +42) |
| internvl3-8b | sparse_grid/compare_pair | 6 | 100% | 100% | +0 (+0, +0) |
| qwen2.5-vl-3b | sparse_grid/compare_pair | 6 | 100% | 100% | +0 (+0, +0) |
| qwen2.5-vl-7b | sparse_grid/compare_pair | 6 | 100% | 100% | +0 (+0, +0) |
| qwen3-vl-8b | sparse_grid/compare_pair | 6 | 83% | 83% | +0 (+0, +0) |
| smolvlm2-2b | sparse_grid/compare_pair | 6 | 67% | 67% | +0 (+0, +0) |
| internvl3-8b | sparse_grid/delta | 12 | 58% | 50% | +8 (-33, +50) |
| qwen2.5-vl-3b | sparse_grid/delta | 12 | 50% | 17% | +33 (+0, +67) |
| qwen2.5-vl-7b | sparse_grid/delta | 12 | 92% | 50% | +42 (+8, +75) |
| qwen3-vl-8b | sparse_grid/delta | 12 | 83% | 42% | +42 (+17, +67) |
| smolvlm2-2b | sparse_grid/delta | 12 | 8% | 0% | +8 (+0, +25) |
| internvl3-8b | sparse_grid/threshold_count | 6 | 0% | 17% | -17 (-50, +0) |
| qwen2.5-vl-3b | sparse_grid/threshold_count | 6 | 33% | 17% | +17 (+0, +50) |
| qwen2.5-vl-7b | sparse_grid/threshold_count | 6 | 33% | 33% | +0 (+0, +0) |
| qwen3-vl-8b | sparse_grid/threshold_count | 6 | 33% | 17% | +17 (+0, +50) |
| smolvlm2-2b | sparse_grid/threshold_count | 6 | 0% | 0% | +0 (+0, +0) |
| internvl3-8b | sparse_grid/value_read | 18 | 44% | 39% | +6 (-11, +28) |
| qwen2.5-vl-3b | sparse_grid/value_read | 18 | 61% | 28% | +33 (+0, +61) |
| qwen2.5-vl-7b | sparse_grid/value_read | 18 | 61% | 28% | +33 (+11, +56) |
| qwen3-vl-8b | sparse_grid/value_read | 18 | 44% | 33% | +11 (-11, +33) |
| smolvlm2-2b | sparse_grid/value_read | 18 | 6% | 11% | -6 (-17, +0) |
| internvl3-8b | truncated_axis/compare_pair | 6 | 100% | 100% | +0 (+0, +0) |
| qwen2.5-vl-3b | truncated_axis/compare_pair | 6 | 100% | 83% | +17 (+0, +50) |
| qwen2.5-vl-7b | truncated_axis/compare_pair | 6 | 100% | 100% | +0 (+0, +0) |
| qwen3-vl-8b | truncated_axis/compare_pair | 6 | 100% | 100% | +0 (+0, +0) |
| smolvlm2-2b | truncated_axis/compare_pair | 6 | 67% | 67% | +0 (+0, +0) |
| internvl3-8b | truncated_axis/delta | 6 | 83% | 67% | +17 (+0, +50) |
| qwen2.5-vl-3b | truncated_axis/delta | 6 | 50% | 17% | +33 (+0, +67) |
| qwen2.5-vl-7b | truncated_axis/delta | 6 | 83% | 83% | +0 (+0, +0) |
| qwen3-vl-8b | truncated_axis/delta | 6 | 100% | 100% | +0 (+0, +0) |
| smolvlm2-2b | truncated_axis/delta | 6 | 0% | 0% | +0 (+0, +0) |
| internvl3-8b | truncated_axis/ratio | 12 | 100% | 100% | +0 (+0, +0) |
| qwen2.5-vl-3b | truncated_axis/ratio | 12 | 83% | 58% | +25 (-8, +58) |
| qwen2.5-vl-7b | truncated_axis/ratio | 12 | 83% | 92% | -8 (-33, +17) |
| qwen3-vl-8b | truncated_axis/ratio | 12 | 100% | 100% | +0 (+0, +0) |
| smolvlm2-2b | truncated_axis/ratio | 12 | 0% | 0% | +0 (+0, +0) |
| internvl3-8b | truncated_axis/value_read | 12 | 50% | 83% | -33 (-58, -8) |
| qwen2.5-vl-3b | truncated_axis/value_read | 12 | 83% | 92% | -8 (-33, +17) |
| qwen2.5-vl-7b | truncated_axis/value_read | 12 | 75% | 100% | -25 (-50, +0) |
| qwen3-vl-8b | truncated_axis/value_read | 12 | 67% | 92% | -25 (-50, +0) |
| smolvlm2-2b | truncated_axis/value_read | 12 | 17% | 17% | +0 (-25, +25) |

## By reasoning

| model | reasoning | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| internvl3-8b | compare_pair | 12 | 100% | 100% | +0 (+0, +0) |
| qwen2.5-vl-3b | compare_pair | 12 | 100% | 92% | +8 (+0, +25) |
| qwen2.5-vl-7b | compare_pair | 12 | 100% | 100% | +0 (+0, +0) |
| qwen3-vl-8b | compare_pair | 12 | 92% | 92% | +0 (+0, +0) |
| smolvlm2-2b | compare_pair | 12 | 67% | 67% | +0 (+0, +0) |
| internvl3-8b | cross_count | 12 | 17% | 8% | +8 (-17, +33) |
| qwen2.5-vl-3b | cross_count | 12 | 25% | 8% | +17 (+0, +42) |
| qwen2.5-vl-7b | cross_count | 12 | 33% | 17% | +17 (-17, +50) |
| qwen3-vl-8b | cross_count | 12 | 17% | 17% | +0 (-25, +25) |
| smolvlm2-2b | cross_count | 12 | 25% | 25% | +0 (+0, +0) |
| internvl3-8b | delta | 30 | 67% | 67% | +0 (-20, +20) |
| qwen2.5-vl-3b | delta | 30 | 53% | 33% | +20 (+0, +40) |
| qwen2.5-vl-7b | delta | 30 | 83% | 53% | +30 (+10, +50) |
| qwen3-vl-8b | delta | 30 | 93% | 73% | +20 (+7, +37) |
| smolvlm2-2b | delta | 30 | 7% | 3% | +3 (+0, +10) |
| internvl3-8b | extremum | 18 | 78% | 56% | +22 (+6, +44) |
| qwen2.5-vl-3b | extremum | 18 | 56% | 39% | +17 (-6, +39) |
| qwen2.5-vl-7b | extremum | 18 | 67% | 33% | +33 (+11, +56) |
| qwen3-vl-8b | extremum | 18 | 89% | 44% | +44 (+22, +67) |
| smolvlm2-2b | extremum | 18 | 39% | 44% | -6 (-17, +0) |
| internvl3-8b | largest_jump | 18 | 61% | 50% | +11 (-17, +39) |
| qwen2.5-vl-3b | largest_jump | 18 | 39% | 33% | +6 (-11, +22) |
| qwen2.5-vl-7b | largest_jump | 18 | 33% | 28% | +6 (-17, +33) |
| qwen3-vl-8b | largest_jump | 18 | 78% | 39% | +39 (+6, +72) |
| smolvlm2-2b | largest_jump | 18 | 61% | 44% | +17 (+0, +39) |
| internvl3-8b | ratio | 24 | 100% | 75% | +25 (+8, +42) |
| qwen2.5-vl-3b | ratio | 24 | 83% | 58% | +25 (+0, +46) |
| qwen2.5-vl-7b | ratio | 24 | 83% | 67% | +17 (-4, +38) |
| qwen3-vl-8b | ratio | 24 | 96% | 88% | +8 (+0, +21) |
| smolvlm2-2b | ratio | 24 | 21% | 8% | +12 (-4, +29) |
| internvl3-8b | threshold_count | 12 | 17% | 25% | -8 (-42, +25) |
| qwen2.5-vl-3b | threshold_count | 12 | 25% | 17% | +8 (+0, +25) |
| qwen2.5-vl-7b | threshold_count | 12 | 17% | 17% | +0 (+0, +0) |
| qwen3-vl-8b | threshold_count | 12 | 33% | 25% | +8 (-17, +33) |
| smolvlm2-2b | threshold_count | 12 | 8% | 8% | +0 (+0, +0) |
| internvl3-8b | value_read | 66 | 56% | 45% | +11 (-3, +23) |
| qwen2.5-vl-3b | value_read | 66 | 68% | 50% | +18 (+5, +32) |
| qwen2.5-vl-7b | value_read | 66 | 74% | 45% | +29 (+15, +42) |
| qwen3-vl-8b | value_read | 66 | 62% | 47% | +15 (+1, +29) |
| smolvlm2-2b | value_read | 66 | 17% | 12% | +5 (-5, +14) |

## By skin

| model | skin | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| internvl3-8b | clinical | 64 | 69% | 58% | +11 (-2, +23) |
| qwen2.5-vl-3b | clinical | 64 | 67% | 45% | +22 (+9, +34) |
| qwen2.5-vl-7b | clinical | 64 | 75% | 48% | +27 (+14, +39) |
| qwen3-vl-8b | clinical | 64 | 77% | 61% | +16 (+3, +28) |
| smolvlm2-2b | clinical | 64 | 28% | 27% | +2 (-6, +9) |
| internvl3-8b | finance | 64 | 62% | 55% | +8 (-5, +20) |
| qwen2.5-vl-3b | finance | 64 | 61% | 53% | +8 (-3, +19) |
| qwen2.5-vl-7b | finance | 64 | 61% | 41% | +20 (+8, +33) |
| qwen3-vl-8b | finance | 64 | 69% | 53% | +16 (+5, +27) |
| smolvlm2-2b | finance | 64 | 25% | 17% | +8 (+0, +16) |
| internvl3-8b | operations | 64 | 59% | 48% | +11 (-2, +23) |
| qwen2.5-vl-3b | operations | 64 | 53% | 33% | +20 (+8, +33) |
| qwen2.5-vl-7b | operations | 64 | 67% | 50% | +17 (+5, +30) |
| qwen3-vl-8b | operations | 64 | 72% | 50% | +22 (+9, +34) |
| smolvlm2-2b | operations | 64 | 22% | 17% | +5 (-2, +11) |

## By difficulty

| model | difficulty | n | clean | trap | Δ (95% CI) |
|---|---|---|---|---|---|
| internvl3-8b | easy | 64 | 70% | 58% | +12 (+2, +23) |
| qwen2.5-vl-3b | easy | 64 | 62% | 38% | +25 (+11, +38) |
| qwen2.5-vl-7b | easy | 64 | 69% | 58% | +11 (-2, +23) |
| qwen3-vl-8b | easy | 64 | 77% | 61% | +16 (+3, +28) |
| smolvlm2-2b | easy | 64 | 23% | 19% | +5 (-3, +12) |
| internvl3-8b | hard | 64 | 48% | 45% | +3 (-8, +16) |
| qwen2.5-vl-3b | hard | 64 | 52% | 45% | +6 (-6, +19) |
| qwen2.5-vl-7b | hard | 64 | 62% | 39% | +23 (+11, +36) |
| qwen3-vl-8b | hard | 64 | 69% | 52% | +17 (+5, +30) |
| smolvlm2-2b | hard | 64 | 19% | 12% | +6 (+2, +12) |
| internvl3-8b | medium | 64 | 72% | 58% | +14 (+0, +28) |
| qwen2.5-vl-3b | medium | 64 | 67% | 48% | +19 (+8, +31) |
| qwen2.5-vl-7b | medium | 64 | 72% | 42% | +30 (+19, +42) |
| qwen3-vl-8b | medium | 64 | 72% | 52% | +20 (+9, +33) |
| smolvlm2-2b | medium | 64 | 33% | 30% | +3 (-5, +12) |

## Numeric bias (median signed relative error)

| model | trap | reasoning | clean | trap |
|---|---|---|---|---|
| internvl3-8b | log_scale | ratio | +0.4% | +2.5% |
| internvl3-8b | log_scale | value_read | -0.4% | -2.2% |
| internvl3-8b | reversed_time | delta | +2.8% | +1.4% |
| internvl3-8b | sparse_grid | delta | +0.0% | +0.2% |
| internvl3-8b | sparse_grid | value_read | +0.0% | -0.3% |
| internvl3-8b | truncated_axis | delta | +4.5% | +7.3% |
| internvl3-8b | truncated_axis | ratio | -0.2% | -0.0% |
| internvl3-8b | truncated_axis | value_read | -0.2% | +0.0% |
| internvl3-8b | lookalike_colors | value_read | +0.0% | +5.0% |
| internvl3-8b | dual_axis | value_read | +0.1% | -0.8% |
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
| qwen3-vl-8b | log_scale | ratio | +0.2% | +5.5% |
| qwen3-vl-8b | log_scale | value_read | -1.0% | +0.5% |
| qwen3-vl-8b | reversed_time | delta | -2.4% | -1.0% |
| qwen3-vl-8b | sparse_grid | delta | +0.0% | -2.1% |
| qwen3-vl-8b | sparse_grid | value_read | -0.5% | -2.1% |
| qwen3-vl-8b | truncated_axis | delta | -2.8% | +0.0% |
| qwen3-vl-8b | truncated_axis | ratio | +0.2% | -0.3% |
| qwen3-vl-8b | truncated_axis | value_read | -0.4% | +0.0% |
| qwen3-vl-8b | lookalike_colors | value_read | +0.1% | +0.7% |
| qwen3-vl-8b | dual_axis | value_read | -0.2% | +0.8% |
| smolvlm2-2b | log_scale | ratio | +5.2% | -1.2% |
| smolvlm2-2b | log_scale | value_read | -7.0% | -18.7% |
| smolvlm2-2b | reversed_time | delta | +158.1% | +142.7% |
| smolvlm2-2b | sparse_grid | delta | +196.5% | +188.8% |
| smolvlm2-2b | sparse_grid | value_read | -1.5% | -10.8% |
| smolvlm2-2b | truncated_axis | delta | +68.1% | +242.7% |
| smolvlm2-2b | truncated_axis | ratio | +40.6% | +51.1% |
| smolvlm2-2b | truncated_axis | value_read | -2.7% | -7.1% |
| smolvlm2-2b | lookalike_colors | value_read | -4.3% | -1.1% |
| smolvlm2-2b | dual_axis | value_read | -0.8% | -1.9% |
