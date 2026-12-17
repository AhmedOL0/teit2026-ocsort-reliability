# Evaluation protocol

We evaluated the second half of the four MOT20 training sequences. The data is
reindexed to frames `1..N/2` so it can be passed to TrackEval with a matching
half-length ground truth.

- `protocol/gt/<sequence>/gt.txt`: ground truth for the evaluated frames.
- `protocol/gt/<sequence>/seqinfo.ini`: sets `seqLength` to 214, 1390, 1202 or
  1657, not the full sequence length.
- `protocol/seqmap/MOT20-train.txt`: TrackEval seqmap with the four sequence
  names.

The tracker writes frame IDs `1..N/2`. For example, MOT20-01 original frame
000216 becomes frame 1 and original frame 000429 becomes frame 214.

## TrackEval command

The evaluation was run from the TrackEval directory with the half-split GT
mounted under the MOT20 train benchmark folder:

```powershell
python scripts/run_mot_challenge.py `
  --BENCHMARK MOT20 `
  --SPLIT_TO_EVAL train `
  --TRACKERS_TO_EVAL OCSORT `
  --METRICS HOTA CLEAR Identity `
  --USE_PARALLEL False `
  --NUM_PARALLEL_CORES 1 `
  --TRACKERS_FOLDER <tracker outputs folder> `
  --GT_FOLDER <half-split GT folder>
```

The historical `v1.0.0` release contains raw outputs for the earlier
unmatched-range experiment. Matched-range outputs and component logs are
distributed with `v1.1.0`; `v1.2.0` contains supplementary full-sequence,
DanceTrack, tuning and recovery outputs. The compact summary tables for this
branch are in `docs/RESULTS.md` and `evidence/`.

## Split boundary

The upstream `val_half` split puts the midpoint frame in the first half:
215, 1392, 1203 and 1658 for the four sequences. The evaluation half starts on
the next frame. No frame is missing; the two halves cover the full sequence.

## What is not claimed

These numbers are not comparable to the official MOT20 test leaderboard. The
detector was trained on MOT17, and the evaluation is a half split of the
training sequences, not the hidden test set.

## Follow-up evaluation protocols

The commit after the core matched-range release adds supplementary runs. They
do not replace or pool with the second-half primary table above.

- **First-half validation:** evaluates 4,468 frames (the first half of each
  sequence, including the midpoint frame). It uses the matching first-half GT
  and full-sequence SIFT GMC files, which are staged by sequence name and
  restored after each run. TrackEval results are captured in
  `evidence/firsthalf_metrics.csv`.
- **Full MOT20 with CMC:** evaluates all 8,931 frames across the four sequences
  with cached SIFT affines. This is the corrected CMC-on counterpart to the
  earlier CMC-off full-sequence table. Metrics are in
  `evidence/fullcmc_metrics.csv`.
- **GMC candidates:** ORB and downscaled sparse-flow prefixes are compared to
  the SIFT rows and passed through `scripts/verify_gmc.py`. One fixed-rate
  first-half tracker run is evaluated for each candidate against the SIFT
  baseline. Affine differences are in
  `evidence/gmc_candidate_affine_deviation.csv`.
- **Selective extraction:** uses the first-half split, disables only the
  embedding cache, and keeps detector/SIFT CMC caches warm. PDE counts the
  percentage of thresholded detections whose OSNet embeddings were computed.
  Warm FPS excludes frames 1–100 of every sequence. Per-frame records are in
  `evidence/embedding_profile_full.csv` and
  `evidence/embedding_profile_selective.csv`.
- **DanceTrack recovery appearance:** evaluates all 25 validation sequences
  with the DanceTrack detector and matching cached 2,048-D embeddings, using
  `--grid_off --recovery_emb`. Combined and per-sequence metrics are in
  `evidence/dance_recovery_appearance.csv`.

The follow-up values are single-run validation/engineering results. They are
reported separately because their split, CMC or recovery configuration differs
from the primary matched-range comparison. Selective-extraction FPS is not a cold, full end-to-end timing of the complete dataset.
