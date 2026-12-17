"""Score-occlusion dependence and effect stratification from component logs.

Addresses the review question of whether the detection score already
predicts the geometric occlusion estimate, and how the occlusion-induced
gain change is distributed over occlusion severity.

For one or more run directories containing ``component_log.csv`` (columns
``video, frame, det_index, score, sigma, occ_union, occ_sum,
alpha_score, alpha_scoreocc, alpha_applied, delta_alpha``), the script
reports per run and per sequence:

- Pearson and Spearman correlation between the normalised score
  ``sigma`` and the union occlusion ratio;
- the share of detections with nonzero occlusion in each sigma quartile;
- the mean union occlusion in each sigma quartile;
- the mean absolute occlusion-induced gain change ``|delta_alpha|`` in
  each occlusion quartile (only meaningful for runs that apply it).

Usage:
    python scripts/score_occlusion_analysis.py --out evidence/score_occlusion_analysis.csv \
        results/logs/matched/ocsort_reliability_m
"""

import argparse
import csv
from pathlib import Path

import numpy as np


def load_rows(log_dir: Path):
    rows = list(csv.DictReader(open(log_dir / "component_log.csv", newline="")))
    data = {
        "video": np.array([r["video"] for r in rows]),
        "sigma": np.array([float(r["sigma"]) for r in rows]),
        "occ": np.array([float(r["occ_union"]) for r in rows]),
        "delta": np.array([float(r["delta_alpha"]) for r in rows]),
    }
    return data


def spearman(x, y):
    def rank(v):
        order = np.argsort(v, kind="mergesort")
        ranks = np.empty(len(v), dtype=float)
        ranks[order] = np.arange(len(v), dtype=float)
        # average ties
        uniq, inv, counts = np.unique(v, return_inverse=True, return_counts=True)
        sums = np.zeros(len(uniq))
        np.add.at(sums, inv, ranks)
        return (sums / counts)[inv]
    return float(np.corrcoef(rank(x), rank(y))[0, 1])


def summarize(name, sigma, occ, delta):
    rec = {
        "group": name,
        "n": len(sigma),
        "pearson_sigma_occ": round(float(np.corrcoef(sigma, occ)[0, 1]), 4),
        "spearman_sigma_occ": round(spearman(sigma, occ), 4),
    }
    q = np.quantile(sigma, [0.25, 0.5, 0.75])
    bins = np.digitize(sigma, q)
    for b in range(4):
        m = bins == b
        rec[f"sigma_q{b + 1}_n"] = int(m.sum())
        rec[f"sigma_q{b + 1}_mean_sigma"] = round(float(sigma[m].mean()), 4) if m.any() else ""
        rec[f"sigma_q{b + 1}_mean_occ"] = round(float(occ[m].mean()), 4) if m.any() else ""
        rec[f"sigma_q{b + 1}_pct_occ_pos"] = round(float((occ[m] > 0).mean() * 100), 2) if m.any() else ""
    qo = np.quantile(occ, [0.25, 0.5, 0.75])
    obins = np.digitize(occ, qo)
    for b in range(4):
        m = obins == b
        rec[f"occ_q{b + 1}_mean_occ"] = round(float(occ[m].mean()), 4) if m.any() else ""
        rec[f"occ_q{b + 1}_mean_abs_delta"] = round(float(np.abs(delta[m]).mean()), 4) if m.any() else ""
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("log_dirs", nargs="+")
    args = ap.parse_args()
    records = []
    for d in args.log_dirs:
        data = load_rows(Path(d))
        records.append({"run": Path(d).name, **summarize("all", data["sigma"], data["occ"], data["delta"])})
        for video in sorted(set(data["video"])):
            m = data["video"] == video
            records.append({"run": Path(d).name, **summarize(video, data["sigma"][m], data["occ"][m], data["delta"][m])})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)
    for r in records:
        if r["group"] == "all":
            print(f"{r['run']:22s} n={r['n']:7d} pearson={r['pearson_sigma_occ']:+.3f} "
                  f"spearman={r['spearman_sigma_occ']:+.3f} "
                  f"occ>0 by sigma quartile: {r['sigma_q1_pct_occ_pos']} / {r['sigma_q2_pct_occ_pos']} / "
                  f"{r['sigma_q3_pct_occ_pos']} / {r['sigma_q4_pct_occ_pos']} "
                  f"| mean |dA| by occ quartile: {r['occ_q1_mean_abs_delta']} / {r['occ_q2_mean_abs_delta']} / "
                  f"{r['occ_q3_mean_abs_delta']} / {r['occ_q4_mean_abs_delta']}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
