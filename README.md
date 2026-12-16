# OC-SORT appearance update experiment

TEIT 2026, Group G09: Ahmed Ouarrali, Mehdi Kadiri, Harib Achraf.

This repository contains the code, protocol, evidence, and paper sources for our
course project on appearance updates for OC-SORT. We compared four variants on a
held-out half split of the MOT20 training sequences:

1. OC-SORT with appearance disabled (baseline).
2. OC-SORT with a fixed-rate appearance update.
3. OC-SORT with the score-only update inspired by Deep OC-SORT.
4. OC-SORT with a score + per-frame occlusion adaptive update.

Short result: all three appearance variants improve over the baseline, but the
score-plus-occlusion update does not beat the simpler fixed-rate and score-only
updates. We report that negative result as it is.

> **Branch `matched-range-experiment` (tag `v1.2.0`):** this branch reruns the
> comparison with matched gain ranges, union occlusion, temporal smoothing and
> pre-update staleness implemented, per-detection component logging, and
> component ablations. Results below are from this branch. The `main` branch
> preserves the earlier Option A experiment (tag `v1.0.0`) unchanged; do not
> mix numbers across the two.

## Important implementation note

The intended design also included temporal occlusion smoothing and a track
staleness factor. The executed experiment used only detection confidence and
current-frame occlusion:

- The occlusion ratio is computed independently in each frame. There is no
  temporal smoothing state.
- The code contains a staleness helper, but `time_since_update` is reset inside
  the track update before the helper runs, so `exp(-0/30) = 1` and staleness
  never affects the applied coefficient.

The reported numbers therefore correspond to the **score + per-frame occlusion**
variant, not to a three-signal reliability method. The exact code used for the
experiment is preserved at tag `v1.0.0` (commit `3231fed`). The current `main`
branch adds repository cleanup, tests and documentation corrections; it was not
used to generate the reported numbers. See `docs/IMPLEMENTATION_AUDIT.md`.

**Update on this branch:** staleness is now captured before the track update
resets the counter, each track stores a smoothed occlusion estimate, both
adaptive variants share the 0.85-0.99 range, and occlusion uses the union of
front-box intersections. The matched-range results below (tag `v1.2.0`) come
from runs on this branch; the `v1.0.0` numbers above remain the preserved
Option A record on `main`.

## Results

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| OC-SORT baseline | 53.01 | 53.12 | 64.07 | 69.58 | 1159 | 7821 |
| + fixed-rate appearance | 53.52 | 54.05 | 64.11 | 70.28 | 1086 | 7782 |
| + matched score-only update | 53.43 | 53.86 | 64.11 | 70.19 | 1084 | 7771 |
| + matched score + occlusion (union) | 53.45 | 53.89 | 64.12 | 70.11 | 1076 | 7761 |
| + full (smoothing + staleness) | 53.46 | 53.90 | 64.12 | 70.13 | 1077 | 7761 |

The evaluation is the second half of the four MOT20 training sequences
(4,463 frames), using a YOLOX-X detector checkpoint trained on CrowdHuman and
the MOT17 half-training split. It is not the official MOT20 test server. The
detector cache is shared by all four runs.

The per-detection component audit isolates the occlusion contribution:
occlusion is nonzero on 77.1% of matched detections and changes the
coefficient by more than 0.01 on 59.8% (mean change 0.019). The negative
result is therefore not caused by an inert threshold. Ablations (summed
estimate, smoothing/staleness alone, occlusion only, aw-off control, and
appearance in the recovery round) are in `docs/RESULTS.md`. Broader
evaluations: on full MOT20 sequences the ordering mirrors the half split
(fixed best IDF1 69.08); on DanceTrack val (25,508 frames) the same matched
comparison favors occlusion (+0.84 HOTA over score-only, full best at
54.68/55.16). Validation tuning on first halves did not transfer to the
held-out half (tuned 53.38 HOTA vs 53.45 untuned).

## Repository layout

| Path | What it contains |
|---|---|
| `src/` | Modified OC-SORT source files, kept as a readable snapshot |
| `patches/ocsort_changes.diff` | Diff against the upstream Deep-OC-SORT commit |
| `scripts/` | Scripts used to collect evidence, summarize activation and make figures |
| `protocol/` | Half-split ground truth, `seqinfo.ini` files and TrackEval seqmap |
| `evidence/` | Compact CSVs and hashes for the reported results |
| `results/logs/` | Run logs, activation logs and timing logs |
| `results/figures/` | Results figure used in the paper |
| `paper/` | Corrected article, 4-page extended abstract, 3-page report and 1-page abstract (PDF + LaTeX) |
| `docs/` | Experiment notes, protocol, code guide, audit note and limitations |
| `tests/` | Small tests for the update math and evidence consistency |
| `.github/workflows/tests.yml` | Runs the tests on every push |

We did not include the raw tracker output files (about 103 MB) in the git tree.
They are available as a release asset:
https://github.com/AhmedOL0/teit2026-ocsort-reliability/releases/tag/v1.0.0

## Reading the code

The project is a patch on public Deep-OC-SORT at commit
`6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`. It is not a standalone package.

Start with `docs/CODE_GUIDE.md`. The main changes are in:

- `src/trackers/integrated_ocsort_embedding/ocsort.py`: update modes, occlusion
  ratio, score-plus-occlusion weight and activation logging.
- `src/main.py`: command-line flags and per-sequence logging.
- `patches/ocsort_changes.diff`: diff against upstream.

The executed rule is:

```text
sigma_t = clamp((s_t - 0.6) / (1 - 0.6), 0, 1)
a_t     = union occlusion in the current frame (per-track smoothed if enabled)
r_t     = sigma_t * (1 - a_smooth) * exp(-u_t / 30)   # u_t captured pre-update if enabled
alpha_t = alpha_max - (alpha_max - alpha_min) * r_t
```

The fixed control uses `alpha = 0.95`. The matched score-only control uses
the same limits with `r_t = sigma_t` (`alpha = 0.99 - 0.14 * sigma_t`). The
flag name `reliability` and the helper file `reliability.py` are historical
names.

## Reproducing the runs

1. Clone Deep-OC-SORT and check out commit
   `6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`.
2. Apply `patches/ocsort_changes.diff` from the repository root.
3. Place the detector and ReID checkpoints listed in
   `docs/SOURCE_AND_LICENSE.md` in the expected locations.
4. Run the commands in `docs/EXPERIMENT.md`.
5. Run `eval_ocsort_mot20.py` (included in `src/`) to copy outputs and call
   TrackEval.

The checkpoints, MOT20 images and upstream third-party folders are not included.
For the full metric check, download `ocsort_raw_outputs.zip` from the release
page and follow `docs/PROTOCOL.md`.

## Tests

The tests only need NumPy and pytest:

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

They check the update math, that the evidence files match the values in the
README, and (when torch/cv2 are available) the applied coefficient inside the
real tracker update, including pre-update staleness capture and smoothing.
Integration tests skip cleanly without torch/cv2. GitHub Actions runs the
same tests on every push.

## Honest notes

- The evaluation has four sequences and one run per variant. We do not claim
  statistical significance.
- The adaptive variants share the matched range 0.85-0.99 (hand-set, not tuned);
  the smoothing factor (0.5) is also hand-set.
- The component log isolates the occlusion contribution directly
  (mean `|delta alpha|` 0.019 on matched detections).
- The timing numbers use warm detector and embedding caches and exclude forward
  passes, so they are partial measurements, not a full end-to-end benchmark.
- On `main`/`v1.0.0`, temporal smoothing and staleness were inactive; on this
  branch both are implemented and ablated (neutral here). Appearance is used
  only in the first association round, not the recovery round.

More detail is in `docs/LIMITATIONS.md` and `docs/IMPLEMENTATION_AUDIT.md`.

## Paper and license

The corrected Assignment 4 article is
`paper/TEIT2026_A04_OCSORT_Article.pdf`, with LaTeX source in the same folder.
On this branch it reports the matched-range experiment (tag `v1.2.0`); the
Option A version from `main` is archived under `paper/archive_option_a/`
together with the earlier abstracts and report. Original submitted
versions are preserved outside this repository as project history.

The upstream Deep-OC-SORT code is MIT licensed. See `LICENSE.md` and
`NOTICE.md`. Our changes are provided for course review.
