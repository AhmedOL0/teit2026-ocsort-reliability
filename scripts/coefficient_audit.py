"""Summarize per-detection component logs from matched-range runs.

Reads ``component_log.csv`` files written by the tracker (one per run
directory) and reports, per run: matched-detection count, applied-alpha
mean/std/min/max, mean occlusion (union and sum), the share of matched
detections with nonzero occlusion, and the coefficient change caused by
occlusion alone (alpha_scoreocc - alpha_score, including the share beyond
small tolerances). This separates "the combined rule was active" from
"occlusion itself changed the coefficient".

Usage:
    python scripts/coefficient_audit.py --out evidence/coefficient_audit.csv \
        results/logs/ocsort_fixed_m results/logs/ocsort_score_m \
        results/logs/ocsort_reliability_m
"""

import argparse
import csv
from pathlib import Path

import numpy as np


def summarize(log_dir: Path) -> dict:
    path = log_dir / "component_log.csv"
    rows = list(csv.DictReader(open(path, newline="")))
    if not rows:
        raise SystemExit(f"no rows in {path}")
    applied = np.array([float(r["alpha_applied"]) for r in rows])
    a_score = np.array([float(r["alpha_score"]) for r in rows])
    a_occ = np.array([float(r["alpha_scoreocc"]) for r in rows])
    delta = np.array([float(r["delta_alpha"]) for r in rows])
    occ_union = np.array([float(r["occ_union"]) for r in rows])
    occ_sum = np.array([float(r["occ_sum"]) for r in rows])
    return {
        "run": log_dir.name,
        "n_matched": len(rows),
        "mean_alpha_applied": float(applied.mean()),
        "std_alpha_applied": float(applied.std()),
        "min_alpha_applied": float(applied.min()),
        "max_alpha_applied": float(applied.max()),
        "mean_alpha_score": float(a_score.mean()),
        "mean_alpha_scoreocc": float(a_occ.mean()),
        "mean_occ_union": float(occ_union.mean()),
        "mean_occ_sum": float(occ_sum.mean()),
        "pct_occ_union_positive": float(np.mean(occ_union > 0) * 100),
        "mean_abs_delta_alpha": float(np.mean(np.abs(delta))),
        "pct_abs_delta_gt_1e-4": float(np.mean(np.abs(delta) > 1e-4) * 100),
        "pct_abs_delta_gt_0.01": float(np.mean(np.abs(delta) > 0.01) * 100),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="output CSV path")
    ap.add_argument("log_dirs", nargs="+", help="run log dirs with component_log.csv")
    args = ap.parse_args()
    rows = [summarize(Path(d)) for d in args.log_dirs]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(
            f"{r['run']}: n={r['n_matched']} mean_alpha={r['mean_alpha_applied']:.5f} "
            f"mean_occ_union={r['mean_occ_union']:.4f} "
            f"pct_occ>0={r['pct_occ_union_positive']:.2f}% "
            f"mean|delta|={r['mean_abs_delta_alpha']:.6f} "
            f"pct|delta|>0.01={r['pct_abs_delta_gt_0.01']:.2f}%"
        )
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
