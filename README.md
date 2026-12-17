# OC-SORT appearance update study

TEIT 2026, Group G09: Ahmed Ouarrali, Mehdi Kadiri, Harib Achraf.

This repository documents our MOT20 study of appearance-template updates in
OC-SORT. We test whether adding occlusion to a score-based EMA improves on
fixed-rate and score-only updates when the gain range is held constant. The
follow-up evaluations cover camera-motion compensation, gallery templates,
selective embedding extraction and recovery appearance on DanceTrack.

The tagged releases preserve the experiment snapshots. The v1.2.0 release and
its raw outputs are available at
[v1.2.0](https://github.com/AhmedOL0/teit2026-ocsort-reliability/releases/tag/v1.2.0).
The [current article PDF](https://github.com/AhmedOL0/teit2026-ocsort-reliability/blob/q1-improvements/paper/TEIT2026_A04_OCSORT_Article.pdf)
and this README reflect the `q1-improvements` development branch. The student
project version remains on `main`; this branch adds literature context and a
research-development plan, plus a paired per-sequence uncertainty analysis of
the preserved MOT20 results. No new tracker benchmark run was added here.

| Release | Snapshot |
|---|---|
| `v1.0.0` | Earlier unmatched-range experiment and its raw outputs |
| `v1.1.0` | Primary matched-range half-split study and component logs |
| `v1.2.0` | Supplementary full-sequence, DanceTrack, tuning and recovery runs with raw outputs |
| Commit `262a350` | Supplementary CMC-on, first-half, selective-extraction and recovery evidence; raw outputs are not bundled in a tagged release |
| `main` | Student-project snapshot; the Q1 development work is kept separate |
| `q1-improvements` | Current article draft, expanded uncertainty analysis and research plan |

## Main matched-range result

The primary comparison uses the second half of four MOT20 train sequences
(4,463 frames). Score-only and score-plus-occlusion use the same 0.85–0.99
gain range. On this split, all appearance variants improve over baseline, but
score-plus-occlusion does not consistently beat the simpler updates.

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| OC-SORT baseline | 53.01 | 53.12 | 64.07 | 69.58 | 1159 | 7821 |
| Fixed-rate appearance | 53.52 | 54.05 | 64.11 | 70.28 | 1086 | 7782 |
| Matched score-only | 53.43 | 53.86 | 64.11 | 70.19 | 1084 | 7771 |
| + matched score + occlusion (union) | 53.45 | 53.89 | 64.12 | 70.11 | 1076 | 7761 |
| + full (smoothing + staleness) | 53.46 | 53.90 | 64.12 | 70.13 | 1077 | 7761 |

The score-plus-occlusion result is +0.02 HOTA and −0.08 IDF1 versus matched
score-only. These small differences are descriptive; we do not claim statistical
significance from four sequences and one run. The component audit shows that
occlusion changed the coefficient on the evaluated detections, so the small
result is not explained by an inactive condition.

The full-precision paired sequence analysis gives a macro HOTA difference of
+0.006 points for score-plus-occlusion over score-only (95% sequence-bootstrap
interval [-0.037, +0.058]). With four sequences, this is descriptive and does
not estimate run-to-run variation. Full metrics, per-sequence deltas and source
output hashes are in
[`evidence/mot20_sequence_bootstrap.csv`](evidence/mot20_sequence_bootstrap.csv),
[`evidence/mot20_sequence_deltas.csv`](evidence/mot20_sequence_deltas.csv) and
[`evidence/mot20_matched_output_hashes.csv`](evidence/mot20_matched_output_hashes.csv).

DanceTrack is a supplementary evaluation with its own YOLOX detector and
DanceTrack-trained SBS-S50 FastReID model. Score+occlusion is +0.85 aggregate
HOTA and IDF1 over score-only, but per-sequence HOTA improves on 11/25
sequences, declines on 12 and ties on 2. The paired, unweighted per-sequence
bootstrap intervals span zero for both metrics. Aggregate TrackEval scores
are computed over the combined sequences; the bootstrap uses the unweighted
mean of the 25 per-sequence differences, so they are different summaries.
The paired bootstrap uses full-precision per-sequence TrackEval metrics,
recomputed from the v1.2.0 released tracker outputs and preserved in
[`evidence/dance_metrics_full_precision.csv`](evidence/dance_metrics_full_precision.csv).
Mean paired differences are +0.630 HOTA (95% interval [-0.499, 1.928]) and
+0.838 IDF1 ([-0.744, 2.573]). The intervals describe sequence variation
rather than run-to-run uncertainty. See
[`evidence/dance_sequence_deltas.csv`](evidence/dance_sequence_deltas.csv),
[`evidence/dance_sequence_bootstrap.csv`](evidence/dance_sequence_bootstrap.csv),
and [`results/figures/dance_sequence_deltas.pdf`](results/figures/dance_sequence_deltas.pdf).

The supplementary evidence and paper snapshot from before the latest review
revision are preserved at commit `262a350fc974b0717e183125b5bf1e4c21e39252`.

## Completed follow-up phases

### CMC-on full MOT20 rerun

All 8,931 frames across the four MOT20 train sequences were reevaluated with
SIFT camera-motion compensation and the corrected TrackEval setup. This table
is separate from the earlier full-sequence CMC-off results.

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 52.27 | 51.13 | 64.87 | 67.98 | 2108 | 14015 |
| Fixed-rate | 52.84 | 52.20 | 64.91 | 68.95 | 1937 | 13926 |
| Score-only | 52.84 | 52.16 | 64.92 | 68.95 | 1927 | 13911 |
| Score + occlusion | 52.83 | 52.15 | 64.91 | 68.93 | 1948 | 13907 |
| Full | 52.84 | 52.15 | 64.91 | 68.94 | 1941 | 13911 |
| Score + occlusion + recovery appearance | 52.85 | 52.19 | 64.91 | 68.96 | 1946 | 13905 |

### First-half validation and CMC candidates

The first-half MOT20 split was used for these validation ablations. The
fixed-rate EMA/SIFT row is the common reference. Gallery size is 10; the
adaptive α comparisons use matched settings.

| Variant | HOTA | IDF1 | IDSW |
|---|---:|---:|---:|
| Fixed-rate EMA, SIFT CMC | 54.64 | 70.90 | 819 |
| Score-only, α 0.85–0.99 | 54.83 | 71.14 | 810 |
| Score + union occlusion, α min 0.85 | 54.86 | 71.26 | 819 |
| Score + union occlusion, α min 0.90 | 54.87 | 71.28 | 829 |
| Gallery template, size 10 | 54.82 | 71.10 | 848 |
| ORB CMC, fixed-rate EMA | 54.91 | 71.20 | 820 |
| Downscaled sparse CMC, fixed-rate EMA | 54.80 | 71.09 | 821 |

Both candidate GMC prefixes were checked against SIFT and passed the affine
sanity checks. Their mean absolute affine deviations from SIFT were 0.0735
(ORB) and 0.0674 (downscaled sparse). Neither single-split tracker result
establishes a generally better motion estimator.

### Selective embedding extraction

Selective mode skips OSNet only for a detection with one mutual IoU match above
the tracker threshold and an IoU margin of at least 0.15. The embedding cache
was disabled in both timing runs; detector and SIFT CMC caches were warm. Warm
FPS excludes the first 100 frames of each sequence.

| Variant | PDE | Warm FPS | HOTA | IDF1 | IDSW |
|---|---:|---:|---:|---:|---:|
| Full embedding extraction | 100.00% | 5.02 | 54.644 | 70.897 | 819 |
| Selective, margin 0.15 | 32.51% | 12.51 | 54.655 | 70.930 | 834 |

Selective extraction computed 67.5% fewer embeddings and measured 2.49× warm
FPS, with nearly unchanged HOTA/IDF1 and 15 more ID switches on this split.
This is a one-split efficiency result, not a cold end-to-end deployment claim.

### DanceTrack evaluations

The DanceTrack comparison uses YOLOX with `bytetrack_dance_model.pth.tar` and
the FastReID SBS-S50 embedder with `dance_sbs_S50.pth`; SHA-256 hashes are in
`evidence/checksums.txt`. The primary DanceTrack comparison and separate
recovery-appearance rerun use distinct configurations.

### DanceTrack recovery appearance

The cached DanceTrack validation rerun used the reliability gain with staleness
disabled and appearance enabled in the recovery round. TrackEval reports 54.69
HOTA, 39.42 AssA, 85.42 MOTA, 55.13 IDF1, 1,601 ID switches and 3,745
fragments. This configuration is not identical to every earlier DanceTrack
row, so the comparison is descriptive.

## Evidence and implementation

| Path | Contents |
|---|---|
| `docs/RESULTS.md` | Full results, ablations, audit, timing and limitations |
| `evidence/matched_metrics.csv` | Primary matched-range combined and per-sequence metrics |
| `evidence/mot20_sequence_bootstrap.csv` | Paired four-sequence MOT20 bootstrap summary |
| `evidence/mot20_matched_metrics_full_precision.csv` | Full-precision primary per-sequence TrackEval metrics |
| `evidence/mot20_matched_output_hashes.csv` | SHA-256 hashes for the primary raw tracker outputs |
| `evidence/fullcmc_metrics.csv` | Corrected full MOT20 CMC-on evaluation |
| `evidence/firsthalf_metrics.csv` | First-half ablations, combined and per sequence |
| `evidence/validation_search_metrics.csv` | Reported HOTA rows for the two-sequence α search |
| `evidence/embedding_efficiency.csv` | PDE, warm FPS and selective-run metrics |
| `evidence/embedding_profile_*.csv` | Per-frame timing and extraction counts |
| `evidence/dance_recovery_appearance.csv` | DanceTrack recovery metrics, combined and per sequence |
| `evidence/gmc_*.csv` | GMC candidate comparison and restored-cache verification |
| `patches/ocsort_changes.diff` | Tracker changes against upstream Deep-OC-SORT |
| `scripts/` | Evaluation, GMC generation/comparison and evidence builders |
| `paper/` | Article source, compiled PDF and archived earlier version |
| `protocol/` | Split ground truth, sequence info and TrackEval sequence map |

The implementation is a patch on Deep-OC-SORT commit
`6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`; it is not a standalone package.
See `docs/CODE_GUIDE.md`, `docs/EXPERIMENT.md` and `docs/PROTOCOL.md` before
reproducing runs. Checkpoints, images and upstream third-party folders are not
included. Raw tracker outputs are available from the project release assets.

The α study keeps association changes out of scope. BoT-SORT and Hybrid-SORT
are cited as future comparison points; adopting their association or motion
changes here would confound attribution to the template update.

## Tests

Run `python -m pytest -q` for the local suite. The tracker integration test
requires PyTorch, Torchvision and OpenCV; it skips when those imports are
unavailable. GitHub Actions has a separate CPU integration job that installs
the pinned dependencies in `requirements-integration.txt`, verifies the
imports, and runs the full suite so that test cannot silently skip there.

## Interpretation and limitations

- Adaptive gain limits are hand-set. The 0.90 α-min validation result is only
  0.01 HOTA above the 0.85 setting, so the paper's α claim remains unchanged.
- Detector/ReID models and scene type differ on DanceTrack; those results are
  descriptive, not a direct causal comparison with MOT20.
- Selective extraction timing uses cached detections and CMC, disables the
  embedding cache, and excludes the first 100 frames of each sequence.

The updated paper source is `paper/TEIT2026_A04_OCSORT_Article.tex`; its
compiled PDF was rebuilt twice from that source. See `LICENSE.md` and
`NOTICE.md` for licensing details.
