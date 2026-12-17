"""Generate one full-sequence MOT20 affine cache for a CMC ablation.

Methods are ORB descriptor matching with a RANSAC partial affine and
downscaled Lucas-Kanade sparse flow. Output follows Deep-OC-SORT's tab-
separated GMC file format so it can be staged into its file-backed CMC cache.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np


def estimate_affine(method, previous, current, scale, min_features, ratio):
    identity = np.eye(2, 3, dtype=np.float32)
    if method == "orb":
        detector = cv2.ORB_create(nfeatures=3000)
        kp0, desc0 = detector.detectAndCompute(previous, None)
        kp1, desc1 = detector.detectAndCompute(current, None)
        if desc0 is None or desc1 is None or min(len(kp0), len(kp1)) < min_features:
            return identity
        matches = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(desc0, desc1, k=2)
        good = [m for pair in matches if len(pair) == 2
                for m, n in [pair] if m.distance < ratio * n.distance]
        if len(good) < min_features:
            return identity
        src = np.float32([kp0[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([kp1[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    else:
        h, w = previous.shape[:2]
        size = (max(2, round(w * scale)), max(2, round(h * scale)))
        prev_small = cv2.resize(previous, size, interpolation=cv2.INTER_AREA)
        curr_small = cv2.resize(current, size, interpolation=cv2.INTER_AREA)
        prev_pts = cv2.goodFeaturesToTrack(
            prev_small, maxCorners=3000, qualityLevel=0.01,
            minDistance=1, blockSize=3,
        )
        if prev_pts is None or len(prev_pts) < min_features:
            return identity
        next_pts, status, _ = cv2.calcOpticalFlowPyrLK(prev_small, curr_small, prev_pts, None)
        if next_pts is None or status is None:
            return identity
        valid = status.reshape(-1).astype(bool)
        src = prev_pts.reshape(-1, 2)[valid].reshape(-1, 1, 2)
        dst = next_pts.reshape(-1, 2)[valid].reshape(-1, 1, 2)
        if len(src) < min_features:
            return identity

    affine, inliers = cv2.estimateAffinePartial2D(
        src, dst, method=cv2.RANSAC, ransacReprojThreshold=3.0,
        maxIters=2000, confidence=0.99,
    )
    if affine is None or inliers is None or int(inliers.sum()) < min_features:
        return identity
    affine = affine.astype(np.float32)
    if method == "sparse_downscaled":
        affine[:, 2] /= scale
    if not np.isfinite(affine).all():
        return identity
    return affine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seq", required=True)
    parser.add_argument("--images-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--method", choices=["orb", "sparse_downscaled"], required=True)
    parser.add_argument("--scale", type=float, default=0.5)
    parser.add_argument("--min-features", type=int, default=10)
    parser.add_argument("--ratio", type=float, default=0.8)
    parser.add_argument("--limit", type=int, default=None,
                        help="process only the first N frames (for a split-specific ablation)")
    args = parser.parse_args()
    if not 0 < args.scale <= 1:
        parser.error("--scale must be in (0, 1]")

    files = sorted((args.images_root / args.seq / "img1").glob("*.jpg"))
    if args.limit is not None:
        files = files[:args.limit]
    if not files:
        parser.error(f"no jpg frames found for {args.seq}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    previous = None
    identity = np.eye(2, 3, dtype=np.float32)
    with args.out.open("w", encoding="utf-8") as out:
        for frame_idx, path in enumerate(files, start=1):
            current = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
            if current is None:
                raise RuntimeError(f"cannot read {path}")
            affine = identity if previous is None else estimate_affine(
                args.method, previous, current, args.scale,
                args.min_features, args.ratio,
            )
            values = [affine[0, 0], affine[0, 1], affine[0, 2],
                      affine[1, 0], affine[1, 1], affine[1, 2]]
            out.write(str(frame_idx) + "\t" + "\t".join(f"{v:.6f}" for v in values) + "\n")
            previous = current
            if frame_idx % 500 == 0:
                print(args.seq, frame_idx, "/", len(files), flush=True)
    print("wrote", args.out, "frames", len(files), "method", args.method)


if __name__ == "__main__":
    main()
