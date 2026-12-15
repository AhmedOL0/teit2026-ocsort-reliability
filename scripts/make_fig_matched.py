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
w = 0.38
axes[0].bar(x - w / 2, hota, w, label="HOTA")
axes[0].bar(x + w / 2, idf1, w, label="IDF1")
axes[0].set_xticks(x, labels, fontsize=9)
axes[0].set_ylim(50, 72)
axes[0].set_ylabel("%")
axes[0].legend(fontsize=9)
axes[0].grid(axis="y", alpha=0.3)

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
