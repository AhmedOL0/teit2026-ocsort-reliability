"""Exploratory overlap-event identity recovery metric.

For each ground-truth pedestrian, an *overlap event* is a maximal run of at
least 3 consecutive frames in which the GT box overlaps another GT box with
IoU >= 0.25. An event is eligible when the pedestrian has a matched
predicted identity shortly before the event and is still present shortly
after it. Recovery means the matched predicted identity after the event is
the same as before it. Results are reported overall and by event-length
bucket. This is a custom exploratory measure, not a TrackEval metric; the
eligibility rules above define it completely.

Usage:
    python scripts/recovery_metric.py --gt-dir protocol/gt \
        --variant fixed=path/to/ocsort_fixed_m/data \
        --variant score=path/to/ocsort_score_m/data \
        --variant scoreocc=path/to/ocsort_reliability_m/data \
        --out evidence/recovery_metric.csv
"""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


def iou_xywh(a, b):
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx2, by2 = bx1 + bw, by1 + bh
    iw = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    ih = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = iw * ih
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


def parse_gt(gt_dir: Path):
    """seq -> {gt_id: {frame: box}} and seq -> {frame: {gt_id: box}}"""
    per_id = {}
    per_frame = {}
    for seq_dir in sorted(gt_dir.iterdir()):
        if not seq_dir.is_dir():
            continue
        seq = seq_dir.name
        per_id[seq] = defaultdict(dict)
        per_frame[seq] = defaultdict(dict)
        for line in open(seq_dir / "gt.txt"):
            p = line.strip().split(",")
            if len(p) < 6:
                continue
            frame, gid = int(float(p[0])), int(float(p[1]))
            box = tuple(float(x) for x in p[2:6])
            per_id[seq][gid][frame] = box
            per_frame[seq][frame][gid] = box
    return per_id, per_frame


def parse_pred(pred_dir: Path):
    """seq -> {frame: {pred_id: box}}"""
    out = {}
    for f in sorted(pred_dir.glob("MOT20-*.txt")):
        seq = f.stem
        frames = defaultdict(dict)
        for line in open(f):
            p = line.strip().split(",")
            if len(p) < 6:
                continue
            frame, pid = int(float(p[0])), int(float(p[1]))
            frames[frame][pid] = tuple(float(x) for x in p[2:6])
        out[seq] = frames
    return out


def match_gt_to_pred(gt_frame, pred_frame, thresh=0.5):
    pairs = []
    for gid, gbox in gt_frame.items():
        for pid, pbox in pred_frame.items():
            v = iou_xywh(gbox, pbox)
            if v >= thresh:
                pairs.append((v, gid, pid))
    pairs.sort(reverse=True)
    used_g, used_p, match = set(), set(), {}
    for _, gid, pid in pairs:
        if gid not in used_g and pid not in used_p:
            used_g.add(gid)
            used_p.add(pid)
            match[gid] = pid
    return match


def overlap_events(gid, gt_frames_for_id, per_frame_seq, min_len=3, iou_thresh=0.25):
    frames = sorted(gt_frames_for_id)
    flags = {}
    for fr in frames:
        box = gt_frames_for_id[fr]
        flags[fr] = any(
            other != gid and iou_xywh(box, ob) >= iou_thresh
            for other, ob in per_frame_seq[fr].items()
        )
    events = []
    run = []
    for fr in frames:
        if flags[fr] and (not run or fr == run[-1] + 1):
            run.append(fr)
        else:
            if len(run) >= min_len:
                events.append((run[0], run[-1]))
            run = [fr] if flags[fr] else []
    if len(run) >= min_len:
        events.append((run[0], run[-1]))
    return events


def evaluate_variant(label, gt_per_id, gt_per_frame, pred):
    stats = defaultdict(lambda: [0, 0])  # bucket -> [events, recovered]
    for seq, ids in gt_per_id.items():
        if seq not in pred:
            continue
        # matched pred id per (gt_id, frame)
        matched = defaultdict(dict)
        for fr, gframe in gt_per_frame[seq].items():
            m = match_gt_to_pred(gframe, pred[seq].get(fr, {}))
            for gid, pid in m.items():
                matched[gid][fr] = pid
        for gid, frames in ids.items():
            for (start, end) in overlap_events(gid, frames, gt_per_frame[seq]):
                before = None
                for fr in range(start - 1, max(start - 6, -1), -1):
                    if fr in matched[gid]:
                        before = matched[gid][fr]
                        break
                after = None
                for fr in range(end + 1, end + 6):
                    if fr in matched[gid]:
                        after = matched[gid][fr]
                        break
                if before is None or after is None:
                    continue
                length = end - start + 1
                bucket = "3-9" if length < 10 else ("10-29" if length < 30 else "30+")
                for key in (bucket, "all"):
                    stats[key][0] += 1
                    stats[key][1] += int(before == after)
    rows = []
    for bucket in ["3-9", "10-29", "30+", "all"]:
        if bucket in stats:
            n, rec = stats[bucket]
            rows.append(
                {
                    "variant": label,
                    "event_length": bucket,
                    "n_events": n,
                    "recovered": rec,
                    "recovery_rate": round(rec / n, 4) if n else "",
                }
            )
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt-dir", required=True)
    ap.add_argument("--variant", action="append", required=True,
                    help="label=tracker-output-data-dir (repeatable)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    gt_per_id, gt_per_frame = parse_gt(Path(args.gt_dir))
    rows = []
    for spec in args.variant:
        label, path = spec.split("=", 1)
        pred = parse_pred(Path(path))
        rows.extend(evaluate_variant(label, gt_per_id, gt_per_frame, pred))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=["variant", "event_length", "n_events", "recovered", "recovery_rate"]
        )
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
