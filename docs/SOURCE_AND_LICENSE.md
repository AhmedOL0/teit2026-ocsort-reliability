# Source, checkpoints and license

## Upstream project

- Repository: Deep-OC-SORT,
  `https://github.com/GerardMaggiolino/Deep-OC-SORT`
- Commit used: `6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`
- License: MIT (see `LICENSE.md`)

The upstream repository also contains `external/YOLOX`, `external/fast_reid`,
`external/deep-person-reid` and `external/TrackEval`. Those third-party folders
are not copied here. `src/` contains the modified first-party files and the
detector/embedding adapters needed to read the patch.

## What we changed

| File | Change |
|---|---|
| `main.py` | Added `--update_mode {fixed,score,reliability}`, `--alpha_min`, `--alpha_max`, `--log_alpha` and `--max_frames`; resets the tracker between sequences and writes logs |
| `trackers/integrated_ocsort_embedding/ocsort.py` | Added the score-plus-occlusion gain, fixed and score modes, current-frame occlusion ratio, activation log and `dump_alpha_log` |
| `trackers/integrated_ocsort_embedding/reliability.py` | Helper module for the score, occlusion, gain and historical staleness math |
| `trackers/integrated_ocsort_embedding/embedding.py` | Lazy FastReID import, OSNet-x1.0 MSMT17 checkpoint loading, embedding batch size reduced to 128 |
| `eval_ocsort_mot20.py` | Copies tracker outputs into TrackEval and writes the evaluation logs |

The `reliability` mode flag and helper filename are historical. The executed
rule used detection score and current-frame occlusion only. See
`IMPLEMENTATION_AUDIT.md`.

## Checkpoints

These files are not included in the repository. Hashes are SHA-256.

| Item | SHA-256 |
|---|---|
| `bytetrack_ablation.pth.tar` (YOLOX-X detector used here) | `26CB8D2808664E5068A4C812D53BECBC948B47FD6EACF2B45DB049AB40C48B1A` |
| `osnet_x1_0_msmt17.pth` (ReID) | `48DF972F72887B95CF3B43B3A07C3A7D2398381AEA0F9CAE64A7EF11D512B727` |
| `bytetrack_x_mot20.pth.tar` (in-sample checkpoint, not used) | `021D7BC47FE20AE690007454CD2192DF6237C2F4446AE92737A79523DE89DE64` |

## Environment

- Python 3.11
- PyTorch 2.14.1, CUDA 12.6
- RTX 4060 Laptop GPU, 8 GB
- torchreid, OpenCV, pycocotools, filterpy, SciPy

## Credits

The base tracker and the upstream files are the work of the Deep-OC-SORT
authors. Our changes are the appearance-update variants, the activation audit
and the evaluation on the MOT20 half split.
