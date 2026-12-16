"""Build evidence/dance_metrics.csv from DanceTrack TrackEval outputs.

Reads combined metrics from the captured TrackEval stdout files and
per-sequence metrics from the detailed CSVs in the dance_eval output dir.
"""

import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL_DIR = Path(os.path.expandvars(r"%TEMP%/dance_eval"))
LABELS = ["base", "fixed", "score", "scoreocc", "full"]


def combined(label):
    txt = open(EVAL_DIR / f"DANCE_{label}.txt", encoding="utf-8", errors="replace").read().splitlines()
    comb = [l.split() for l in txt if l.startswith("COMBINED ")]
    h, c, i = comb[0], comb[1], comb[2]
    return {
        "variant": label, "seq": "COMBINED",
        "HOTA": round(float(h[1]), 2), "AssA": round(float(h[3]), 2),
        "MOTA": round(float(c[1]), 2), "IDF1": round(float(i[1]), 2),
        "IDSW": int(c[13]), "Frag": int(c[17]),
    }


def main():
    rows = [combined(lab) for lab in LABELS]
    for lab in LABELS:
        det = EVAL_DIR / f"{lab}_pedestrian_detailed.csv"
        for r in csv.DictReader(open(det, encoding="utf-8")):
            if r["seq"] == "COMBINED":
                continue
            rows.append({
                "variant": lab, "seq": r["seq"],
                "HOTA": round(float(r["HOTA___AUC"]) * 100, 2),
                "AssA": round(float(r["AssA___AUC"]) * 100, 2),
                "MOTA": round(float(r["MOTA"]) * 100, 2),
                "IDF1": round(float(r["IDF1"]) * 100, 2),
                "IDSW": int(float(r["IDSW"])), "Frag": int(float(r["Frag"])),
            })
    out = ROOT / "evidence" / "dance_metrics.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} rows={len(rows)}")
    for r in rows[:5]:
        print(r)


if __name__ == "__main__":
    main()
