"""Build the two-panel results and activation figure."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "results" / "logs"
OUT_DIR = ROOT / "results" / "figures"

VARIANTS = ["OC-SORT", "Fixed", "Score", "Reliability"]
HOTA = [53.01, 53.52, 53.57, 53.44]
IDF1 = [69.58, 70.28, 70.22, 70.10]


def read_alpha(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return np.array([float(row["mean_alpha"]) for row in csv.DictReader(handle)])


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    alpha = {
        name: read_alpha(LOG_DIR / folder / "alpha_log.csv")
        for name, folder in {
            "Fixed": "ocsort_fixed",
            "Score": "ocsort_score",
            "Reliability": "ocsort_reliability",
        }.items()
    }

    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 8,
            "axes.titlesize": 9,
            "axes.labelsize": 8,
            "xtick.labelsize": 7.5,
            "ytick.labelsize": 7.5,
            "legend.fontsize": 7,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    fig, axes = plt.subplots(
        1, 2, figsize=(7.2, 2.55), gridspec_kw={"width_ratios": [1.25, 1]}
    )

    ax = axes[0]
    x = np.arange(len(VARIANTS))
    width = 0.36
    bars_hota = ax.bar(
        x - width / 2, HOTA, width, label="HOTA", color="#4C72B0",
        edgecolor="white", linewidth=0.4,
    )
    bars_idf1 = ax.bar(
        x + width / 2, IDF1, width, label="IDF1", color="#DD8452",
        edgecolor="white", linewidth=0.4,
    )
    for bars in (bars_hota, bars_idf1):
        for bar in bars:
            ax.annotate(
                f"{bar.get_height():.1f}",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 2),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=6.5,
            )
    ax.set_xticks(x)
    ax.set_xticklabels(VARIANTS, rotation=12, ha="right")
    ax.set_ylim(45, 76)
    ax.set_ylabel("Score (%)")
    ax.set_title("Identity metrics on the MOT20 half split")
    ax.grid(axis="y", color="#D9D9D9", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)

    ax = axes[1]
    data = [alpha["Fixed"], alpha["Score"], alpha["Reliability"]]
    colors = ["#8C8C8C", "#4C72B0", "#55A868"]
    boxplot = ax.boxplot(
        data,
        patch_artist=True,
        widths=0.5,
        showfliers=False,
        medianprops={"color": "black", "linewidth": 0.8},
        whiskerprops={"linewidth": 0.7},
        capprops={"linewidth": 0.7},
    )
    for patch, color in zip(boxplot["boxes"], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.85)
        patch.set_edgecolor("black")
        patch.set_linewidth(0.6)
    ax.axhline(0.95, color="#D62728", linestyle="--", linewidth=0.8, label="fixed gain")
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(["Fixed", "Score", "Reliability"])
    ax.set_ylim(0.84, 1.0)
    ax.set_ylabel("Per-frame mean gain")
    ax.set_title("Activation audit")
    ax.grid(axis="y", color="#D9D9D9", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower left")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)

    fig.tight_layout(pad=0.4)
    fig.savefig(OUT_DIR / "results_activation.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "results_activation.png", dpi=200, bbox_inches="tight")
    print("wrote", OUT_DIR)


if __name__ == "__main__":
    main()
