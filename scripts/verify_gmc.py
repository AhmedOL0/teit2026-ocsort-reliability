"""Verify generated full-sequence GMC affines against the originals.

Compares each generated file in --gen-dir with the corresponding
precomputed val-half file in --orig-dir over the overlapping frame
range (the val-half file covers the suffix of the sequence), and
reports identity-fallback rate, mean absolute difference on the
overlap, and maximum absolute translation. Exits nonzero if any
sequence fails the sanity thresholds, so automated chains can abort
before tracker runs consume bad affines.
"""

import argparse
import sys
from pathlib import Path

import numpy as np

EXPECTED = {"MOT20-01": 429, "MOT20-02": 2782, "MOT20-03": 2405, "MOT20-05": 3315}
IDENTITY = np.array([1.0, 0.0, 0.0, 0.0, 1.0, 0.0])


def load(path):
    rows = []
    for line in open(path):
        parts = line.strip().split("\t")
        if len(parts) >= 7:
            rows.append([float(x) for x in parts[1:7]])
    return np.array(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen-dir", required=True)
    ap.add_argument("--orig-dir", required=True)
    args = ap.parse_args()

    failed = False
    for seq, total in EXPECTED.items():
        gen = load(Path(args.gen_dir) / f"GMC-{seq}.txt")
        orig = load(Path(args.orig_dir) / f"GMC-{seq}.txt")
        first_orig = total - len(orig) + 1
        seg = gen[first_orig - 1:first_orig - 1 + len(orig)]
        if len(seg) != len(orig):
            print(seq, "FAIL overlap length", len(seg), len(orig))
            failed = True
            continue
        mean_diff = float(np.abs(seg - orig).mean())
        ident_gen = float(np.mean(np.all(np.abs(gen - IDENTITY) < 1e-9, axis=1)))
        ident_orig = float(np.mean(np.all(np.abs(orig - IDENTITY) < 1e-9, axis=1)))
        max_tx = float(np.abs(gen[:, 2]).max())
        ok = (len(gen) == total and mean_diff < 0.5 and ident_gen < 0.10
              and max_tx < 100.0)
        print(f"{seq} gen_lines={len(gen)}/{total} overlap_mean_abs_diff={mean_diff:.4f} "
              f"identity_gen={ident_gen:.3f} identity_orig={ident_orig:.3f} "
              f"max_abs_tx={max_tx:.1f} {'OK' if ok else 'FAIL'}")
        failed = failed or not ok
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
