"""Collect the first-half MOT20 ablation metrics into a compact evidence CSV."""

import argparse
import csv
from pathlib import Path


LABELS = [
    "fixed", "s85", "o85b0", "o90b0", "gallery", "sift", "orb",
    "sparse_downscaled", "phase3_full", "phase3_selective",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "evidence" / "firsthalf_metrics.csv")
    args = ap.parse_args()
    rows = []
    for label in LABELS:
        path = args.eval_dir / f"{label}_pedestrian_detailed.csv"
        if not path.exists():
            print(label, "pending")
            continue
        with path.open(newline="", encoding="utf-8") as f:
            for record in csv.DictReader(f):
                rows.append({
                    "variant": label,
                    "seq": record["seq"],
                    "HOTA": round(float(record["HOTA___AUC"]) * 100, 2),
                    "AssA": round(float(record["AssA___AUC"]) * 100, 2),
                    "MOTA": round(float(record["MOTA"]) * 100, 2),
                    "IDF1": round(float(record["IDF1"]) * 100, 2),
                    "IDSW": int(float(record["IDSW"])),
                    "Frag": int(float(record["Frag"])),
                })
    if not rows:
        raise SystemExit("No first-half detailed metrics found")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {args.out}: {len(rows)} sequence rows")


if __name__ == "__main__":
    main()
