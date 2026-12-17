"""Compare DanceTrack score-only and score+occlusion by validation sequence.

Writes per-sequence metric deltas, a deterministic paired sequence bootstrap
summary (unweighted over sequences), and a HOTA/IDF1 dot plot. The bootstrap
describes between-sequence variation, not repeated-run uncertainty. The
leave-one-sequence-out range shows how much the macro mean changes when one
validation sequence is omitted; it is a sensitivity check, not a confidence
interval.
"""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FULL_PRECISION_METRICS = ROOT / "evidence" / "dance_metrics_full_precision.csv"
METRICS = (FULL_PRECISION_METRICS if FULL_PRECISION_METRICS.exists()
           else ROOT / "evidence" / "dance_metrics.csv")
OUT = ROOT / "results" / "figures" / "dance_sequence_deltas"
SEED = 20261216
REPLICATES = 50000

def main():
    with METRICS.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    variants = {v: {r["seq"]: r for r in rows if r["variant"] == v}
                for v in ("score", "scoreocc")}
    seqs = sorted(set(variants["score"]) - {"COMBINED"})
    metrics = ("HOTA", "IDF1", "AssA", "MOTA", "IDSW", "Frag")
    deltas = []
    for seq in seqs:
        row = {"seq": seq}
        for metric in metrics:
            row[f"{metric}_delta_scoreocc_minus_score"] = (
                float(variants["scoreocc"][seq][metric])
                - float(variants["score"][seq][metric])
            )
        deltas.append(row)
    with (ROOT / "evidence" / "dance_sequence_deltas.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=deltas[0].keys())
        writer.writeheader(); writer.writerows(deltas)

    rng = np.random.default_rng(SEED)
    summary = []
    for metric in metrics:
        values = np.array([r[f"{metric}_delta_scoreocc_minus_score"] for r in deltas])
        samples = rng.choice(values, (REPLICATES, len(values)), replace=True).mean(axis=1)
        low, high = np.quantile(samples, [0.025, 0.975])
        leave_one_out = np.array([
            np.delete(values, index).mean() for index in range(len(values))
        ])
        summary.append({
            "metric": metric, "n_sequences": len(values),
            "mean_delta": values.mean(), "median_delta": np.median(values),
            "ci95_percentile_low": low, "ci95_percentile_high": high,
            "positive": int((values > 0).sum()), "negative": int((values < 0).sum()),
            "ties": int((values == 0).sum()), "bootstrap_replicates": REPLICATES,
            "seed": SEED,
            "leave_one_out_mean_min": leave_one_out.min(),
            "leave_one_out_mean_max": leave_one_out.max(),
        })
    with (ROOT / "evidence" / "dance_sequence_bootstrap.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=summary[0].keys())
        writer.writeheader(); writer.writerows(summary)

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                         "axes.titlesize": 10, "axes.labelsize": 9,
                         "xtick.labelsize": 8.5, "ytick.labelsize": 9,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(8.9, 7.2), sharey=True,
                             gridspec_kw={"wspace": 0.08})
    y = np.arange(len(seqs))
    summary_by_metric = {row["metric"]: row for row in summary}
    summary_y = len(seqs) + 0.8
    for ax, metric in zip(axes, ("HOTA", "IDF1")):
        values = np.array([r[f"{metric}_delta_scoreocc_minus_score"] for r in deltas])
        ax.axvline(0, color="#222222", lw=1.35, zorder=1)
        ax.scatter(values, y, c=np.where(values >= 0, "#2878B5", "#C44E52"),
                   s=34, edgecolors="white", linewidths=0.5, zorder=3)
        estimate = summary_by_metric[metric]
        mean = estimate["mean_delta"]
        low = estimate["ci95_percentile_low"]
        high = estimate["ci95_percentile_high"]
        ax.errorbar(mean, summary_y,
                    xerr=[[mean - low], [high - mean]],
                    fmt="D", markersize=4.5, color="#222222",
                    ecolor="#222222", elinewidth=1.3, capsize=3.5, zorder=4)
        ax.set_title(f"{metric}: score+occlusion minus score-only")
        ax.set_xlabel("Per-sequence metric difference (points)")
        ax.grid(axis="x", alpha=0.2, linestyle=":")
        ax.tick_params(axis="y", length=0)
        ax.set_ylim(summary_y + 0.6, -0.5)
    axes[0].set_yticks(np.append(y, summary_y),
                       [s.replace("dancetrack", "") for s in seqs] + ["Mean (95% CI)"])
    axes[0].set_ylabel("DanceTrack validation sequence")
    fig.subplots_adjust(left=0.17, right=0.99, top=0.96, bottom=0.10,
                        wspace=0.08)
    fig.savefig(OUT.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(OUT.with_suffix(".png"), dpi=180, bbox_inches="tight")
    print("wrote", OUT.with_suffix(".pdf"))

if __name__ == "__main__":
    main()
