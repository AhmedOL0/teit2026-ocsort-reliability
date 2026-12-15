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

## Results

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| OC-SORT baseline | 53.01 | 53.12 | 64.07 | 69.58 | 1159 | 7821 |
| + fixed-rate appearance | 53.52 | 54.05 | 64.11 | 70.28 | 1086 | 7782 |
| + score-only update (Deep OC-SORT-inspired) | 53.57 | 54.15 | 64.11 | 70.22 | 1074 | 7764 |
| + score + per-frame occlusion | 53.44 | 53.86 | 64.11 | 70.10 | 1089 | 7772 |

The evaluation is the second half of the four MOT20 training sequences
(4,463 frames), using a YOLOX-X detector checkpoint trained on CrowdHuman and
the MOT17 half-training split. It is not the official MOT20 test server. The
detector cache is shared by all four runs.

The activation audit shows the score-plus-occlusion condition was active: its
logged gain differs from the fixed gain on 99.82% of detections. The negative
result is therefore not caused by an inert threshold.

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
r_t     = sigma_t * (1 - a_t)          # a_t is current-frame occlusion
alpha_t = alpha_max - (alpha_max - alpha_min) * r_t
```

The fixed control uses `alpha = 0.95`. The score-only control uses
`alpha_t = 0.95 + 0.05 * (1 - sigma_t)`. The flag name `reliability` and the
helper file `reliability.py` are historical names; the executed variant uses
score and current-frame occlusion only.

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

They check the update math and that the activation and per-sequence evidence
files match the values in the README. The helper tests do not prove that the
tracker calls the helpers in the intended order; the staleness issue described
above is an example. GitHub Actions runs the same tests on every push.

## Honest notes

- The evaluation has four sequences and one run per variant. We do not claim
  statistical significance.
- The gain ranges are not matched: fixed uses 0.95, score-only uses 0.95-1.00,
  and score+occlusion uses 0.85-0.99.
- The activation log stores the per-detection score-and-occlusion gain. It shows
  that the condition was exercised, not what fraction of the gain comes from
  occlusion alone.
- The timing numbers are a partial MOT20-01 sample, not a full end-to-end
  benchmark.
- We do not claim that temporal smoothing, track staleness, or the full intended
  three-signal reliability method was evaluated.

More detail is in `docs/LIMITATIONS.md` and `docs/IMPLEMENTATION_AUDIT.md`.

## Paper and license

The corrected Assignment 4 article is
`paper/TEIT2026_A04_OCSORT_Article.pdf`, with LaTeX source in the same folder.
The earlier results report and abstracts are also there. Original submitted
versions are preserved outside this repository as project history.

The upstream Deep-OC-SORT code is MIT licensed. See `LICENSE.md` and
`NOTICE.md`. Our changes are provided for course review.
