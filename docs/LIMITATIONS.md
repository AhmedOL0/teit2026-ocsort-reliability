# Limitations

We list these because they affect how far the conclusion can be pushed.

- **Executed variant.** The intended method included temporal occlusion
  smoothing and track staleness. The executed code used current-frame occlusion
  only. The staleness factor evaluated to 1 because `time_since_update` was
  reset before the coefficient was calculated. See `IMPLEMENTATION_AUDIT.md`.
- **Small evaluation set.** Four sequences and one run per variant. We do not
  claim statistical significance.
- **Unmatched gain ranges.** Fixed uses 0.95, score-only uses 0.95-1.00, and
  score+occlusion uses 0.85-0.99. The score-plus-occlusion branch therefore has a
  wider and lower range. A matched-range comparison would be needed to attribute
  a difference to occlusion rather than to the range.
- **No component ablation.** We did not run an occlusion-only variant. The
  score-plus-occlusion rule is only tested as a whole.
- **Activation log scope.** The log records the per-detection score-and-occlusion
  gain. It shows that the condition fires, not the separate contribution of
  occlusion.
- **Partial timing.** FPS numbers come from a MOT20-01 sample, not a full
  end-to-end run on all sequences.
- **Held-out split, not test server.** The detector is trained on CrowdHuman
  and the MOT17 half-training split, not MOT20. The evaluation is the second
  half of the MOT20 training sequences, not the official test server.
- **Hand-set parameters.** The gain range and occlusion threshold were set by
  hand and not tuned on a validation split.
- **2D occlusion estimate.** The occlusion ratio uses box geometry only. It
  does not use depth, segmentation or camera motion.
- **Single checkpoint.** One detector checkpoint and one ReID model were used.

The main result we do trust is narrow: appearance helps OC-SORT on this split,
but adding current-frame occlusion to the score-only update does not provide a
consistent gain. We do not conclude that temporal smoothing or staleness are
ineffective; they were not tested.
