# Limitations

We list these because they affect how far the conclusion can be pushed.
This branch fixes the implementation defects of the earlier main-branch
experiment (tag `v1.0.0`); the bullets below describe this branch.

- **Small evaluation set.** Four sequences and one run per variant. We do not
  claim statistical significance.
- **Hand-set parameters.** The matched gain range (0.85-0.99), smoothing
  factor (0.5) and score normalisation were not tuned on a validation split.
  A tuned system might behave differently.
- **Geometric occlusion proxy.** The union estimate still decides front/back
  order from box geometry alone (lower bottom edge, at least half the area).
  It does not use depth, segmentation or camera motion, and a lower bottom
  edge is only a rough depth cue for pedestrians.
- **First-stage association only.** Appearance is used in the first
  association round. The observation-centric recovery round matches by IoU
  alone, so recovery after long occlusions is not directly tested.
- **Baseline association difference.** The baseline disables appearance and
  adaptive association weighting, so baseline comparisons bundle association
  effects with update effects. The aw-off control (Control A) quantifies the
  adaptive-weighting part for the fixed template.
- **CMC off on full/validation runs.** Precomputed GMC affines cover only
  val-half reindexed frames, so full-sequence and first-half runs disable
  CMC. All variants within a split share this; the half-split main
  experiment uses CMC affines.
- **Partial timing.** FPS values use warm detector and embedding caches,
  identical for every run, and exclude forward passes. They compare
  tracker-side overhead under cached inputs, not deployment cost.
- **Held-out split, not test server.** The detector is trained on CrowdHuman
  and the MOT17 half-training split, not MOT20. The evaluation is the second
  half of the MOT20 training sequences, not the official test server.
- **Single checkpoint.** One detector checkpoint and one ReID model were used.
- **Exploratory recovery measure.** The overlap-event recovery rate is a
  custom proxy (GT box overlap events, identity before/after within five
  frames), not a standard benchmark metric.

The main result we do trust is narrow: under matched ranges, appearance
helps OC-SORT on this split, but adding the current-frame occlusion signal
to the score-based update does not provide a consistent gain, and smoothing
plus staleness are likewise neutral here. Whether appearance in the recovery
stage or tuned parameters would change that remains open.
