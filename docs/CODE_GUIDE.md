# Code guide

This repository is a patch and readable source snapshot for Deep-OC-SORT at
commit `6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`; it is not a standalone
package. `src/` is synchronized to the patched tracker used for the follow-up
runs. The full upstream diff is `patches/ocsort_changes.diff`.

## Provenance and modes

- `v1.0.0` records the earlier Option A implementation. Its stale-occlusion
  and post-update staleness issues are documented in
  `IMPLEMENTATION_AUDIT.md` as historical findings.
- `v1.1.0` contains the matched-range core study. `v1.2.0` adds the broader
  full-sequence, DanceTrack, tuning and recovery evaluations. The current
  `main` branch also includes CMC-on, GMC, first-half and selective-extraction
  evidence.
- `--update_mode reliability` is a historical flag name. It computes the
  score-plus-occlusion gain; optional smoothing and pre-update staleness are
  implemented in the current patch.
- `--template_mode ema` is the default. `gallery` keeps a bounded descriptor
  bank per track and uses the maximum cosine similarity over that bank.

## Main files

| File | Responsibility |
|---|---|
| `src/trackers/integrated_ocsort_embedding/ocsort.py` | CMC ordering, Kalman prediction, feature gating, association, template updates and logs |
| `src/trackers/integrated_ocsort_embedding/reliability.py` | Score, occlusion, smoothing, staleness and α math |
| `src/trackers/integrated_ocsort_embedding/association.py` | IoU/motion/appearance association and gallery similarity |
| `src/trackers/integrated_ocsort_embedding/embedding.py` | OSNet/FastReID extraction, configurable batches and cache control |
| `src/trackers/integrated_ocsort_embedding/cmc.py` | File-backed or generated camera-motion compensation |
| `src/main.py` | CLI, dataset splits, timing, and per-frame extraction logs |
| `patches/ocsort_changes.diff` | Reproducible diff against upstream Deep-OC-SORT |

## Tracker flow

`OCSort.update` filters detections, applies CMC to tracks, predicts current
track boxes, and then computes embeddings. In selective mode a detection skips
OSNet only when it has one mutual IoU candidate above the tracker threshold
and its best IoU exceeds the next candidate by the configured margin.
Ambiguous, new and unmatched detections retain embeddings. Selective mode
requires `--grid_off --emb_cache_off`; the cache bypass ensures PDE and timing
count real feature extraction.

The score term is normalized against the 0.6 detection threshold. The current
occlusion ratio uses box geometry: a potential front box has a lower image
bottom edge and at least half the area; its intersections are unioned and
normalized by the occluded box area. The score-only gain is
`alpha = alpha_max - (alpha_max-alpha_min)*sigma`. The score-plus-occlusion
gain multiplies reliability by `(1 - occlusion)`. Staleness is sampled before
updating the matched track; temporal smoothing uses the track's stored
occlusion state.

Association keeps Deep-OC-SORT's adaptive appearance weighting for the
appearance variants. The baseline disables appearance and adaptive weighting
with `--emb_off --aw_off`. The main α study does not replace that association
logic, so attribution remains on the template-update rule.

## Logs and scripts

- `alpha_log.csv`: per-detection gain and component audit.
- `embedding_profile.csv`: video, frame, thresholded detections, extracted
  embeddings and elapsed frame time; summarized by
  `scripts/summarize_embedding_profile.py`.
- `scripts/eval_matched.py` and `scripts/eval_dance.py`: TrackEval wrappers.
  They fail if TrackEval exits nonzero or emits no combined summary.
- `scripts/build_fullcmc_metrics.py`, `scripts/build_firsthalf_metrics.py`,
  and `scripts/build_dance_recovery_metrics.py`: build committed metric tables.
- `scripts/generate_gmc_candidate.py`, `scripts/compare_gmc_prefix.py`,
  `scripts/stage_gmc_prefix.py`, and `scripts/verify_gmc.py`: generate and
  verify CMC candidates.

The audit describes the original implementation defect and its results; it
does not describe the current implementation. Current results and limitations
are summarized in `docs/RESULTS.md` and `docs/LIMITATIONS.md`.
