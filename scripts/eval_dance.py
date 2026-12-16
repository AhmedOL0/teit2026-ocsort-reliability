"""Evaluate DanceTrack val outputs with TrackEval (official folder layout).

Follows the DanceTrack evaluation invocation: custom GT folder and seqmap,
split folder skipped. Tracker output txt files are staged per variant.

Usage (from the patched Deep-OC-SORT checkout, experiment venv):
    python scripts/eval_dance.py \
        --trackeval ../TrackEval \
        --results-root results/trackers/DANCE-val \
        --gt-val ../datasets/DanceTrack/.../val \
        --seqmap ../datasets/DanceTrack/.../val_seqmap.txt \
        --out evidence/dance_eval \
        --variant base=ocsort_base_d ...
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trackeval", type=Path, required=True)
    ap.add_argument("--results-root", type=Path, required=True)
    ap.add_argument("--gt-val", type=Path, required=True)
    ap.add_argument("--seqmap", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--variant", action="append", required=True,
                    help="label=experiment-folder (repeatable)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    # TrackEval resolves the seqmap as <GT_FOLDER>/seqmaps/<BENCHMARK>-<SPLIT>.txt
    # and wraps SEQMAP_* CLI values in lists, so stage the file in the GT folder
    # (header "name" + one sequence name per line, as TrackEval expects).
    seqmap_dir = args.gt_val / "seqmaps"
    seqmap_dir.mkdir(parents=True, exist_ok=True)
    names = []
    for line in args.seqmap.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if parts:
            names.append(parts[0])
    (seqmap_dir / "MOT20-val.txt").write_text("name\n" + "\n".join(names) + "\n")

    failed = False
    for spec in args.variant:
        label, exp = spec.split("=", 1)
        folder = args.results_root / exp / "data"
        if not folder.is_dir():
            print(label, "MISSING", folder)
            continue
        staging = args.out / f"staging_{label}"
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(parents=True)
        for path in folder.glob("*.txt"):
            shutil.copy2(path, staging / path.name)
        command = [
            sys.executable,
            str(args.trackeval / "scripts" / "run_mot_challenge.py"),
            "--BENCHMARK", "MOT20",
            "--SPLIT_TO_EVAL", "val",
            "--METRICS", "HOTA", "CLEAR", "Identity",
            "--GT_FOLDER", str(args.gt_val.resolve()),
            "--SKIP_SPLIT_FOL", "True",
            "--TRACKERS_TO_EVAL", "",
            "--TRACKER_SUB_FOLDER", "",
            "--USE_PARALLEL", "False",
            "--NUM_PARALLEL_CORES", "1",
            "--PLOT_CURVES", "False",
            "--TRACKERS_FOLDER", str(staging.resolve()),
        ]
        result = subprocess.run(
            command, cwd=args.trackeval, capture_output=True, text=True, check=False
        )
        output = result.stdout + result.stderr
        (args.out / f"DANCE_{label}.txt").write_text(output, encoding="utf-8")
        if result.returncode != 0 or "COMBINED " not in output:
            failed = True
            print("EVALUATION FAILED", label, "exit", result.returncode,
                  "combined_summary", "COMBINED " in output)
        for csv_path in staging.glob("*.csv"):
            shutil.copy2(csv_path, args.out / f"{label}_{csv_path.name}")
        print("=====", label, "exit", result.returncode)
        for line in output.splitlines():
            if line.startswith(("HOTA:", "CLEAR:", "Identity:", "COMBINED")):
                print(line)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
