"""Evaluate matched-range experiment outputs with TrackEval.

Like src/eval_ocsort_mot20.py, but the variant list (experiment folder names
under ``results/trackers/MOT20-val``) is passed explicitly, and each run's
detailed CSV is copied aside instead of being overwritten by the next run.

Usage:
    python scripts/eval_matched.py \
        --deep-ocsort ../ByteTrack_Project/Deep-OC-SORT \
        --trackeval ../ByteTrack_Project/TrackEval \
        --out evidence/matched_eval \
        --variant base_m=ocsort_base_m --variant fixed_m=ocsort_fixed_m ...
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def clear_text_files(folder):
    for path in folder.glob("*.txt"):
        path.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deep-ocsort", type=Path, required=True)
    ap.add_argument("--trackeval", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--variant", action="append", required=True,
                    help="label=experiment-folder (repeatable)")
    args = ap.parse_args()

    tracker_name = "OCSORT"
    tracker_root = (
        args.trackeval / "data" / "trackers" / "mot_challenge" / "MOT20-train" / tracker_name
    )
    tracker_data = tracker_root / "data"
    tracker_data.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    results_root = args.deep_ocsort / "results" / "trackers" / "MOT20-val"
    failed = False

    for spec in args.variant:
        label, exp = spec.split("=", 1)
        folder = results_root / exp / "data"
        if not folder.is_dir():
            print(label, "MISSING", folder)
            continue
        clear_text_files(tracker_data)
        for path in folder.glob("*.txt"):
            shutil.copy2(path, tracker_data / path.name)
        command = [
            sys.executable,
            str(args.trackeval / "scripts" / "run_mot_challenge.py"),
            "--BENCHMARK", "MOT20",
            "--SPLIT_TO_EVAL", "train",
            "--TRACKERS_TO_EVAL", tracker_name,
            "--METRICS", "HOTA", "CLEAR", "Identity",
            "--USE_PARALLEL", "False",
            "--NUM_PARALLEL_CORES", "1",
            "--OUTPUT_SUMMARY", "False",
            "--OUTPUT_DETAILED", "True",
            "--PLOT_CURVES", "False",
        ]
        result = subprocess.run(
            command, cwd=args.trackeval, capture_output=True, text=True, check=False
        )
        output = result.stdout + result.stderr
        (args.out / f"OCSORT_{label}.txt").write_text(output, encoding="utf-8")
        if result.returncode != 0 or "COMBINED " not in output:
            failed = True
            print("EVALUATION FAILED", label, "exit", result.returncode,
                  "combined_summary", "COMBINED " in output)
        for csv_name in ["pedestrian_detailed.csv", "pedestrian_summary.csv"]:
            src = tracker_root / csv_name
            if src.exists():
                shutil.copy2(src, args.out / f"{label}_{csv_name}")
        print("=====", label, "exit", result.returncode)
        for line in output.splitlines():
            if line.startswith(
                (f"HOTA: {tracker_name}", f"CLEAR: {tracker_name}",
                 f"Identity: {tracker_name}", "COMBINED")
            ):
                print(line)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
