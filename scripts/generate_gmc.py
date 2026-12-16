"""Generate full-sequence GMC affine files with the SIFT CMC method.

The precomputed GMC caches shipped with Deep-OC-SORT cover only the
reindexed val-half frames, which is why full-sequence and first-half runs
previously used --cmc_off. This script recomputes affines for every frame
of a MOT20 training sequence with CMCComputer's SIFT method (full-frame
mask), writing the same tab-separated format. SIFT was chosen over the
sparse Lucas-Kanade method after spot checks against the original
val-half affines: LK returns identity or wild outliers on crowded frames,
while SIFT matches the originals to within a few hundredths per entry.

Usage (from the patched Deep-OC-SORT checkout):
    python scripts/generate_gmc.py --seq MOT20-01 \
        --images-root ../datasets/MOT20/train --out GMC-MOT20-01.txt
"""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seq", required=True)
    ap.add_argument("--images-root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    sys.path.insert(0, str(Path.cwd()))
    from trackers.integrated_ocsort_embedding.cmc import CMCComputer

    cmc = CMCComputer(method="sift")
    img_dir = Path(args.images_root) / args.seq / "img1"
    files = sorted(img_dir.glob("*.jpg"))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as fp:
        for i, fpath in enumerate(files, start=1):
            frame = cv2.imread(str(fpath), cv2.IMREAD_GRAYSCALE)
            if frame is None:
                raise RuntimeError(f"cannot read {fpath}")
            mask = np.ones_like(frame)
            A = cmc.comp_function(frame, mask, f"{args.seq}:{i}")
            vals = [A[0, 0], A[0, 1], A[0, 2], A[1, 0], A[1, 1], A[1, 2]]
            fp.write(str(i) + "\t" + "\t".join(f"{v:.6f}" for v in vals) + "\n")
            if i % 500 == 0:
                print(args.seq, i, "/", len(files), flush=True)
    print("wrote", out, "frames", len(files))


if __name__ == "__main__":
    main()
