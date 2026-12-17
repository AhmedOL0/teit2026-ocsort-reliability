"""Summarize paired MOT20 per-sequence uncertainty from TrackEval exports.

The bootstrap unit is a sequence. With only four primary sequences, intervals
are descriptive and should not be read as run-to-run uncertainty or as a
population-level guarantee.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = {"score": "Score", "scoreocc": "ScoreOcc"}
METRIC_COLUMNS = {
    "HOTA": "HOTA___AUC",
    "AssA": "AssA___AUC",
    "MOTA": "MOTA",
    "IDF1": "IDF1",
    "IDSW": "IDSW",
    "Frag": "Frag",
}
REPLICATES = 50_000
SEED = 20261217


def read_trackeval(path: Path) -> dict[str, dict[str, float]]:
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    required = {"seq", *METRIC_COLUMNS.values()}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"{path} is not a compatible TrackEval detailed CSV")
    results = {}
    for row in rows:
        values = {metric: float(row[column])
                  for metric, column in METRIC_COLUMNS.items()}
        # TrackEval detailed files keep HOTA-family scores as proportions,
        # while the study tables report those scores in percentage points.
        for metric in ("HOTA", "AssA", "MOTA", "IDF1"):
            values[metric] *= 100.0
        results[row["seq"]] = values
    return results


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def verify_combined(score: dict, scoreocc: dict) -> None:
    with (ROOT / "evidence" / "matched_metrics.csv").open(
        newline="", encoding="utf-8"
    ) as stream:
        expected = {(r["variant"], r["seq"]): r
                    for r in csv.DictReader(stream)}
    for name, actual in (("score", score), ("scoreocc", scoreocc)):
        row = expected[(name, "COMBINED")]
        for metric in METRIC_COLUMNS:
            if abs(actual["COMBINED"][metric] - float(row[metric])) > 0.015:
                raise ValueError(
                    f"{name} COMBINED {metric} does not match the recorded study; "
                    "check that the TrackEval exports use the canonical outputs"
                )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score-detailed", type=Path, required=True,
                        help="TrackEval pedestrian_detailed.csv for score-only")
    parser.add_argument("--scoreocc-detailed", type=Path, required=True,
                        help="TrackEval pedestrian_detailed.csv for score+occlusion")
    parser.add_argument("--score-raw-dir", type=Path,
                        help="optional released MOT result folder for score-only")
    parser.add_argument("--scoreocc-raw-dir", type=Path,
                        help="optional released MOT result folder for score+occlusion")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--replicates", type=int, default=REPLICATES)
    args = parser.parse_args()
    if args.replicates <= 0:
        parser.error("--replicates must be positive")

    score, scoreocc = (read_trackeval(args.score_detailed),
                       read_trackeval(args.scoreocc_detailed))
    verify_combined(score, scoreocc)
    sequences = sorted(set(score) & set(scoreocc) - {"COMBINED"})
    if set(score) - {"COMBINED"} != set(scoreocc) - {"COMBINED"}:
        raise ValueError("the TrackEval exports contain different sequence sets")
    if len(sequences) != 4:
        raise ValueError(f"expected four MOT20 sequences, found {len(sequences)}")

    full_precision = []
    deltas = []
    for variant, values in (("score", score), ("scoreocc", scoreocc)):
        for sequence in sequences:
            full_precision.append({
                "variant": variant,
                "seq": sequence,
                **{metric: values[sequence][metric] for metric in METRIC_COLUMNS},
            })
    for sequence in sequences:
        row = {"seq": sequence}
        for metric in METRIC_COLUMNS:
            row[f"{metric}_delta_scoreocc_minus_score"] = (
                scoreocc[sequence][metric] - score[sequence][metric]
            )
        deltas.append(row)

    rng = np.random.default_rng(args.seed)
    summary = []
    for metric in METRIC_COLUMNS:
        values = np.array([
            scoreocc[sequence][metric] - score[sequence][metric]
            for sequence in sequences
        ])
        samples = rng.choice(values, (args.replicates, len(values)),
                             replace=True).mean(axis=1)
        low, high = np.quantile(samples, [0.025, 0.975])
        leave_one_out = np.array([
            np.delete(values, index).mean() for index in range(len(values))
        ])
        summary.append({
            "metric": metric,
            "n_sequences": len(values),
            "macro_mean_delta": float(values.mean()),
            "median_delta": float(np.median(values)),
            "bootstrap95_percentile_low": float(low),
            "bootstrap95_percentile_high": float(high),
            "positive_sequences": int((values > 0).sum()),
            "negative_sequences": int((values < 0).sum()),
            "ties": int((values == 0).sum()),
            "bootstrap_replicates": args.replicates,
            "seed": args.seed,
            "leave_one_out_mean_min": float(leave_one_out.min()),
            "leave_one_out_mean_max": float(leave_one_out.max()),
        })

    write_csv(ROOT / "evidence" / "mot20_matched_metrics_full_precision.csv",
              full_precision)
    write_csv(ROOT / "evidence" / "mot20_sequence_deltas.csv", deltas)
    write_csv(ROOT / "evidence" / "mot20_sequence_bootstrap.csv", summary)
    if bool(args.score_raw_dir) != bool(args.scoreocc_raw_dir):
        parser.error("provide both raw-output directories or neither")
    if args.score_raw_dir:
        output_hashes = []
        for variant, directory in (("score", args.score_raw_dir),
                                   ("scoreocc", args.scoreocc_raw_dir)):
            files = {path.name: path for path in directory.glob("MOT20-*.txt")}
            expected = {f"{sequence}.txt" for sequence in sequences}
            if set(files) != expected:
                raise ValueError(
                    f"{directory} must contain exactly these sequence files: "
                    f"{sorted(expected)}"
                )
            for filename in sorted(files):
                digest = hashlib.sha256(files[filename].read_bytes()).hexdigest()
                output_hashes.append({
                    "variant": variant,
                    "sequence": filename.removesuffix(".txt"),
                    "sha256": digest,
                    "file": f"{variant}/{filename}",
                })
        write_csv(ROOT / "evidence" / "mot20_matched_output_hashes.csv",
                  output_hashes)
    print("Wrote full-precision paired MOT20 metrics and sequence bootstrap.")


if __name__ == "__main__":
    main()
