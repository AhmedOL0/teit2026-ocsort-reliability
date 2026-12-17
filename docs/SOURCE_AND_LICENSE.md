# Source, checkpoints and license

## Upstream project

- Repository: Deep-OC-SORT, `https://github.com/GerardMaggiolino/Deep-OC-SORT`
- Commit used: `6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`
- License: MIT (see `LICENSE.md`)

The upstream repository also contains `external/YOLOX`, `external/fast_reid`,
`external/deep-person-reid` and `external/TrackEval`. Those third-party folders
are not copied here. `src/` contains the modified first-party files and the
detector/embedding adapters needed to read the patch.

## What we changed

| File | Change |
|---|---|
| `main.py` | Update modes and gain settings, per-sequence resets, selective-embedding controls and logs |
| `trackers/integrated_ocsort_embedding/ocsort.py` | Score/occlusion gains, smoothing, staleness capture, gallery templates and alpha audit |
| `trackers/integrated_ocsort_embedding/reliability.py` | Helpers for score, occlusion, gain and staleness |
| `trackers/integrated_ocsort_embedding/embedding.py` | Lazy FastReID import, OSNet checkpoint loading, configurable batch size and extraction profiling |
| `trackers/integrated_ocsort_embedding/association.py` | Selective embedding extraction and gallery-template matching |
| `trackers/integrated_ocsort_embedding/cmc.py` | SIFT, ORB and downscaled sparse-flow GMC paths and cache controls |
| `eval_ocsort_mot20.py` | Copies tracker outputs into TrackEval and writes evaluation logs |

The `reliability` mode flag and helper filename are historical. The original
`v1.0.0` run used detection score and current-frame occlusion only; the current
matched-range source captures staleness before update and supports smoothed
occlusion. Primary and follow-up configurations are distinguished in
`RESULTS.md` and `PROTOCOL.md`.

## Checkpoints

These files are not included in the repository. Hashes are SHA-256.

| Item | SHA-256 |
|---|---|
| `bytetrack_ablation.pth.tar` (YOLOX-X detector used here) | `26CB8D2808664E5068A4C812D53BECBC948B47FD6EACF2B45DB049AB40C48B1A` |
| `osnet_x1_0_msmt17.pth` (ReID) | `48DF972F72887B95CF3B43B3A07C3A7D2398381AEA0F9CAE64A7EF11D512B727` |
| `bytetrack_dance_model.pth.tar` (DanceTrack YOLOX detector) | `B8D1AFBA08F801F3FE2CB122FAF3FC9AF6C7856405A0DA94CF91CDD5EB9B3321` |
| `dance_sbs_S50.pth` (DanceTrack FastReID SBS-S50) | `004BEB12F0DD9DCF355BC57F5B8CC66B6904FC6D5599FB41EE9403C4C659AB29` |
| `bytetrack_x_mot20.pth.tar` (in-sample checkpoint, not used) | `021D7BC47FE20AE690007454CD2192DF6237C2F4446AE92737A79523DE89DE64` |

## Environment

- Python 3.11
- PyTorch 2.14.1, CUDA 12.6
- RTX 4060 Laptop GPU, 8 GB
- torchreid, OpenCV, pycocotools, filterpy, SciPy

## Credits

The base tracker and upstream files are the work of the Deep-OC-SORT authors.
Our changes include appearance-update variants, activation audit, GMC checks,
selective embedding extraction, gallery ablation, and evaluations on MOT20
half/full splits and DanceTrack validation.
