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
- Extended the paired DanceTrack sequence bootstrap from HOTA and IDF1 to all
  six reported metrics. Added leave-one-sequence-out ranges for each macro
  mean and a paper table that distinguishes sequence variation from
  run-to-run uncertainty. The intervals include zero for all six metrics.
- Ran an exploratory sequence-level moderator check using ground-truth
  overlap exposure. The HOTA-difference association was negative
  ($\rho=-0.316$; bootstrap interval [-0.661, 0.133]; permutation $p=0.123$),
  so the current evidence does not support larger gains in more-overlapped
  sequences. This proxy is not the tracker input and is not causal evidence.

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

## Current execution constraints

The workstation has MOT20 and DanceTrack images, detector/ReID checkpoints,
and caches in an adjacent Deep-OC-SORT checkout, but these files are not part
of this repository. They support local reruns when mounted or copied into the
expected paths; they are not reproducible from a clean clone without separate
asset setup. MOT17 images are also present locally, but the available detector
was trained on MOT17, so that split is not an independent held-out evaluation.

A local ByteTrack comparison was also excluded from the evidence. The cache
available in the adjacent checkout had SHA-256
`70e614193414f5c740de19e8abd88efe84f844f9f53e19c574b97abb47a3b49a`, whereas
`evidence/checksums.txt` records
`a7fe24b81dc4ea5a1d727f2456624be549fcbdcda7b01f24d753446095214671` for the
study cache. Results from that different cache would not be a paired tracker
comparison, so they were discarded. A future comparison must regenerate the
OC-SORT and ByteTrack rows from one detector cache and one split protocol.

The current benchmarks still provide only four MOT20 training sequences and
one run per configuration. DanceTrack adds 25 validation sequences, but its
detector and ReID model differ from the MOT20 setup. Stronger journal evidence
requires a genuinely independent test protocol, repeated or stochastic-run
variation where applicable, and comparisons with current trackers under
matched detector and data settings. The new bootstrap table is an analysis of
existing outputs, not a new tracker run or a substitute for those experiments.
