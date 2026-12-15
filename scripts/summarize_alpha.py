"""Summarize the activation logs into the activation audit table."""

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--logs",
        type=Path,
        default=ROOT / "results" / "logs",
        help="Folder with ocsort_fixed/, ocsort_score/ and ocsort_reliability/ logs",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    runs = [
        ("fixed", args.logs / "ocsort_fixed" / "alpha_log.csv"),
        ("score", args.logs / "ocsort_score" / "alpha_log.csv"),
        ("score_occlusion", args.logs / "ocsort_reliability" / "alpha_log.csv"),
    ]

    print("variant,frames,total_dets,adaptive_dets,activation_rate,mean_alpha,mean_std")
    for name, path in runs:
        if not path.exists():
            print(f"{name},MISSING")
            continue

        frames = 0
        total = 0
        adaptive = 0
        alpha_sum = 0.0
        std_sum = 0.0

        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                frames += 1
                total += int(row["num_dets"])
                adaptive += int(row["adaptive"])
                alpha_sum += float(row["mean_alpha"])
                std_sum += float(row["std_alpha"])

        rate = adaptive / total if total else 0.0
        mean_alpha = alpha_sum / frames if frames else 0.0
        mean_std = std_sum / frames if frames else 0.0
        print(f"{name},{frames},{total},{adaptive},{rate:.4f},{mean_alpha:.5f},{mean_std:.5f}")


if __name__ == "__main__":
    main()
