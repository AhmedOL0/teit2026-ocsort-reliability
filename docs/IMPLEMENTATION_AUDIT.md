# Implementation audit note

This note records a discrepancy found after the experiment was run. The
reported numbers were not changed.

## What the intended method described

The intended adaptive variant had three signals: detection confidence,
temporally smoothed box occlusion and track staleness.

## What the executed code actually did

1. **Temporal occlusion smoothing was absent.** `ocsort.py` called
   `_occlusion_ratio(dets)` and used the current-frame ratio directly. No
   previous-frame occlusion state was stored.
2. **The staleness factor had no effect.** In `OCSort.update`, each matched
   track was updated with `self.trackers[m[1]].update(...)` before
   `_alpha_for_match` was called. `KalmanBoxTracker.update` resets
   `time_since_update` to 0, so `exp(-0 / 30)` evaluated to 1. The recovery loop
   had the same order.

The executed fourth variant was therefore:

```text
sigma_t = clamp((s_t - 0.6) / 0.4, 0, 1)
r_t     = sigma_t * (1 - a_t)
alpha_t = alpha_max - (alpha_max - alpha_min) * r_t
```

where `a_t` is the current-frame occlusion ratio.

## What the experiment supports

- Appearance template updating improves over the evaluated baseline.
- Fixed-rate updating has the best IDF1.
- Score-only has the best HOTA and AssA and the fewest identity switches.
- Adding current-frame occlusion to the score-only rule does not improve HOTA
  or IDF1 consistently.
- The experiment does not test temporal occlusion smoothing, track staleness,
  or the complete three-signal reliability method.

## Provenance

- Tag `v1.0.0` (commit `3231fed`) preserves the source snapshot associated with
  the reported results and the release asset `ocsort_raw_outputs.zip`.
- Commit `6dfe90f` on `main` is a behavior-preserving cleanup and test pass
  added after the audit. It was not used to generate the reported numbers.
- The `--update_mode reliability` flag and the `reliability.py` filename are
  historical names. They should not be read as a claim that all three signals
  were active.

## Follow-up implementation and evaluation

The matched-range implementation corrected the update order: it captures
`time_since_update` before the track update, keeps per-track temporal
occlusion state and logs the applied coefficient for matched tracks. The
matched-range results and follow-up ablations are separate from the historical
`v1.0.0` measurements above. See `docs/RESULTS.md` and the current source
snapshot under `src/`.
