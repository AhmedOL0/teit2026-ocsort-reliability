# Experiment setup

## Data and split

The primary comparison uses the second half of four MOT20 training sequences,
reindexed to frames `1..N/2` for TrackEval.

| Sequence | Full length | Evaluated frames | Original frames |
|---|---:|---:|---|
| MOT20-01 | 429 | 214 | 000216-000429 |
| MOT20-02 | 2782 | 1390 | 001393-002782 |
| MOT20-03 | 2405 | 1202 | 001204-002405 |
| MOT20-05 | 3315 | 1657 | 001659-003315 |

The primary split contains 4,463 frames. The first half includes each
sequence's midpoint; the second half starts on the following frame. Together
the halves cover every frame. Ground truth, sequence information and the
TrackEval sequence map are in `protocol/`.

## Models and fixed settings

- Detector: YOLOX-X with `bytetrack_ablation.pth.tar`, trained on CrowdHuman
  and the MOT17 half-training split. It was not trained on MOT20.
- ReID: OSNet-x1.0 with MSMT17 weights; crops are resized to 128 x 256.
- Detection threshold: 0.6. Appearance association weight: 0.75.
- The detector and ReID checkpoints are external; their hashes are in
  `evidence/checksums.txt`.

## Primary comparison

The research comparison is matched score-only against matched
score-plus-occlusion. Both use the same 0.85-0.99 gain range, detections and
association settings. Fixed-rate appearance is a reference. The no-appearance
baseline disables appearance and adaptive association weighting, so comparisons
against that baseline also include an association change.

| Variant | Configuration |
|---|---|
| Baseline | `--emb_off --aw_off` |
| Fixed-rate | `--update_mode fixed --alpha_fixed_emb 0.95 --grid_off` |
| Score-only | `--update_mode score --alpha_min 0.85 --alpha_max 0.99 --grid_off` |
| Score + union occlusion | `--update_mode reliability --occ_mode union --alpha_min 0.85 --alpha_max 0.99 --staleness_off --grid_off` |
| Full | Score + union occlusion, `--occ_smooth_beta 0.5`; staleness enabled |

The `reliability` flag name is historical: it means score plus current-frame
occlusion. The full variant adds per-track temporal smoothing and a staleness
factor. The primary recovery round uses IoU alone; E10/E11 are separate runs
that add appearance to recovery assignment. Detailed ablations and commands
are listed below and in `docs/RESULTS.md`.

## Association and validation

Appearance variants share the Deep-OC-SORT association configuration, including
adaptive appearance weighting (`--aw_param 0.5`). The template update is the
controlled factor between the matched score-only and score-plus-occlusion
runs. The first-half validation search uses MOT20-01 and MOT20-02 (1,607
frames). Since those are the same sequences as the held-out evaluation but
non-overlapping frames, this is a temporal holdout, not a sequence-independent
test.

## Representative commands

Run `main.py` from the patched Deep-OC-SORT checkout with its external model,
dataset and cache paths configured. The default MOT20 split is `val_half`.

```powershell
# Baseline; also warms the detector cache
python main.py --dataset mot20 --split val_half --exp_name ocsort_base --emb_off --aw_off

# Fixed-rate reference
python main.py --dataset mot20 --split val_half --exp_name ocsort_fixed_m --update_mode fixed --alpha_fixed_emb 0.95 --grid_off --log_alpha logs\ocsort_fixed_m

# Matched score-only
python main.py --dataset mot20 --split val_half --exp_name ocsort_score_m --update_mode score --alpha_min 0.85 --alpha_max 0.99 --grid_off --log_alpha logs\ocsort_score_m

# Matched score plus union occlusion
python main.py --dataset mot20 --split val_half --exp_name ocsort_reliability_m --update_mode reliability --occ_mode union --alpha_min 0.85 --alpha_max 0.99 --staleness_off --grid_off --log_alpha logs\ocsort_reliability_m

# Full update: smoothing plus the enabled staleness factor
python main.py --dataset mot20 --split val_half --exp_name ocsort_full_m --update_mode reliability --occ_mode union --alpha_min 0.85 --alpha_max 0.99 --occ_smooth_beta 0.5 --grid_off --log_alpha logs\ocsort_full_m
```

The baseline replay from the detector cache was byte-identical to the original
baseline on all four sequences. TrackEval commands and the half-split setup are
documented in `docs/PROTOCOL.md`; follow-up run builders are listed in
`scripts/README.md`.

## Runtime protocol

The original timing runs use MOT20-01 with a warm detector cache and a cold
OSNet embedding cache. The selective-extraction speed experiment disables the
embedding cache but keeps detector and SIFT CMC caches warm, and excludes the
first 100 frames of each sequence. Neither protocol is a cold end-to-end
measurement. Full timing details are in `evidence/timing_summary.csv` and
`docs/RESULTS.md`.

## Historical v1.0.0 activation log

The original `v1.0.0` log stores the per-detection gain from score and
current-frame occlusion but did not separate their effects. In that version,
the staleness helper ran after the track update reset `time_since_update`, so
it evaluated to 1 and had no effect. The matched-range branch captures
staleness before the update and records the applied and counterfactual gains;
see `docs/IMPLEMENTATION_AUDIT.md` and `evidence/coefficient_audit.csv`.

## Matched-range experiment (branch `matched-range-experiment`)

This branch reruns the comparison with the confound removed: score-only and
score-plus-occlusion share the same gain limits (0.85-0.99), occlusion uses
the union of front-box intersections, and every matched detection logs its
score components so the occlusion contribution can be measured directly
(`delta_alpha = 0.14 * sigma * a`). The `main` branch and tag `v1.0.0` keep
the original experiment unchanged.

| Run | Flags | Role |
|---|---|---|
| E1 baseline | `--emb_off --aw_off` | motion-only reference |
| E2 fixed | `--update_mode fixed --alpha_fixed_emb 0.95 --grid_off --log_alpha logs2/ocsort_fixed_m` | fixed-rate control |
| E3 score matched | `--update_mode score --alpha_min 0.85 --alpha_max 0.99 --grid_off --log_alpha logs2/ocsort_score_m` | score-only, matched range |
| E4 score+occ union | `--update_mode reliability --alpha_min 0.85 --alpha_max 0.99 --occ_mode union --staleness_off --grid_off --log_alpha logs2/ocsort_reliability_m` | score + occlusion (union), smoothing and staleness off |
| E5 score+occ sum | E4 with `--occ_mode sum` | summed occlusion, smoothing and staleness off |
| Control A | E2 plus `--aw_off` | appearance on, adaptive weighting off |
| E6 full | E4 with `--staleness_off` removed plus `--occ_smooth_beta 0.5` | score + occlusion + temporal smoothing + staleness |
| E7 score+occ+staleness | E4 without `--staleness_off` (beta 0; pre-update staleness) | adds staleness to the score+occlusion base |
| E8 score+occ+smoothing | E4 plus `--occ_smooth_beta 0.5 --staleness_off` | adds smoothing to the score+occlusion base; staleness off |
| E9 occlusion only | `--update_mode occlusion --alpha_min 0.85 --alpha_max 0.99 --occ_mode union --grid_off` | ablation: no score term |

Staleness is captured before the track update resets `time_since_update`
(pre-update call in `ocsort.py`), so E6/E7 actually exercise the factor
`exp(-tsu/30)`. E4 predates that fix in the run folder and is equivalent to
beta 0 with staleness off. Temporal smoothing blends each track's stored
occlusion estimate: `a_smooth = beta * a_prev + (1 - beta) * a_current`.

Score-only matched formula: `alpha = 0.99 - 0.14 * sigma`.
Score+occlusion: `alpha = 0.99 - 0.14 * sigma * (1 - a)`.
Component logs (`component_log.csv`) record per matched detection: score,
sigma, occlusion (union and sum), both hypothetical alphas, the applied
alpha and `delta_alpha`. Summarize with `scripts/coefficient_audit.py`.
Evaluate with `scripts/eval_matched.py`.

## Follow-up phases at current branch HEAD

These runs supplement the primary second-half comparison. Their results are
kept in separate evidence tables because the split or execution mode differs.

- **Full CMC-on MOT20:** all four complete MOT20 train sequences are tracked
  with the SIFT GMC cache and evaluated with the corrected TrackEval copy.
  Results: `evidence/fullcmc_metrics.csv`.
- **First-half single-factor runs:** gallery template size 10; score-only and
  score-plus-union-occlusion α minima 0.85/0.90; ORB and downscaled-sparse
  CMC candidates, each compared with the fixed-rate SIFT baseline. Results:
  `evidence/firsthalf_metrics.csv`. Affine checks:
  `evidence/gmc_candidate_affine_deviation.csv` and
  `evidence/gmc_sift_verification.csv`.
- **Selective embedding extraction:** `--selective_emb --selective_margin
  0.15 --emb_cache_off --embedding_batch_size 64 --grid_off` on the first-half
  split. The paired full-extraction control uses the same cache settings but
  omits `--selective_emb`. PDE and warm FPS definitions and metrics are in
  `evidence/embedding_efficiency.csv`; raw per-frame profiles are beside it.
- **DanceTrack recovery appearance:** the cached validation run uses the
  reliability gain, union occlusion, staleness disabled, and
  `--grid_off --recovery_emb`. The DanceTrack embedding cache contains one
  2,048-D descriptor per detection, so keep `--grid_off` enabled. Results:
  `evidence/dance_recovery_appearance.csv`.

The selective run uses an embedding batch size of 64 (within the available
6–7 GB VRAM budget). Detector and GMC caches stay warm for the throughput
comparison; only the embedding cache is disabled. Warm FPS excludes the first
100 frames of each sequence. All first-half follow-up metrics are one-run
results and are not significance claims.
