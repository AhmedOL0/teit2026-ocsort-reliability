# Results

Combined metrics on the MOT20 half split (4,463 frames):

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| OC-SORT baseline | 53.01 | 53.12 | 64.07 | 69.58 | 1159 | 7821 |
| + fixed-rate appearance | 53.52 | 54.05 | 64.11 | 70.28 | 1086 | 7782 |
| + score-only update | 53.57 | 54.15 | 64.11 | 70.22 | 1074 | 7764 |
| + score + per-frame occlusion | 53.44 | 53.86 | 64.11 | 70.10 | 1089 | 7772 |

All three appearance variants improve over the baseline. Fixed-rate appearance
has the best IDF1 (+0.70 over the baseline). Score-only has the best HOTA and
AssA and the fewest identity switches. The score-plus-occlusion update sits below
the fixed-rate control on HOTA, AssA and IDF1, and does not dominate either
simpler appearance strategy.

## Activation audit

| Variant | Detections | Adaptive | Rate | Mean alpha | Std alpha |
|---|---:|---:|---:|---:|---:|
| Fixed-rate | 501,808 | 0 | 0.0000 | 0.95000 | 0.00000 |
| Score-only | 501,808 | 501,808 | 1.0000 | 0.97219 | 0.00842 |
| Score+occlusion | 501,808 | 500,895 | 0.9982 | 0.93632 | 0.03323 |

The fixed control never changes from 0.95. The score-plus-occlusion rule changes
the gain on 99.82% of detections. This proves the condition was exercised; it
does not separate the contribution of score and occlusion. Temporal smoothing
and staleness were not active in the executed code.

## Timing sample

| Measurement | FPS | Scope |
|---|---:|---|
| OC-SORT end-to-end | 5.48 | detector + tracker |
| OC-SORT tracker-only | 8.77 | detector cache warm |
| Fixed appearance | 3.79 | MOT20-01 sample, cold OSNet cache |
| Score appearance | 3.84 | MOT20-01 sample, cold OSNet cache |
| Score+occlusion appearance | 3.89 | MOT20-01 sample, cold OSNet cache |

These are partial timing measurements, not full end-to-end runs. The OSNet
forward pass dominates; the update rule adds no measurable cost.

## Per-sequence variation

The full per-sequence table is in the paper and in
`scripts/per_sequence_metrics.csv`. Fixed-rate appearance helps most on
MOT20-01 and MOT20-05. Score+occlusion is slightly better than fixed on MOT20-02
and MOT20-03 HOTA, but lower on MOT20-01 and MOT20-05. We do not attach
significance to that ordering with only four sequences.

## Files

- `evidence/activation_summary.csv`: activation table.
- `evidence/timing_summary.csv`: timing table.
- `evidence/baseline_replay_hashes.csv`: replay check.
- `results/logs/`: run logs and activation logs.
- `results/figures/results_activation.pdf`: figure used in the paper.
