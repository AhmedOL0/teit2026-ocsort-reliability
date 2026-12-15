# Limitations

We list these because they affect how far the conclusion can be pushed.

- **Small evaluation set.** Four sequences and one run per variant. We do not
  claim statistical significance.
- **Unmatched gain ranges.** Fixed uses 0.95, score-only uses 0.95-1.00, and
  reliability uses 0.85-0.99. The reliability branch therefore has a wider and
  lower range. A matched-range comparison would be needed to attribute a
  difference to occlusion or staleness rather than to the range.
- **No component ablation.** We did not run separate occlusion-only and
  staleness-only variants. The reliability rule is only tested as a whole.
- **Activation log scope.** The log records the score-and-occlusion gain before
  the per-track staleness factor. It shows that the condition fires, not what
  final coefficient each track received.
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
but the reliability update does not provide a consistent gain over the simpler
appearance updates.
