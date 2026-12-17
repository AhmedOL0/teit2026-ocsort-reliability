"""Regenerate the results/activation figure for the matched-range experiment.

Left: HOTA and IDF1 change from the baseline (from evidence/matched_metrics.csv).
Right: per-frame mean applied gain for matched score-only and matched
score+occlusion (union), with the fixed gain shown as a reference.
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
metrics = {}
for row in csv.DictReader(open(ROOT / "evidence" / "matched_metrics.csv")):
    if row["seq"] == "COMBINED" and row["variant"] in (
        "base", "fixed", "score", "scoreocc", "full",
    ):
        metrics.setdefault(row["variant"], row)

order = ["base", "fixed", "score", "scoreocc", "full"]
labels = ["Base", "Fixed", "Score\n(matched)", "Score+occ\n(union)", "Full"]
hota = [float(metrics[v]["HOTA"]) for v in order]
idf1 = [float(metrics[v]["IDF1"]) for v in order]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
})
fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.8), gridspec_kw={"width_ratios": [1.05, 1.25]})
x = np.arange(len(order))
# Show absolute changes against the no-appearance baseline. The metric table
# carries exact scores; this panel makes the size and direction of the changes
# legible without a truncated absolute-score axis.
for vals, lab, marker, color, offset in [
    ([v - hota[0] for v in hota], "HOTA", "o", "#286A9B", -0.11),
    ([v - idf1[0] for v in idf1], "IDF1", "s", "#C66A32", 0.11),
]:
    axes[0].hlines(x + offset, 0, vals, color=color, lw=1.4, alpha=0.45, zorder=2)
    axes[0].scatter(vals, x + offset, label=lab, marker=marker, color=color, s=42, zorder=3)
axes[0].set_yticks(x, labels, fontsize=8)
axes[0].axvline(0, color="#333333", lw=1.0, zorder=1)
axes[0].set_xlim(-0.15, 0.9)
axes[0].set_xlabel("Change from baseline (points)")
axes[0].set_title("Aggregate tracking change")
axes[0].legend(loc="upper right", frameon=False, ncol=2)
axes[0].grid(axis="x", alpha=0.22)
axes[0].invert_yaxis()

for exp, lab in [
    ("ocsort_score_m", "Score (matched)"),
    ("ocsort_reliability_m", "Score+occ (union)"),
]:
    path = ROOT / "results" / "logs" / "matched" / exp / "alpha_log.csv"
    vals = [float(r["mean_alpha"]) for r in csv.DictReader(open(path))]
    axes[1].plot(vals, lw=1.25, label=lab)
axes[1].axhline(0.95, color="#555555", lw=0.9, ls="--", label="Fixed gain")
axes[1].set_title("Applied template gain by frame")
axes[1].set_xlabel("Concatenated frame index")
axes[1].set_ylabel("mean applied gain")
axes[1].legend(loc="lower right", frameon=False, ncol=1)
axes[1].grid(alpha=0.22)

fig.tight_layout(pad=1.1)
out = ROOT / "results" / "figures" / "results_activation.pdf"
fig.savefig(out)
fig.savefig(out.with_suffix(".png"), dpi=200)
print(f"wrote {out}")
