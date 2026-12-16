"""Collect combined and per-sequence DanceTrack recovery metrics."""

import argparse
import csv
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-dir", type=Path, required=True)
    ap.add_argument("--label", default="recovery")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1]
                     / "evidence" / "dance_recovery_appearance.csv")
    args = ap.parse_args()
    lines = (args.eval_dir / f"DANCE_{args.label}.txt").read_text(
        encoding="utf-8", errors="replace"
    ).splitlines()
    combined = [line.split() for line in lines if line.startswith("COMBINED ")]
    if len(combined) < 3:
        raise SystemExit("TrackEval combined HOTA/CLEAR/Identity rows missing")
    h, c, i = combined[:3]
    rows = [{
        "variant": args.label, "seq": "COMBINED",
        "HOTA": round(float(h[1]), 2), "AssA": round(float(h[3]), 2),
        "MOTA": round(float(c[1]), 2), "IDF1": round(float(i[1]), 2),
        "IDSW": int(c[13]), "Frag": int(c[17]),
    }]
    detail = args.eval_dir / f"{args.label}_pedestrian_detailed.csv"
    if detail.exists():
        with detail.open(newline="", encoding="utf-8") as f:
            for record in csv.DictReader(f):
                if record["seq"] == "COMBINED":
                    continue
                rows.append({
                    "variant": args.label, "seq": record["seq"],
                    "HOTA": round(float(record["HOTA___AUC"]) * 100, 2),
                    "AssA": round(float(record["AssA___AUC"]) * 100, 2),
                    "MOTA": round(float(record["MOTA"]) * 100, 2),
                    "IDF1": round(float(record["IDF1"]) * 100, 2),
                    "IDSW": int(float(record["IDSW"])),
                    "Frag": int(float(record["Frag"])),
                })
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {args.out} rows={len(rows)}")
    print(rows[0])


if __name__ == "__main__":
    main()
