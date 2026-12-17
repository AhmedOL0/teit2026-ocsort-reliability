"""Compare split-specific candidate GMC files against a SIFT reference cache."""

import argparse
from pathlib import Path

import numpy as np


FIRST_HALF = {"MOT20-01": 215, "MOT20-02": 1392,
              "MOT20-03": 1203, "MOT20-05": 1658}
IDENTITY = np.array([1., 0., 0., 0., 1., 0.])


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) >= 7:
                rows.append([float(x) for x in parts[1:7]])
    return np.asarray(rows, dtype=np.float64)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-dir", required=True, type=Path)
    parser.add_argument("--reference-dir", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as out:
        out.write("seq,frames,mean_abs_diff_to_sift,identity_rate,max_abs_tx\n")
        for seq, count in FIRST_HALF.items():
            candidate = load(args.candidate_dir / f"GMC-{seq}.txt")
            reference = load(args.reference_dir / f"GMC-{seq}.txt")[:count]
            if len(candidate) != count or len(reference) != count:
                raise RuntimeError(
                    f"{seq}: candidate/reference prefix lengths "
                    f"{len(candidate)}/{len(reference)}, expected {count}"
                )
            diff = float(np.abs(candidate - reference).mean())
            identity_rate = float(np.all(np.abs(candidate - IDENTITY) < 1e-9, axis=1).mean())
            max_tx = float(np.abs(candidate[:, 2]).max())
            out.write(f"{seq},{count},{diff:.6f},{identity_rate:.6f},{max_tx:.3f}\n")
            print(f"{seq} frames={count} mean_abs_diff={diff:.4f} "
                  f"identity_rate={identity_rate:.3f} max_abs_tx={max_tx:.1f}")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
