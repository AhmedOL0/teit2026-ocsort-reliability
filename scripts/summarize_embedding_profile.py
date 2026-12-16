"""Summarize selective-extraction percentage and sequence-warm throughput."""

import argparse
import csv
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("profile", type=Path, help="embedding_profile.csv")
    ap.add_argument("--warm-after", type=int, default=100,
                    help="exclude the first N frames of each sequence from warm FPS")
    args = ap.parse_args()
    with args.profile.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("profile is empty")
    detections = sum(int(r["detections"]) for r in rows)
    extracted = sum(int(r["embeddings_extracted"]) for r in rows)
    warm = [r for r in rows if int(r["frame"]) > args.warm_after]
    warm_seconds = sum(float(r["seconds"]) for r in warm)
    warm_fps = len(warm) / warm_seconds if warm_seconds else 0.0
    print(f"frames={len(rows)} detections={detections} extracted={extracted}")
    print(f"PDE={100 * extracted / detections:.2f}%")
    print(f"warm_frames={len(warm)} warm_seconds={warm_seconds:.2f} warm_FPS={warm_fps:.3f}")


if __name__ == "__main__":
    main()
