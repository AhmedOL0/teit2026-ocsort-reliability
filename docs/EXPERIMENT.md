# Experiment setup

## Data and split

We use the second half of the four MOT20 training sequences, reindexed to
frames `1..N/2`. The evaluated frames are:

| Sequence | Full length | Evaluated frames | Original frames |
|---|---:|---:|---|
| MOT20-01 | 429 | 214 | 000216-000429 |
| MOT20-02 | 2782 | 1390 | 001393-002782 |
| MOT20-03 | 2405 | 1202 | 001204-002405 |
| MOT20-05 | 3315 | 1657 | 001659-003315 |

Total: 4,463 frames. This is the `val_half` split from the upstream project.
The first half contains the midpoint frame (215, 1392, 1203 and 1658); the
evaluation half starts on the next frame. The two halves partition each
sequence, so no frame is skipped.

The ground truth and `seqinfo.ini` in `protocol/gt/` match this half split.
`protocol/seqmap/MOT20-train.txt` lists the four sequence names for TrackEval.

## Detector and ReID

- Detector: YOLOX-X, `bytetrack_ablation.pth.tar`, trained on CrowdHuman and
  the MOT17 half-training split. It never saw MOT20.
- ReID: OSNet-x1.0 with MSMT17 weights.
- Detector threshold: 0.6.
- ReID crop: 128 x 256.
- Appearance association weight: 0.75 for all appearance variants.

The detector and ReID checkpoints are not included in this repository.

## Variants

| Role | Flags |
|---|---|
| Baseline | `--emb_off --aw_off` |
| Fixed-rate control | `--update_mode fixed --alpha_fixed_emb 0.95 --grid_off` |
| Score-only secondary | `--update_mode score --alpha_fixed_emb 0.95 --grid_off` |
| Score + per-frame occlusion | `--update_mode reliability --alpha_min 0.85 --alpha_max 0.99 --grid_off` |

The flag name `reliability` is historical. In the executed code it implements
score plus current-frame occlusion only; temporal smoothing and track staleness
were not active. See `IMPLEMENTATION_AUDIT.md`.

The fixed-rate control is the key comparison. If the score-plus-occlusion update
does not beat it, the extra occlusion term is not adding value.

The occlusion-only ablation removes the score term: `r_occ = 1 - a`, with
`alpha_occ = alpha_max - (alpha_max - alpha_min) * (1 - a)`. It uses the
union-based current-frame occlusion estimate and the same 0.85-0.99 bounds.

The gain search uses the first halves of MOT20-01 and MOT20-02 (1,607 frames).
The selected setting is evaluated on the full four-sequence second-half split
(4,463 frames). Those two sequences therefore occur in both stages at disjoint
frames; the evaluation is a temporal holdout, not a sequence-independent test.

## Association setting

All three appearance variants share the same association configuration: the
base appearance weight is 0.75 (`--w_assoc_emb`, the default) and the adaptive
weighting inherited from Deep-OC-SORT stays enabled, because the appearance
runs do not pass `--aw_off` (`--aw_param` defaults to 0.5). The effective
weight therefore varies by detection-track pair. The baseline passes
`--emb_off --aw_off` and disables appearance and adaptive weighting. Among
the appearance variants, only the template update rule differs.

Appearance similarity contributes to the first association round. The second,
recovery round uses IoU alone in the primary configurations. After a recovery
match, its detection descriptor still updates the track template using the
variant's gain and can affect a later first-round match. E10/E11 separately
enable appearance similarity in the recovery assignment.

## Commands

Run from the root of the patched Deep-OC-SORT checkout:

```powershell
# Baseline: also builds the detector cache
python main.py --dataset mot20 --exp_name ocsort_base --emb_off --aw_off

# Fixed-rate appearance
python main.py --dataset mot20 --exp_name ocsort_fixed --update_mode fixed --alpha_fixed_emb 0.95 --grid_off --log_alpha logs\ocsort_fixed

# Score-only appearance
python main.py --dataset mot20 --exp_name ocsort_score --update_mode score --alpha_fixed_emb 0.95 --grid_off --log_alpha logs\ocsort_score

# Score + per-frame occlusion (flag name is historical)
python main.py --dataset mot20 --exp_name ocsort_reliability --update_mode reliability --alpha_min 0.85 --alpha_max 0.99 --grid_off --log_alpha logs\ocsort_reliability

# TrackEval (the script is in src/ in this repo)
python eval_ocsort_mot20.py
```

If the script is not at the root of the patched checkout, run it from `src/`
and pass `--deep-ocsort` and `--trackeval` if your folders are not siblings.

The detector cache is created by the baseline run and reused by the appearance
runs. The baseline replay from the cache is byte-identical to the original
baseline on all four sequences.

## Runtime sample

The timing runs use MOT20-01 with a warm detector cache and a cold OSNet
embedding cache. They include feature extraction for the sampled sequence, but
they are not a full end-to-end timing of the complete dataset.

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
| E4 score+occ union | `--update_mode reliability --alpha_min 0.85 --alpha_max 0.99 --occ_mode union --grid_off --log_alpha logs2/ocsort_reliability_m` | score + occlusion (union) |
| E5 score+occ sum | same as E4 with `--occ_mode sum` | ablation: original summed estimate |
| Control A | E2 plus `--aw_off` | appearance on, adaptive weighting off |
| E6 full | E4 plus `--occ_smooth_beta 0.5` (staleness on) | score + occlusion + temporal smoothing + staleness |
| E7 staleness only | E4 plus `--staleness_off` removed (beta 0, staleness captured pre-update) | isolates the staleness factor |
| E8 smoothing only | E4 plus `--occ_smooth_beta 0.5 --staleness_off` | isolates temporal smoothing |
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
