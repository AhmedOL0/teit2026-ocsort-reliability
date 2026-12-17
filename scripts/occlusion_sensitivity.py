"""Sensitivity of the geometric occlusion estimate to its design choices.

The front-box test in the tracker treats a box as potentially in front of
box ``i`` when its bottom edge lies lower in the image (``y2_j > y2_i``)
and its area is at least half the area of ``i``. This script recomputes
the union occlusion ratio for the cached MOT20 detections under
alternative choices and reports how much the estimate changes:

- ordering: bottom edge (the tracker's rule) versus box centre height;
- area ratio: 0.25, 0.5 (the tracker's rule), 0.75 and 1.0.

Only detections above the tracker threshold (0.6) contribute, matching
the tracker. The union area computation is imported from the tracker's
``reliability`` module so the baseline variant is exactly the deployed
estimate. The detector cache is external to the repository; pass its
path explicitly.

Usage:
    python scripts/occlusion_sensitivity.py \
        --det-cache ../Deep-OC-SORT/cache/det_bytetrack_ablation.pkl \
        --repo-src ../Deep-OC-SORT \
        --out evidence/occlusion_sensitivity.csv
"""

import argparse
import csv
import pickle
import sys
from pathlib import Path

import numpy as np


def occlusion_variant(boxes, area_ratio, ordering):
    """Union occlusion ratio with a configurable front-box rule."""
    from trackers.integrated_ocsort_embedding.reliability import _union_area

    n = len(boxes)
    if n == 0:
        return np.zeros(0, dtype=np.float32)
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    depth = y2 if ordering == "bottom" else 0.5 * (y1 + y2)
    covered = np.zeros(n, dtype=np.float64)
    for i in range(n):
        front = (depth > depth[i]) & (areas >= area_ratio * areas[i])
        if not np.any(front):
            continue
        ix1 = np.maximum(x1[i], x1[front])
        iy1 = np.maximum(y1[i], y1[front])
        ix2 = np.minimum(x2[i], x2[front])
        iy2 = np.minimum(y2[i], y2[front])
        keep = (ix2 > ix1) & (iy2 > iy1)
        if not np.any(keep):
            continue
        rects = np.column_stack([ix1[keep], iy1[keep], ix2[keep], iy2[keep]])
        covered[i] = _union_area(rects)
    return np.clip(covered / np.maximum(areas, 1e-6), 0.0, 1.0).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--det-cache", required=True)
    ap.add_argument("--repo-src", required=True, help="checkout containing the trackers package")
    ap.add_argument("--out", required=True)
    ap.add_argument("--threshold", type=float, default=0.6)
    args = ap.parse_args()

    sys.path.insert(0, str(Path(args.repo_src)))
    cache = pickle.load(open(args.det_cache, "rb"))

    variants = {
        "bottom_r0.50": ("bottom", 0.50),
        "bottom_r0.25": ("bottom", 0.25),
        "bottom_r0.75": ("bottom", 0.75),
        "bottom_r1.00": ("bottom", 1.00),
        "centre_r0.50": ("centre", 0.50),
    }
    base = None
    records = []
    for name, (ordering, ratio) in variants.items():
        per_frame = []
        for tag in sorted(cache):
            dets = np.asarray(cache[tag], dtype=np.float64)
            dets = dets[dets[:, 4] >= args.threshold]
            if len(dets) == 0:
                continue
            a = occlusion_variant(dets[:, :4], ratio, ordering)
            per_frame.append(a)
        all_a = np.concatenate(per_frame)
        if base is None:
            base = all_a
        diff = np.abs(all_a - base)
        records.append({
            "variant": name,
            "n_detections": int(len(all_a)),
            "mean_occlusion": round(float(all_a.mean()), 4),
            "pct_nonzero": round(float((all_a > 0).mean() * 100), 2),
            "mean_abs_change_vs_tracker_rule": round(float(diff.mean()), 4),
            "p95_abs_change_vs_tracker_rule": round(float(np.quantile(diff, 0.95)), 4),
            "pct_change_gt_0.01": round(float((diff > 0.01).mean() * 100), 2),
            "corr_with_tracker_rule": round(float(np.corrcoef(all_a, base)[0, 1]), 4),
        })
        print(records[-1])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
