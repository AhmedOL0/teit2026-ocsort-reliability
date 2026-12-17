# Limitations

We list these because they affect how far the conclusion can be pushed.
This branch fixes the implementation defects of the earlier main-branch
experiment (tag `v1.0.0`); the bullets below describe this branch.

- **Small evaluation set.** Four sequences and one run per variant. We do not
  claim statistical significance.
- **Hand-set parameters.** The matched gain range (0.85-0.99), smoothing
  factor (0.5) and score normalisation were hand-set for the primary study.
  We did a first-half α check: the 0.90 minimum was only 0.01 HOTA above
  0.85 and did not transfer to the held-out second half.
- **Geometric occlusion proxy.** The union estimate still decides front/back
  order from box geometry alone (lower bottom edge, at least half the area).
  It does not use depth, segmentation or camera motion, and a lower bottom
  edge is only a rough depth cue for pedestrians.
- **Primary recovery scope.** The main matched-range comparison uses appearance
  in first-stage association. Follow-up runs added appearance in the recovery
  round on full MOT20 and DanceTrack; those results are close to the
  non-recovery variants and use separate evaluation configurations.
- **Baseline association difference.** The baseline disables appearance and
  adaptive association weighting, so baseline comparisons bundle association
  effects with update effects. The aw-off control (Control A) quantifies the
  adaptive-weighting part for the fixed template.
- **CMC protocols differ by study.** The earlier broad full-MOT20 table used
  CMC off. A corrected full-sequence rerun with SIFT CMC is now reported
  separately, and the first-half gallery/α/GMC comparisons use full SIFT
  affines. ORB and downscaled-sparse candidates were checked against SIFT on
  one split; they are not established replacements.
- **Partial timing.** The original FPS table uses warm detector and embedding
  caches and compares tracker-side overhead. The selective-extraction timing
  disabled the embedding cache and included OSNet extraction, but kept
  detector and SIFT CMC caches warm and excluded the first 100 frames of each
  sequence. Neither is a cold end-to-end deployment measurement.
- **Held-out split, not test server.** The detector is trained on CrowdHuman
  and the MOT17 half-training split, not MOT20. The evaluation is the second
  half of the MOT20 training sequences, not the official test server.
- **Single checkpoint.** One detector checkpoint and one ReID model were used.
- **Exploratory boundary-consistency measure.** The overlap-event indicator
  compares tracker IDs matched within five frames before and after a GT box
  overlap event. It does not measure uninterrupted identity preservation
  within the event and is not a standard benchmark metric.

The main result we do trust is narrow: under matched ranges, appearance
helps OC-SORT on this split, but adding the current-frame occlusion signal
to the score-based update does not provide a consistent gain, and smoothing
plus staleness are likewise neutral here. The first-half α check shows only a
tiny validation difference, while the selective-extraction and GMC results are
engineering ablations on one split. We do not claim these rankings generalize
without repeated seeds and additional datasets.
