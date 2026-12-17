# Research-development plan

This branch explores the larger revisions needed for a journal submission.
The current paper remains a small controlled study; the work below is a plan,
not evidence that those revisions or experiments have been completed.

## What the current evidence supports

- The primary matched comparison covers four MOT20 training sequences and one
  run per configuration.
- The occlusion term changes the update coefficient, but the MOT20 tracking
  metrics show no consistent advantage over score-only updating.
- DanceTrack results use a separate detector and ReID model. Their sequence
  bootstrap describes variation across 25 validation sequences, not variation
  across repeated runs.
- The no-appearance baseline also disables adaptive association weighting.
  Control A helps measure that confound for the fixed-template condition.

These results support a controlled comparison of the geometric signal. They do
not establish that the method improves tracking in general.

## Work completed on this branch

- Added recent studies on reliability-based template updating, dual-template
  tracking, occlusion-aware embedding updates and occlusion-aware association
  to the related-work discussion.
- Narrowed the contribution statement to the matched-range test of box overlap
  as an additional signal in a confidence-based EMA.
- Kept the new literature comparisons distinct from direct baselines: these
  methods use different trackers, datasets or association changes.

## Proposed experiments

### 1. Matched implementation comparison

Compare the score-only and score-plus-occlusion updates under identical
detections, feature vectors, association settings and gain bounds. Add the
original Deep-OC-SORT update as a clearly named reference, and retain the
fixed-rate and no-appearance controls. Report every configuration, including
negative results.

### 2. Sensitivity on validation data

Vary the geometric area threshold, gain bounds, score floor and smoothing
setting on validation sequences only. Freeze the selected settings before
evaluating on held-out sequences. Treat any searched values as exploratory
until confirmed on an untouched evaluation split.

### 3. Association-level audit

For each pair of matched configurations, record assignments that changed,
then classify whether each change corrected or introduced an identity error.
Stratify by measured box overlap and detection score. This would test the
mechanism linking a changed template coefficient to tracking outcomes.

### 4. Broader evaluation and uncertainty

Evaluate on additional sequences with the same tracker and protocol where
possible. Report paired per-sequence differences and uncertainty with the
sequence as the sampling unit. If the implementation or feature extraction is
stochastic, repeat runs to estimate run-to-run variation as a separate source
of uncertainty. Do not treat repeated frames as independent samples.

### 5. Artifact release

Preserve exact configurations, per-sequence outputs, checkpoints and cache
hashes, evaluation commands and generated tables. Distinguish results that can
be regenerated from the committed evidence from runs that still require
external data or model files.

## Current execution blockers

The MOT20 training images and detector/ReID checkpoints are external and are
not present at the repository's default paths in this checkout. The broader
experiments therefore need those files and a configured upstream tracker
environment before they can run. No new benchmark result is claimed here.
