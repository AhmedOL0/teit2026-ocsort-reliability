# Experiment setup

## Data and split

We use the second half of the four MOT20 training sequences, reindexed to
frames `1..N/2`. The evaluated frames are:

| Sequence | Full length | Evaluated frames | Original frames |
|---|---:|---:|---|
| MOT20-01 | 429 | 214 | 000216-000429 |
| MOT20-02 | 2782 | 1390 | 001393-002782 |
| MOT20-03 | 2405 | 1202 | 001204-002405 |
| MOT20-05 | 3315 | 1657 | 001659-003315 |

Total: 4,463 frames. This is the `val_half` split from the upstream project.
The first half contains the midpoint frame (215, 1392, 1203 and 1658); the
evaluation half starts on the next frame. The two halves partition each
sequence, so no frame is skipped.

The ground truth and `seqinfo.ini` in `protocol/gt/` match this half split.
`protocol/seqmap/MOT20-train.txt` lists the four sequence names for TrackEval.

## Detector and ReID

- Detector: YOLOX-X, `bytetrack_ablation.pth.tar`, trained on CrowdHuman and
  the MOT17 half-training split. It never saw MOT20.
- ReID: OSNet-x1.0 with MSMT17 weights.
- Detector threshold: 0.6.
- ReID crop: 128 x 256.
- Appearance association weight: 0.75 for all appearance variants.

The detector and ReID checkpoints are not included in this repository.

## Variants

| Role | Flags |
|---|---|
| Baseline | `--emb_off --aw_off` |
| Fixed-rate control | `--update_mode fixed --alpha_fixed_emb 0.95 --grid_off` |
| Score-only secondary | `--update_mode score --alpha_fixed_emb 0.95 --grid_off` |
| Score + per-frame occlusion | `--update_mode reliability --alpha_min 0.85 --alpha_max 0.99 --grid_off` |

The flag name `reliability` is historical. In the executed code it implements
score plus current-frame occlusion only; temporal smoothing and track staleness
were not active. See `IMPLEMENTATION_AUDIT.md`.

The fixed-rate control is the key comparison. If the score-plus-occlusion update
does not beat it, the extra occlusion term is not adding value.

## Association setting

All three appearance variants share the same association configuration: the
base appearance weight is 0.75 (`--w_assoc_emb`, the default) and the adaptive
weighting inherited from Deep-OC-SORT stays enabled, because the appearance
runs do not pass `--aw_off` (`--aw_param` defaults to 0.5). The effective
weight therefore varies by detection-track pair. The baseline passes
`--emb_off --aw_off` and disables appearance and adaptive weighting. Among
the appearance variants, only the template update rule differs.

## Commands

Run from the root of the patched Deep-OC-SORT checkout:

```powershell
# Baseline: also builds the detector cache
python main.py --dataset mot20 --exp_name ocsort_base --emb_off --aw_off

# Fixed-rate appearance
python main.py --dataset mot20 --exp_name ocsort_fixed --update_mode fixed --alpha_fixed_emb 0.95 --grid_off --log_alpha logs\ocsort_fixed

# Score-only appearance
python main.py --dataset mot20 --exp_name ocsort_score --update_mode score --alpha_fixed_emb 0.95 --grid_off --log_alpha logs\ocsort_score

# Score + per-frame occlusion (flag name is historical)
python main.py --dataset mot20 --exp_name ocsort_reliability --update_mode reliability --alpha_min 0.85 --alpha_max 0.99 --grid_off --log_alpha logs\ocsort_reliability

# TrackEval (the script is in src/ in this repo)
python eval_ocsort_mot20.py
```

If the script is not at the root of the patched checkout, run it from `src/`
and pass `--deep-ocsort` and `--trackeval` if your folders are not siblings.

The detector cache is created by the baseline run and reused by the appearance
runs. The baseline replay from the cache is byte-identical to the original
baseline on all four sequences.

## Runtime sample

The timing runs use MOT20-01 with a warm detector cache and a cold OSNet
embedding cache. They include feature extraction for the sampled sequence, but
they are not a full end-to-end timing of the complete dataset.

## Activation log

The log stores the per-detection gain from the score and current-frame occlusion
terms. It shows whether the condition changes the gain. It does not separate
the score and occlusion contributions. The staleness helper is present in
`reliability.py`, but it is called after the track update resets
`time_since_update`, so it evaluates to 1 and does not affect the executed gain.
