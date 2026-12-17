"""Preserve full-precision per-sequence metrics from TrackEval detailed CSVs.

Example:
    python scripts/build_dance_metrics_full_precision.py --eval-dir PATH
"""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABELS = ("base", "fixed", "score", "scoreocc", "full")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval-dir", type=Path, required=True,
                        help="TrackEval output directory with LABEL/pedestrian_detailed.csv")
    args = parser.parse_args()
    rows = []
    for label in LABELS:
        source = args.eval_dir / label / "pedestrian_detailed.csv"
        if not source.exists():
            source = args.eval_dir / f"{label}_pedestrian_detailed.csv"
        with source.open(newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                if row["seq"] == "COMBINED":
                    continue
                rows.append({
                    "variant": label,
                    "seq": row["seq"],
                    "HOTA": float(row["HOTA___AUC"]) * 100,
                    "AssA": float(row["AssA___AUC"]) * 100,
                    "MOTA": float(row["MOTA"]) * 100,
                    "IDF1": float(row["IDF1"]) * 100,
                    "IDSW": int(float(row["IDSW"])),
                    "Frag": int(float(row["Frag"])),
                })
    out = ROOT / "evidence" / "dance_metrics_full_precision.csv"
    with out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out} rows={len(rows)}")


if __name__ == "__main__":
    main()
