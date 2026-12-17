"""Prepare a TrackEval copy whose MOT20-train GT matches a chosen split.

Modes:
  first_half: MOT20-01/02 first halves (frames 1..215 / 1..1391).
  first_half_all: all four sequences' first halves (215/1392/1203/1658).
  full: all four sequences at full length.

GT lines are filtered/reindexed from the source dataset GT; seqinfo.ini
seqLength is rewritten accordingly. The source TrackEval tree is copied
(excluding previous tracker outputs) so the original half-split GT used by
the main experiment stays untouched.

Usage:
    python scripts/prepare_split_gt.py --trackeval-src ../TrackEval \
        --dest %TEMP%/TrackEval_val --source-gt-root ../datasets/MOT20/train \
        --mode first_half
"""

import argparse
import os
import re
import shutil
import stat
from pathlib import Path


def _on_rm_error(func, path, _exc_info):
    for p in (path, os.path.dirname(path)):
        try:
            os.chmod(p, stat.S_IWRITE | stat.S_IEXEC)
        except OSError:
            pass
    func(path)

SEQS = ["MOT20-01", "MOT20-02", "MOT20-03", "MOT20-05"]
FIRST_HALF_LEN = {"MOT20-01": 215, "MOT20-02": 1391}
FIRST_HALF_ALL_LEN = {"MOT20-01": 215, "MOT20-02": 1392, "MOT20-03": 1203, "MOT20-05": 1658}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trackeval-src", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--source-gt-root", required=True)
    ap.add_argument("--mode", choices=["first_half", "first_half_all", "full"], required=True)
    args = ap.parse_args()
    src = Path(args.trackeval_src)
    dest = Path(args.dest)
    if dest.exists():
        shutil.rmtree(dest, onerror=_on_rm_error)
    shutil.copytree(
        src, dest,
        ignore=shutil.ignore_patterns("data", "__pycache__"),
    )
    # Recreate only the GT tree we need (data/ was excluded above).
    gt_root = dest / "data" / "gt" / "mot_challenge" / "MOT20-train"
    gt_root.mkdir(parents=True, exist_ok=True)
    wanted = ["MOT20-01", "MOT20-02"] if args.mode == "first_half" else SEQS
    for seq in wanted:
        src_gt = Path(args.source_gt_root) / seq / "gt" / "gt.txt"
        if args.mode == "first_half":
            limit = FIRST_HALF_LEN.get(seq)
        elif args.mode == "first_half_all":
            limit = FIRST_HALF_ALL_LEN.get(seq)
        else:
            limit = None
        out_lines = []
        for line in open(src_gt):
            frame = int(float(line.split(",")[0]))
            if limit is not None and frame > limit:
                continue
            out_lines.append(line.rstrip("\n"))
        seq_dir = gt_root / seq / "gt"
        seq_dir.mkdir(parents=True, exist_ok=True)
        (seq_dir / "gt.txt").write_text("\n".join(out_lines) + "\n")
        info = open(Path(args.source_gt_root) / seq / "seqinfo.ini").read()
        if limit is not None:
            info = re.sub(r"seqLength=\d+", f"seqLength={limit}", info)
        (gt_root / seq / "seqinfo.ini").write_text(info)
        print(seq, "mode", args.mode, "lines", len(out_lines))
    # TrackEval resolves seqmaps as <gt>/seqmaps/<BENCHMARK>-<SPLIT>.txt with a
    # "name" header row (the first row is skipped by its reader).
    seqmaps = dest / "data" / "gt" / "mot_challenge" / "seqmaps"
    seqmaps.mkdir(parents=True, exist_ok=True)
    (seqmaps / "MOT20-train.txt").write_text("name\n" + "\n".join(wanted) + "\n")
    print("prepared", dest)


if __name__ == "__main__":
    main()
