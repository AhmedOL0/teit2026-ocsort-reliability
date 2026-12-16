"""Regenerate the results/activation figure for the matched-range experiment.

Left: combined HOTA and IDF1 per variant (from evidence/matched_metrics.csv).
Right: per-frame mean applied gain for fixed, matched score-only and matched
score+occlusion (union) runs (from results/logs/matched/*/alpha_log.csv).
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

fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
x = np.arange(len(order))
# Dot plot with a meaningful 0--100 metric scale avoids implying large
# differences through truncated bar baselines.
for vals, lab, marker, color, offset in [
    (hota, "HOTA", "o", "#4C72B0", -0.08),
    (idf1, "IDF1", "s", "#DD8452", 0.08),
]:
    axes[0].scatter(vals, x + offset, label=lab, marker=marker, color=color, s=32, zorder=3)
    for val, yy in zip(vals, x + offset):
        axes[0].annotate(f"{val:.2f}", (val, yy), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7)
axes[0].set_yticks(x, labels, fontsize=8)
axes[0].set_xlim(0, 100)
axes[0].set_xlabel("Score (%)")
axes[0].legend(fontsize=8, loc="lower right")
axes[0].grid(axis="x", alpha=0.3)
axes[0].invert_yaxis()

for exp, lab in [
    ("ocsort_fixed_m", "Fixed"),
    ("ocsort_score_m", "Score (matched)"),
    ("ocsort_reliability_m", "Score+occ (union)"),
]:
    path = ROOT / "results" / "logs" / "matched" / exp / "alpha_log.csv"
    vals = [float(r["mean_alpha"]) for r in csv.DictReader(open(path))]
    axes[1].plot(vals, lw=1.2, label=lab)
axes[1].axhline(0.95, color="k", lw=0.8, ls="--")
axes[1].set_xlabel("frame (split concatenated)")
axes[1].set_ylabel("mean applied gain")
axes[1].legend(fontsize=9)
axes[1].grid(alpha=0.3)

fig.tight_layout()
out = ROOT / "results" / "figures" / "results_activation.pdf"
fig.savefig(out)
fig.savefig(out.with_suffix(".png"), dpi=200)
print(f"wrote {out}")
