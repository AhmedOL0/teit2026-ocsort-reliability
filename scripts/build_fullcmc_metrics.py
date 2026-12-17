"""Build evidence/fullcmc_metrics.csv from full-sequence CMC-on TrackEval outputs.

Reads OCSORT_<variant>.txt summaries and <variant>_pedestrian_detailed.csv
files produced by eval_matched.py in --eval-dir (default %TEMP%/fullcmc_eval)
and writes combined plus per-sequence rows. Variants with missing or
unparseable summaries are skipped and reported; the script exits nonzero
if no variant could be harvested, so an empty evidence file is never
written silently.
"""

import argparse
import csv
import os
import sys
from pathlib import Path

LABELS = ["base", "fixed", "score", "scoreocc", "full", "scoreocc_rec"]


def harvest(eval_dir):
    rows = []
    for lab in LABELS:
        path = eval_dir / f"OCSORT_{lab}.txt"
        if not path.exists():
            print(lab, "MISSING")
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        comb = [l.split() for l in lines if l.startswith("COMBINED ")]
        if len(comb) < 3:
            print(lab, "PARSE FAIL", len(comb))
            continue
        h, c, i = comb[0], comb[1], comb[2]
        rec = {"variant": lab, "seq": "COMBINED", "HOTA": round(float(h[1]), 2),
               "AssA": round(float(h[3]), 2), "MOTA": round(float(c[1]), 2),
               "IDF1": round(float(i[1]), 2), "IDSW": int(c[13]), "Frag": int(c[17])}
        rows.append(rec)
        print(f"{lab:14s} {rec['HOTA']:6.2f} {rec['AssA']:6.2f} {rec['MOTA']:6.2f} "
              f"{rec['IDF1']:6.2f} {rec['IDSW']:6d} {rec['Frag']:6d}")
        det = eval_dir / f"{lab}_pedestrian_detailed.csv"
        if det.exists():
            for r in csv.DictReader(open(det, encoding="utf-8")):
                if r["seq"] == "COMBINED":
                    continue
                rows.append({"variant": lab, "seq": r["seq"],
                             "HOTA": round(float(r["HOTA___AUC"]) * 100, 2),
                             "AssA": round(float(r["AssA___AUC"]) * 100, 2),
                             "MOTA": round(float(r["MOTA"]) * 100, 2),
                             "IDF1": round(float(r["IDF1"]) * 100, 2),
                             "IDSW": int(float(r["IDSW"])), "Frag": int(float(r["Frag"]))})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-dir", default=os.path.expandvars(r"%TEMP%/fullcmc_eval"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1]
                                         / "evidence" / "fullcmc_metrics.csv"))
    args = ap.parse_args()
    rows = harvest(Path(args.eval_dir))
    if not rows:
        print("no variants harvested; not writing evidence file", file=sys.stderr)
        sys.exit(1)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {args.out} rows={len(rows)}")


if __name__ == "__main__":
    main()
