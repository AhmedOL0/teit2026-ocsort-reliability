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
- Completed the available first-half gain-range and smoothing search. The
  highest-scoring setting did not transfer to the second-half evaluation, so
  the search remains exploratory and the primary hand-set range is unchanged.
- Re-evaluated the preserved primary score-only and score-plus-occlusion MOT20
  outputs with TrackEval. The combined metrics reproduce the committed table.
  Full-precision per-sequence values, paired deltas, a four-sequence bootstrap
  summary and raw-output hashes are now committed. This adds a sequence-level
  view, not run-to-run uncertainty.

## Remaining research gaps

### 1. Association-level audit

For each pair of matched configurations, record assignments that changed,
then classify whether each change corrected or introduced an identity error.
Stratify by measured box overlap and detection score. This would test the
mechanism linking a changed template coefficient to tracking outcomes. Current
alpha logs contain the detection index and coefficient, but not the assigned
track ID. A post-hoc comparison of result boxes cannot reliably recover the
association decision. Instrumentation and a rerun from the original matched
cache are needed before reporting correction or error counts.

### 2. Independent evaluation and run variation

The local MOT20 and DanceTrack evaluations and their paired sequence analyses
are complete for the supplied assets. MOT20 covers four training sequences;
DanceTrack uses a separate detector and ReID model on validation sequences.
Neither supplies an independent official test result. Repeated tracker runs
are also absent. Independent benchmark sequences and repeated seeds are still
needed to assess transfer and run-to-run variation.

### 3. Matched external baseline

The local ByteTrack trial was discarded because its detector-cache contents do
not match the canonical study cache. A valid direct comparison requires
rerunning the baseline and both study variants from one identical detector
cache, with the same split and TrackEval setup.

### 4. Artifact availability

The repository now records hashes for the primary tracker output files and
provides scripts for the sequence analyses. Raw sequences, checkpoints,
detector/ReID caches and full logs remain external or release assets. A clean
clone therefore needs those assets to regenerate the experiments; the compact
metrics and analysis outputs are committed evidence, not a replacement for
the data and models.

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
study cache. The canonical array hashes differed as well: the available cache
was `7c63155acac3e8e8fc81f77786af423abc5cf43434d80439d6a7ea199348899d`,
versus `25783692d4690f24f68097bdbc80fd005eb4faf21df92ee8223a1a8e4ed4b18e`
recorded for the study. Results from that different cache would not be a
paired tracker comparison, so they were discarded. A future comparison must
regenerate the OC-SORT and ByteTrack rows from one detector cache and one split
protocol.

The current benchmarks still provide only four MOT20 training sequences and
one run per configuration. DanceTrack adds 25 validation sequences, but its
detector and ReID model differ from the MOT20 setup. Stronger journal evidence
requires a genuinely independent test protocol, repeated or stochastic-run
variation where applicable, and comparisons with current trackers under
matched detector and data settings. The bootstrap tables are analyses of
existing outputs, not new tracker runs or substitutes for those experiments.
