"""Copy tracker outputs into TrackEval and evaluate the four variants."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--deep-ocsort",
        type=Path,
        default=ROOT.parent / "Deep-OC-SORT",
        help="Path to the patched Deep-OC-SORT checkout",
    )
    parser.add_argument(
        "--trackeval",
        type=Path,
        default=ROOT.parent / "TrackEval",
        help="Path to the TrackEval checkout",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "evidence",
        help="Folder for the TrackEval stdout logs",
    )
    return parser.parse_args()


def clear_text_files(folder):
    for path in folder.glob("*.txt"):
        path.unlink()


def main():
    args = parse_args()
    tracker_name = "OCSORT"
    tracker_data = (
        args.trackeval
        / "data"
        / "trackers"
        / "mot_challenge"
        / "MOT20-train"
        / tracker_name
        / "data"
    )
    tracker_data.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)

    results_root = args.deep_ocsort / "results" / "trackers" / "MOT20-val"
    variants = [
        ("base", "ocsort_base"),
        ("fixed", "ocsort_fixed"),
        ("score", "ocsort_score"),
        ("reliability", "ocsort_reliability"),
    ]

    for name, exp in variants:
        folder = results_root / exp / "data"
        if not folder.is_dir():
            print(name, "MISSING", folder)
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
        with (args.out / f"OCSORT_{name}.txt").open("w", encoding="utf-8") as handle:
            handle.write(output)

        print("=====", name)
        for line in output.splitlines():
            if line.startswith(
                (
                    f"HOTA: {tracker_name}",
                    f"CLEAR: {tracker_name}",
                    f"Identity: {tracker_name}",
                    "COMBINED",
                )
            ):
                print(line)


if __name__ == "__main__":
    main()
