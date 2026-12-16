# Results (matched-range experiment, tag v1.1.0)

Combined metrics on the MOT20 half split (4,463 frames). Both adaptive
variants use the matched gain range 0.85-0.99, so score-only against
score-plus-occlusion isolates the occlusion factor. The earlier
main-branch experiment (tag `v1.0.0`) is preserved unchanged with its own
results; its score-only row (53.57 HOTA, 70.22 IDF1) used the unmatched
0.95-1.00 range and must not be mixed with this table. As a sanity check,
the branch baseline, fixed-rate and summed-occlusion runs reproduce the
original metrics exactly.

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| OC-SORT baseline | 53.01 | 53.12 | 64.07 | 69.58 | 1159 | 7821 |
| + fixed-rate appearance | 53.52 | 54.05 | 64.11 | 70.28 | 1086 | 7782 |
| + matched score-only | 53.43 | 53.86 | 64.11 | 70.19 | 1084 | 7771 |
| + matched score + occlusion (union) | 53.45 | 53.89 | 64.12 | 70.11 | 1076 | 7761 |
| + full (smoothing + staleness) | 53.46 | 53.90 | 64.12 | 70.13 | 1077 | 7761 |

All appearance variants improve over the baseline. Fixed-rate has the best
IDF1 (+0.70 over baseline). Matched score-plus-occlusion is +0.02 HOTA and
-0.08 IDF1 against matched score-only, with 8 fewer identity switches. The
differences among adaptive variants are tiny and not claimed significant.

## Ablations

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| Score+occlusion, summed estimate (E5) | 53.44 | 53.86 | 64.11 | 70.10 | 1089 | 7772 |
| Staleness only (E7) | 53.45 | 53.89 | 64.12 | 70.11 | 1076 | 7760 |
| Smoothing only (E8) | 53.46 | 53.90 | 64.12 | 70.13 | 1077 | 7761 |
| Occlusion only (E9) | 53.32 | 53.64 | 64.12 | 69.99 | 1072 | 7760 |
| Fixed, adaptive weighting off (Control A) | 53.32 | 53.65 | 64.10 | 70.01 | 1098 | 7779 |

The union estimate is marginally above the summed estimate (+0.02 HOTA,
-13 switches). Staleness and smoothing alone are within 0.01 HOTA of the
union variant. Occlusion without score is the weakest appearance variant on
IDF1. Control A shows adaptive association weighting contributes roughly
+0.20 HOTA / +0.27 IDF1 to the fixed-rate row over the same template with
weighting off.

## Component audit

Per matched detection (full table in `evidence/coefficient_audit.csv`):

| Variant | Matched | Mean alpha | Mean occ (union) | Occ > 0 | Mean \|delta alpha\| |
|---|---:|---:|---:|---:|---:|
| Matched score-only | 499,557 | 0.915 | 0.283 | 77.1% | 0.019 |
| Matched score+occlusion | 499,558 | 0.934 | 0.283 | 77.1% | 0.019 |
| Full | 499,560 | 0.936 | 0.283 | 77.1% | 0.019 |

Occlusion changes the coefficient by more than 0.01 on 59.8% of matched
detections (union estimate; 60.5% and mean 0.022 for the summed ablation).
The audit therefore isolates the occlusion contribution directly.

## Overlap-event recovery (exploratory)

Custom measure defined in `scripts/recovery_metric.py` (GT overlap events,
identity before/after). Overall rates are 92.9-93.3% for all variants and
84.8-85.8% for long (30+ frame) events; adaptive variants recover 1215 of
1419 long events against 1217 for fixed-rate and 1203 for the baseline.
Full table in `evidence/recovery_metric.csv`.

## Broader evaluation

Full MOT20 sequences (8,931 frames, CMC off) and DanceTrack val
(25 sequences, 25,508 frames; dance detector/SBS embedder trained on the
train split):

| Evaluation | Variant | HOTA | AssA | IDF1 | IDSW | Frag |
|---|---|---:|---:|---:|---:|---:|
| DanceTrack | Baseline | 49.94 | 33.09 | 49.30 | 1952 | 3949 |
| DanceTrack | Fixed | 54.36 | 39.01 | 54.70 | 1650 | 3797 |
| DanceTrack | Score (matched) | 53.66 | 37.99 | 53.93 | 1600 | 3765 |
| DanceTrack | Score+occ (union) | 54.51 | 39.14 | 54.78 | 1602 | 3743 |
| DanceTrack | Full | 54.68 | 39.38 | 55.16 | 1604 | 3747 |
| Full MOT20 | Baseline | 52.31 | 51.18 | 68.10 | 2114 | 14010 |
| Full MOT20 | Fixed | 52.94 | 52.38 | 69.08 | 1932 | 13928 |
| Full MOT20 | Score (matched) | 52.90 | 52.26 | 69.02 | 1922 | 13909 |
| Full MOT20 | Score+occ (union) | 52.87 | 52.20 | 69.00 | 1944 | 13910 |
| Full MOT20 | Full | 52.87 | 52.20 | 69.00 | 1951 | 13913 |

On DanceTrack, score+occlusion beats matched score-only by +0.84 HOTA /
+0.85 IDF1 and the full variant is best. On full MOT20 sequences the
ordering mirrors the half split. Detector, embedder and scene type differ
on DanceTrack, so that contrast is descriptive, not causal. DanceTrack
overlap-event recovery (exploratory, `evidence/dance_recovery.csv`) is
87.9% overall for score+occlusion/full vs 87.7% score-only and 84.2%
baseline; long events 76.4% vs 74.3% vs 67.6%.

## Validation tuning and tuned test config

First-half MOT20-01/02 (1,606 frames): score-only ranges score 61.42 HOTA
(0.85-0.99), 61.41 (0.90-0.99), 61.15 (0.80-0.99); score+occlusion scores
61.37 (0.85), 61.57 (0.90), 61.43 (0.80), with beta making no measurable
difference. The frozen winner (0.90-0.99, beta 0) on the held-out second
half reaches only 53.38 HOTA / 69.92 IDF1, below both untuned matched
variants (53.43/70.19 and 53.45/70.11): the validation winner does not
transfer. Appearance in the recovery round (E10/E11) changes HOTA by at
most +0.003 over the corresponding non-recovery variants.

## Timing (printed FPS, warm caches)

All runs reuse prebuilt detector and embedding caches; values exclude
forward passes and compare tracker-side overhead only.

| Variant | FPS |
|---|---:|
| Baseline | 13.23 |
| Fixed | 9.90 |
| Matched score-only | 9.75 |
| Matched score+occlusion (union) | 9.48 |
| Summed ablation | 9.50 |
| Fixed, aw-off control | 9.81 |
| Full | 8.86 |
| Staleness only | 9.38 |
| Smoothing only | 9.36 |
| Occlusion only | 9.46 |
| Recovery appearance (E10/E11) | 9.61 / 9.47 |

Cold component timing (MOT20-01, 214 frames, caches cleared): detector
54.6 ms/frame, OSNet embedding 129.9 ms/frame (43 crops/frame); cold
end-to-end printed FPS 4.37 (fixed), 4.27 (score+occlusion), 4.31 (full).
See `scripts/time_components.py`.

## Per-sequence variation

Per-sequence metrics for all variants are in
`evidence/matched_metrics.csv`. Fixed-rate gains concentrate on MOT20-01
and MOT20-05; score-plus-occlusion is slightly above fixed on MOT20-02 and
MOT20-03 HOTA and below it on the other two. We do not attach significance
to that ordering with only four sequences.

## Files

- `evidence/matched_metrics.csv`: combined and per-sequence metrics.
- `evidence/coefficient_audit.csv`: per-detection coefficient audit.
- `evidence/recovery_metric.csv`: overlap-event recovery table.
- `results/logs/matched/`: per-frame alpha logs for the logged runs.
- Release `v1.1.0`: raw tracker outputs and key component logs.
- `results/figures/results_activation.pdf`: figure used in the paper.
- `results/figures/qualitative_examples.pdf`: selected overlap events.
