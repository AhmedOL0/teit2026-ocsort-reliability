# Results (primary matched-range study and follow-up evaluations)

Combined metrics on the MOT20 second-half split (4,463 frames). Both adaptive
variants use the matched gain range 0.85-0.99, so score-only against
score-plus-occlusion isolates the occlusion factor. The earlier experiment,
preserved at tag `v1.0.0`, has its own results; its score-only row (53.57 HOTA,
70.22 IDF1) used the unmatched
0.95-1.00 range and is reported separately. The baseline, fixed-rate and
summed-occlusion runs reproduce their original metrics exactly.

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

### Paired sequence uncertainty on the primary MOT20 comparison

TrackEval was rerun on the preserved score-only and score-plus-occlusion
outputs. The combined metrics reproduced the committed primary values to the
reported precision. The paired sequence bootstrap below uses the full-
precision per-sequence exports and treats each of the four sequences as one
unit. It is descriptive: four sequences are too few to support a strong
population-level uncertainty claim, and resampling sequences does not estimate
run-to-run variation.

| Metric | Macro mean difference (score+occlusion − score-only) | 95% sequence-bootstrap interval | Positive / negative / tie |
|---|---:|---:|---:|
| HOTA (points) | +0.006 | [-0.037, +0.058] | 2 / 2 / 0 |
| AssA (points) | -0.021 | [-0.124, +0.096] | 1 / 3 / 0 |
| MOTA (points) | +0.014 | [-0.001, +0.036] | 3 / 1 / 0 |
| IDF1 (points) | -0.138 | [-0.382, +0.048] | 2 / 2 / 0 |
| IDSW (count) | -2.0 | [-3.5, 0.0] | 1 / 3 / 0 |
| Frag (count) | -2.5 | [-5.5, -0.5] | 0 / 3 / 1 |

The macro mean is an unweighted mean of the four per-sequence differences; it
is distinct from the combined TrackEval result. The bootstrap used 50,000
paired resamples (seed 20261217). For IDSW and Frag, negative differences mean
fewer errors. Full-precision values and per-sequence deltas are in
`evidence/mot20_matched_metrics_full_precision.csv` and
`evidence/mot20_sequence_deltas.csv`; `scripts/analyze_mot20_sequence_uncertainty.py`
recreates them from TrackEval detailed exports and checks the combined metrics
against `evidence/matched_metrics.csv`.

## Ablations

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| Score+occlusion, summed estimate (E5) | 53.44 | 53.86 | 64.11 | 70.10 | 1089 | 7772 |
| Score + occlusion + staleness (E7; no smoothing) | 53.45 | 53.89 | 64.12 | 70.11 | 1076 | 7760 |
| Score + occlusion + smoothing (E8; staleness off) | 53.46 | 53.90 | 64.12 | 70.13 | 1077 | 7761 |
| Occlusion only (E9) | 53.32 | 53.64 | 64.12 | 69.99 | 1072 | 7760 |
| Fixed, adaptive weighting off (Control A) | 53.32 | 53.65 | 64.10 | 70.01 | 1098 | 7779 |

The union estimate is marginally above the summed estimate (+0.02 HOTA,
-13 switches). Adding staleness or smoothing individually to the
score-plus-occlusion configuration changes HOTA by no more than 0.01.
Occlusion without score is the weakest appearance variant on IDF1. Control A
shows adaptive association weighting contributes roughly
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

## Overlap-event boundary identity consistency (exploratory)

The metric in `scripts/recovery_metric.py` forms target-level events: a
maximal run of at least three consecutive frames where a GT identity overlaps
any other GT box at IoU >= 0.25. Changing overlap partners do not split a run;
an unflagged or missing GT frame ends it. For each candidate event, the nearest
one-to-one greedy IoU match (threshold 0.5) in the five frames before and after
is selected. An event without both matches is ineligible for the conditional
consistency rate but remains in the all-candidate denominator. An event is
boundary-consistent when the selected track IDs before and after are equal;
identity continuity within the event is not assessed. Of 6,063 MOT20 candidate
events, 3,124 are short (3-29 frames) and 2,939 are long (30+ frames). For
short events,
the conditional consistency rate is 98.8-98.9%, while the boundary-consistent
share of all short candidates is 60.6%. For long events, the conditional
consistency rate is 84.8-85.8%, and the all-candidate share is 40.9-41.4%.
The distinction matters because only 1,419 of the 2,939 long candidates have
both boundary matches. DanceTrack has 5,548 candidates (4,677 short, 871
long); its long conditional consistency rate is 67.6-76.4% and its all-candidate share is
42.5-47.9%.
Per-tracker counts and rates for both datasets are in
`evidence/recovery_metric.csv` and
`evidence/dance_recovery_event_denominators.csv`.

## Broader evaluation

The earlier full-sequence MOT20 run is exploratory (8,931 frames, CMC off).
It includes the temporal halves used for validation and the primary study,
so it is not an independent test. DanceTrack validation uses 25 sequences
(25,508 frames), the DanceTrack YOLOX detector and the SBS-S50 FastReID
embedder. Their SHA-256 hashes are in `evidence/checksums.txt`.

| Evaluation | Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---|---:|---:|---:|---:|---:|---:|
| DanceTrack | Baseline | 49.94 | 33.09 | 85.06 | 49.30 | 1952 | 3949 |
| DanceTrack | Fixed | 54.36 | 39.01 | 85.36 | 54.70 | 1650 | 3797 |
| DanceTrack | Score (matched) | 53.66 | 37.99 | 85.44 | 53.93 | 1600 | 3765 |
| DanceTrack | Score+occ (union) | 54.51 | 39.14 | 85.42 | 54.78 | 1602 | 3743 |
| DanceTrack | Full | 54.68 | 39.38 | 85.41 | 55.16 | 1604 | 3747 |
| DanceTrack | Recovery appearance (rerun) | 54.69 | 39.42 | 85.42 | 55.13 | 1601 | 3745 |
| Full MOT20, CMC off | Baseline | 52.31 | 51.18 | 64.88 | 68.10 | 2114 | 14010 |
| Full MOT20, CMC off | Fixed | 52.94 | 52.38 | 64.92 | 69.08 | 1932 | 13928 |
| Full MOT20, CMC off | Score (matched) | 52.90 | 52.26 | 64.93 | 69.02 | 1922 | 13909 |
| Full MOT20, CMC off | Score+occ (union) | 52.87 | 52.20 | 64.92 | 69.00 | 1944 | 13910 |
| Full MOT20, CMC off | Full | 52.87 | 52.20 | 64.92 | 69.00 | 1951 | 13913 |

On DanceTrack, score+occlusion is +0.85 aggregate HOTA and +0.85 IDF1 over
matched score-only, while score-only has slightly higher MOTA and fewer ID
switches. The full variant has the highest aggregate HOTA and IDF1. The
aggregate TrackEval difference is computed over the combined evaluation; the
bootstrap instead takes the unweighted mean of 25 paired per-sequence
differences, so the two quantities are not identical. Per-sequence HOTA
improves on 11 sequences, declines on 12 and ties on 2. The paired, unweighted
sequence bootstrap gives a mean difference of +0.630 HOTA (95% interval
[-0.499, 1.928]) and +0.838 IDF1 ([-0.744, 2.573]). It uses full-precision
per-sequence TrackEval metrics recomputed from the released v1.2.0 tracker
outputs and preserved in `evidence/dance_metrics_full_precision.csv`. The
intervals describe sequence variation, not repeated-run uncertainty. See
`evidence/dance_sequence_deltas.csv`,
`evidence/dance_sequence_bootstrap.csv` and
`results/figures/dance_sequence_deltas.pdf`. The builder is
`scripts/build_dance_metrics_full_precision.py` (run it with
`--eval-dir evidence/dance_eval` after TrackEval evaluation). The detector,
embedder and scene type differ on DanceTrack, so the contrast is descriptive,
not causal.

The paired sequence bootstrap also covers AssA, MOTA, IDSW and fragmentation.
The percentile intervals include zero for all six metrics. Mean per-sequence
differences are +0.740 AssA points (95% interval [-0.907, 2.509]), -0.038
MOTA points ([-0.085, 0.005]), +0.08 IDSW ([-1.56, 1.68]) and -0.88
fragmentations ([-2.00, 0.16]). Leave-one-sequence-out mean ranges are
[+0.203, +1.175] AssA, [-0.047, -0.024] MOTA, [-0.25, +0.46] IDSW and
[-1.083, -0.583] fragmentations. These are equal-weight sequence summaries;
they complement, rather than replace, the combined TrackEval values and do not
estimate run-to-run variation. `scripts/analyze_dance_sequences.py`
regenerates the summary.

A separate post-hoc moderator check asks whether the per-sequence HOTA change
is larger when more people are in overlapping boxes. We define overlap
exposure as the fraction of ground-truth person-frames with IoU at least 0.25
against another ground-truth box. Spearman's rho is -0.316 (50,000-sequence
bootstrap 95% interval [-0.661, 0.133]); a two-sided permutation test gives
p=0.123. This does not support a positive overlap-benefit relationship. The
interval is wide, and the ground-truth proxy is not the detector-box signal
used by the tracker. Per-sequence inputs and outputs are in
`evidence/dance_overlap_exposure.csv` and
`evidence/dance_overlap_moderation.csv`; regenerate them with
`scripts/analyze_dance_overlap_moderation.py` and the DanceTrack validation
COCO annotations.

DanceTrack overlap-event boundary consistency (exploratory) is
87.9% conditional overall for score+occlusion/full vs 87.7% score-only and
84.2% baseline. For long events,
the conditional rates are 76.4%, 74.3%, and 67.6%, respectively; all-candidate
rates are 47.9%, 46.5%, and 42.5%. Full denominator details, including short
events, are in `evidence/dance_recovery_event_denominators.csv` and the
earlier length bins remain in `evidence/dance_recovery.csv`.

The separate cached DanceTrack recovery-appearance rerun used the reliability
gain with staleness disabled and appearance in the recovery round. TrackEval
reports 54.69 HOTA, 39.42 AssA, 85.42 MOTA, 55.13 IDF1, 1,601 ID switches and
3,745 fragments. Per-sequence output is retained in
`evidence/dance_recovery_appearance.csv`. This is descriptive because the
recovery configuration does not match every detail of the earlier DanceTrack
rows.

## Validation tuning and tuned test config

The search uses the first halves of MOT20-01 and MOT20-02 (1,607 frames).
The selected setting is evaluated on the complete second-half split of all
four MOT20 sequences (4,463 frames); the two tuning sequences therefore
reappear at disjoint, later frames. This is a temporal holdout, not a
sequence-independent test.

First-half MOT20-01/02 (1,607 frames): score-only ranges score 61.42 HOTA
(0.85-0.99), 61.41 (0.90-0.99), 61.15 (0.80-0.99); score+occlusion scores
61.37 (0.85), 61.57 (0.90), 61.43 (0.80), with beta making no measurable
difference. The frozen winner (0.90-0.99, beta 0) on the held-out second
half reaches only 53.38 HOTA / 69.92 IDF1, below both untuned matched
variants (53.43/70.19 and 53.45/70.11): the validation winner does not
transfer. Appearance in the recovery round (E10/E11) changes HOTA by at
most +0.003 over the corresponding non-recovery variants.

The directly reported search rows, their gain settings, evaluated sequences
and frame count are recorded in
[`evidence/validation_search_metrics.csv`](../evidence/validation_search_metrics.csv).
The source table reports HOTA to two decimal places; it does not provide the
other TrackEval metrics for this two-sequence search. The
`beta_0_5_value_at_reported_precision` column records the paper's statement
that the tested adaptive settings had the same HOTA at the reported precision
with smoothing beta 0.5. Staleness settings were not reported for these
search rows.

## Timing (single-run measurements; protocols differ)

The committed timing summary records the following measurements. They use
separate run scopes and are not a same-sequence paired comparison; missing
variant/protocol combinations are not inferred.

| Run | FPS | Protocol |
|---|---:|---|
| Baseline end-to-end | 5.48 | MOT20 second half; detector inference plus tracking |
| Baseline cached replay | 8.77 | MOT20 second half; precomputed detections, tracker replay |
| Fixed + OSNet | 3.79 | MOT20-01; warm detector cache, cold embedding cache; OSNet extraction included |
| Score-only + OSNet | 3.84 | MOT20-01; warm detector cache, cold embedding cache; OSNet extraction included |
| Score + occlusion + OSNet | 3.89 | MOT20-01; warm detector cache, cold embedding cache; OSNet extraction included |

Per-frame detector and OSNet forward timings are measured separately by
`scripts/time_components.py`; they should not be added to these printed FPS
measurements. Selective extraction has its own first-half cached-input timing
below and excludes the first 100 frames of each sequence.
## Per-sequence variation

Per-sequence metrics for all variants are in
`evidence/matched_metrics.csv`. Fixed-rate gains concentrate on MOT20-01
and MOT20-05; score-plus-occlusion is slightly above fixed on MOT20-02 and
MOT20-03 HOTA and below it on the other two. We do not attach significance
to that ordering with only four sequences.

## Files

- `evidence/matched_metrics.csv`: combined and per-sequence metrics.
- `evidence/coefficient_audit.csv`: per-detection coefficient audit.
- `evidence/recovery_metric.csv` and `evidence/dance_recovery_event_denominators.csv`:
  per-tracker candidate, eligibility, recovered counts, and both recovery rates.
- `evidence/timing_summary.csv`: FPS measurements with their distinct protocols.
- `results/logs/matched/`: per-frame alpha logs for the logged runs.
- Release `v1.1.0`: raw tracker outputs and key component logs.
- `results/figures/results_activation.pdf`: figure used in the paper.
- `results/figures/qualitative_examples.pdf`: selected overlap events.

## Corrected CMC-on full-sequence rerun and first-half ablations

The earlier full-sequence MOT20 table above was evaluated with CMC disabled.
The CMC-on rerun below uses the SIFT affine cache and the corrected TrackEval
workspace. It covers all 8,931 frames across the four MOT20 train sequences;
the original half-split GMC caches were restored and independently verified
after the run.

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 52.27 | 51.13 | 64.87 | 67.98 | 2108 | 14015 |
| Fixed-rate | 52.84 | 52.20 | 64.91 | 68.95 | 1937 | 13926 |
| Score-only | 52.84 | 52.16 | 64.92 | 68.95 | 1927 | 13911 |
| Score + occlusion (union) | 52.83 | 52.15 | 64.91 | 68.93 | 1948 | 13907 |
| Full | 52.84 | 52.15 | 64.91 | 68.94 | 1941 | 13911 |
| Score + occlusion + recovery appearance | 52.85 | 52.19 | 64.91 | 68.96 | 1946 | 13905 |

On the held-out MOT20 first-half split, fixed-rate is the comparison baseline
for the lightweight gallery, α and GMC checks. The score+occlusion runs use
the matched 0.85–0.99 α range. All values are from a single split and seed;
differences under 0.3 HOTA are descriptive and do not establish a stable
ranking across sequences.

| First-half variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| Fixed-rate EMA, SIFT CMC | 54.64 | 55.10 | 65.88 | 70.90 | 819 | 6096 |
| Score-only EMA, α 0.85–0.99 | 54.83 | 55.44 | 65.89 | 71.14 | 810 | 6091 |
| Score + union occlusion, α min 0.85 | 54.86 | 55.53 | 65.87 | 71.26 | 819 | 6092 |
| Score + union occlusion, α min 0.90 | 54.87 | 55.53 | 65.87 | 71.28 | 829 | 6097 |
| Gallery template, size 10 | 54.82 | 55.45 | 65.88 | 71.10 | 848 | 6098 |
| ORB CMC, fixed-rate EMA | 54.91 | 55.61 | 65.89 | 71.20 | 820 | 6104 |
| Downscaled sparse CMC, fixed-rate EMA | 54.80 | 55.38 | 65.89 | 71.09 | 821 | 6088 |

The gallery run gains 0.18 HOTA and 0.20 IDF1 over EMA while producing 29
more identity switches. Against the fixed-rate SIFT baseline, ORB changes
HOTA by +0.27 and IDF1 by +0.30; downscaled sparse changes them by +0.16 and
+0.19. These are single-split comparisons, not evidence that either method
is generally better. Both candidate prefixes were compared with the SIFT affine rows and
passed the repository's overlap/identity/translation verification before
tracking. Mean absolute affine deviation from SIFT was 0.0735 for ORB and
0.0674 for downscaled sparse flow across the four sequences; identity rates
were at most 0.5%, and maximum absolute translation was 3.5 px (ORB) and
2.7 px (sparse). The first-half table and per-sequence rows are in
`evidence/firsthalf_metrics.csv`; the full-sequence table is in
`evidence/fullcmc_metrics.csv`. Per-sequence candidate GMC deviations are in
`evidence/gmc_candidate_affine_deviation.csv`; restored half-cache SIFT
verification rows are in `evidence/gmc_sift_verification.csv`.

The frozen first-half α comparisons favor the 0.90 minimum by only 0.01 HOTA
and 0.02 IDF1 over 0.85. This is too small to justify retuning the paper's α
claim. BoT-SORT and Hybrid-SORT remain related-work/future-work context; their
association changes are not included in these attribution runs.

### Selective appearance extraction

The first-half speed ablation skips OSNet extraction only when a detection has
one mutual IoU match above the tracker threshold and a 0.15 IoU margin over its
next candidate. Ambiguous, unmatched and new detections retain embeddings.
The embedding cache was disabled in both runs, while detector and SIFT CMC
caches were warm. Warm FPS excludes the first 100 frames of each sequence.

| Variant | PDE | Warm FPS | HOTA | AssA | MOTA | IDF1 | IDSW |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full embedding extraction | 100.00% | 5.02 | 54.644 | 55.097 | 65.880 | 70.897 | 819 |
| Selective, margin 0.15 | 32.51% | 12.51 | 54.655 | 55.126 | 65.879 | 70.930 | 834 |

Selective extraction computed 67.5% fewer embeddings and measured 2.49× warm
FPS, with nearly unchanged HOTA/IDF1 and 15 more ID switches on this split.
This supports an efficiency trade-off for this setting; it is not a general
latency claim because detector and image loading were not measured cold and
the experiment uses one split and seed. The raw per-frame profile is retained
in `evidence/embedding_profile_full.csv` and
`evidence/embedding_profile_selective.csv`; the summary table is
`evidence/embedding_efficiency.csv`.
