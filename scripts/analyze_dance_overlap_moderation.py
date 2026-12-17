"""Test whether DanceTrack sequence overlap exposure tracks HOTA change.

This post-hoc moderator analysis uses ground-truth boxes to estimate overlap
exposure, then relates that sequence-level proxy to score+occlusion minus
score-only HOTA. It does not estimate actual visibility or the detector-box
occlusion values used by the tracker.

Example:
    python scripts/analyze_dance_overlap_moderation.py \
        --gt-json data/dancetrack/annotations/val.json
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261217
REPLICATES = 50_000
OVERLAP_IOU = 0.25


def overlap_counts(gt_json, threshold=OVERLAP_IOU):
    """Return sequence -> (overlapping person-frames, all person-frames)."""
    data = json.loads(gt_json.read_text(encoding="utf-8"))
    videos = {video["id"]: video["file_name"] for video in data["videos"]}
    images = {image["id"]: image for image in data["images"]}
    by_frame = defaultdict(list)
    for ann in data["annotations"]:
        if ann.get("iscrowd", 0):
            continue
        image = images[ann["image_id"]]
        by_frame[(image["video_id"], image["frame_id"])].append(ann["bbox"])

    counts = {name: [0, 0] for name in videos.values()}
    for (video_id, _frame_id), boxes in by_frame.items():
        boxes = np.asarray(boxes, dtype=np.float64)
        counts[videos[video_id]][1] += len(boxes)
        if len(boxes) < 2:
            continue
        x1, y1, width, height = boxes.T
        x2, y2 = x1 + width, y1 + height
        intersection = (
            np.maximum(0.0, np.minimum(x2[:, None], x2[None, :])
                       - np.maximum(x1[:, None], x1[None, :]))
            * np.maximum(0.0, np.minimum(y2[:, None], y2[None, :])
                         - np.maximum(y1[:, None], y1[None, :]))
        )
        area = width * height
        union = area[:, None] + area[None, :] - intersection
        iou = np.divide(
            intersection, union, out=np.zeros_like(intersection), where=union > 0
        )
        np.fill_diagonal(iou, 0.0)
        counts[videos[video_id]][0] += int((iou.max(axis=1) >= threshold).sum())
    return counts


def spearman(x, y):
    """Spearman correlation from average ranks; return NaN for constant input."""
    x_rank = rankdata(x)
    y_rank = rankdata(y)
    if np.ptp(x_rank) == 0 or np.ptp(y_rank) == 0:
        return np.nan
    return float(np.corrcoef(x_rank, y_rank)[0, 1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gt-json", type=Path, required=True,
                        help="DanceTrack validation COCO annotations")
    parser.add_argument("--deltas", type=Path,
                        default=ROOT / "evidence" / "dance_sequence_deltas.csv")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "evidence" / "dance_overlap_moderation.csv")
    parser.add_argument("--sequence-out", type=Path,
                        default=ROOT / "evidence" / "dance_overlap_exposure.csv")
    args = parser.parse_args()

    counts = overlap_counts(args.gt_json)
    with args.deltas.open(newline="", encoding="utf-8") as stream:
        deltas = {row["seq"]: row for row in csv.DictReader(stream)}
    if set(counts) != set(deltas):
        missing_metrics = sorted(set(counts) - set(deltas))
        missing_gt = sorted(set(deltas) - set(counts))
        raise SystemExit(
            f"sequence mismatch: metrics without GT={missing_gt}; GT without metrics={missing_metrics}"
        )

    sequences = sorted(counts)
    exposure = np.array([counts[seq][0] / counts[seq][1] for seq in sequences])
    hota_delta = np.array([
        float(deltas[seq]["HOTA_delta_scoreocc_minus_score"])
        for seq in sequences
    ])
    observed = spearman(exposure, hota_delta)
    if not np.isfinite(observed):
        raise SystemExit("cannot estimate correlation from constant sequence values")

    rng = np.random.default_rng(SEED)
    n = len(sequences)
    bootstrap = np.array([
        spearman(exposure[index], hota_delta[index])
        for index in rng.integers(0, n, size=(REPLICATES, n))
    ])
    bootstrap = bootstrap[np.isfinite(bootstrap)]
    ci_low, ci_high = np.quantile(bootstrap, [0.025, 0.975])

    # Two-sided Monte Carlo permutation test for the single primary outcome,
    # HOTA. This is exploratory and is not a test of causality.
    x_rank, y_rank = rankdata(exposure), rankdata(hota_delta)
    x_centered = x_rank - x_rank.mean()
    y_centered = y_rank - y_rank.mean()
    denominator = np.sqrt((x_centered @ x_centered) * (y_centered @ y_centered))
    permuted = np.empty(REPLICATES, dtype=np.float64)
    for index in range(REPLICATES):
        permuted[index] = (
            x_centered @ (rng.permutation(y_rank) - y_rank.mean())
        ) / denominator
    p_value = (1 + np.count_nonzero(np.abs(permuted) >= abs(observed))) / (REPLICATES + 1)

    args.sequence_out.parent.mkdir(parents=True, exist_ok=True)
    with args.sequence_out.open("w", newline="", encoding="utf-8") as stream:
        fields = ("seq", "person_frames", "overlap_person_frames",
                  "overlap_fraction", "HOTA_delta_scoreocc_minus_score")
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for seq, fraction in zip(sequences, exposure):
            overlap_frames, all_frames = counts[seq]
            writer.writerow({
                "seq": seq,
                "person_frames": all_frames,
                "overlap_person_frames": overlap_frames,
                "overlap_fraction": fraction,
                "HOTA_delta_scoreocc_minus_score": hota_delta[sequences.index(seq)],
            })

    result = {
        "outcome": "HOTA_delta_scoreocc_minus_score",
        "overlap_definition": f"GT box IoU >= {OVERLAP_IOU} with another GT box",
        "n_sequences": n,
        "mean_overlap_person_frame_fraction": exposure.mean(),
        "min_overlap_person_frame_fraction": exposure.min(),
        "max_overlap_person_frame_fraction": exposure.max(),
        "spearman_rho": observed,
        "bootstrap_ci95_low": ci_low,
        "bootstrap_ci95_high": ci_high,
        "permutation_p_two_sided": p_value,
        "bootstrap_replicates": REPLICATES,
        "permutation_replicates": REPLICATES,
        "seed": SEED,
    }
    with args.out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=result.keys())
        writer.writeheader()
        writer.writerow(result)
    print(f"wrote {args.out}")
    print(f"wrote {args.sequence_out}")
    print(result)


if __name__ == "__main__":
    main()
