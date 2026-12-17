"""Exploratory overlap-event identity recovery metric.

For each ground-truth pedestrian, an *overlap event* is a maximal run of at
least 3 consecutive frames in which the GT box overlaps another GT box with
IoU >= 0.25. An event is eligible when the pedestrian has a matched
predicted identity shortly before the event and is still present shortly
after it. Recovery means the matched predicted identity after the event is
the same as before it. Results are reported overall and by event-length
bucket. This is a custom exploratory measure, not a TrackEval metric; the
eligibility rules above define it completely.

Matching and overlap flags use NumPy IoU matrices per frame; overlap events
are computed once and shared across variants.

Usage:
    python scripts/recovery_metric.py --gt-dir protocol/gt \
        --variant fixed=path/to/ocsort_fixed_m/data \
        --variant score=path/to/ocsort_score_m/data \
        --variant scoreocc=path/to/ocsort_reliability_m/data \
        --out evidence/recovery_metric.csv
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np


def iou_matrix(a_xywh, b_xywh):
    """Pairwise IoU between two (n,4) xywh arrays -> (n,m) matrix."""
    if len(a_xywh) == 0 or len(b_xywh) == 0:
        return np.zeros((len(a_xywh), len(b_xywh)))
    a = np.asarray(a_xywh, dtype=np.float64)
    b = np.asarray(b_xywh, dtype=np.float64)
    ax1, ay1 = a[:, 0:1], a[:, 1:2]
    ax2, ay2 = ax1 + a[:, 2:3], ay1 + a[:, 3:4]
    bx1, by1 = b[None, :, 0], b[None, :, 1]
    bx2, by2 = bx1 + b[None, :, 2], by1 + b[None, :, 3]
    iw = np.maximum(0.0, np.minimum(ax2, bx2) - np.maximum(ax1, bx1))
    ih = np.maximum(0.0, np.minimum(ay2, by2) - np.maximum(ay1, by1))
    inter = iw * ih
    area_a = (ax2 - ax1) * (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)
    union = area_a + area_b - inter
    return np.where(union > 0, inter / np.maximum(union, 1e-12), 0.0)


def parse_gt(gt_dir: Path):
    """seq -> {gt_id: {frame: box}}, seq -> {frame: [(gt_id, box), ...]}"""
    per_id, per_frame = {}, {}
    for seq_dir in sorted(gt_dir.iterdir()):
        if not seq_dir.is_dir():
            continue
        seq = seq_dir.name
        per_id[seq] = defaultdict(dict)
        per_frame[seq] = defaultdict(dict)
        gt_file = seq_dir / "gt.txt"
        if not gt_file.exists():
            gt_file = seq_dir / "gt" / "gt.txt"
        if not gt_file.exists():
            continue
        for line in open(gt_file):
            p = line.strip().split(",")
            if len(p) < 6:
                continue
            frame, gid = int(float(p[0])), int(float(p[1]))
            box = tuple(float(x) for x in p[2:6])
            per_id[seq][gid][frame] = box
            per_frame[seq][frame][gid] = box
    return per_id, per_frame


def parse_pred(pred_dir: Path):
    """seq -> {frame: [(pred_id, box), ...]}"""
    out = {}
    for f in sorted(pred_dir.glob("*.txt")):
        frames = defaultdict(dict)
        for line in open(f):
            p = line.strip().split(",")
            if len(p) < 6:
                continue
            frames[int(float(p[0]))][int(float(p[1]))] = tuple(
                float(x) for x in p[2:6]
            )
        out[f.stem] = {
            fr: sorted(d.items()) for fr, d in frames.items()
        }
    return out


def compute_events(gt_per_id, gt_per_frame, min_len=3, iou_thresh=0.25):
    """seq -> gid -> [(start, end)] overlap events (computed once)."""
    events = {}
    for seq, ids in gt_per_id.items():
        events[seq] = {}
        # per-frame overlap flags via GT-GT IoU matrices
        flags = {gid: {} for gid in ids}
        for fr, gframe in gt_per_frame[seq].items():
            gids = sorted(gframe)
            if len(gids) < 2:
                continue
            boxes = np.array([gframe[g] for g in gids])
            mat = iou_matrix(boxes, boxes)
            np.fill_diagonal(mat, 0.0)
            overlapped = mat.max(axis=1) >= iou_thresh
            for gi, ov in zip(gids, overlapped):
                flags[gi][fr] = bool(ov)
        for gid, frames in ids.items():
            evs, run = [], []
            for fr in sorted(frames):
                if flags[gid].get(fr, False) and (not run or fr == run[-1] + 1):
                    run.append(fr)
                else:
                    if len(run) >= min_len:
                        evs.append((run[0], run[-1]))
                    run = [fr] if flags[gid].get(fr, False) else []
            if len(run) >= min_len:
                evs.append((run[0], run[-1]))
            events[seq][gid] = evs
    return events


def match_variant(gt_per_frame_seq, pred_seq, thresh=0.5):
    """seq-specific: gid -> {frame: pred_id} via greedy IoU matching."""
    matched = defaultdict(dict)
    for fr, gframe in gt_per_frame_seq.items():
        plist = pred_seq.get(fr, [])
        if not plist:
            continue
        gids = sorted(gframe)
        pids = [pid for pid, _ in plist]
        mat = iou_matrix(
            np.array([gframe[g] for g in gids]),
            np.array([b for _, b in plist]),
        )
        cand = np.argwhere(mat >= thresh)
        if len(cand) == 0:
            continue
        order = np.argsort(-mat[cand[:, 0], cand[:, 1]])
        used_g, used_p = set(), set()
        for idx in order:
            gi, pi = int(cand[idx][0]), int(cand[idx][1])
            if gi not in used_g and pi not in used_p:
                used_g.add(gi)
                used_p.add(pi)
                matched[gids[gi]][fr] = pids[pi]
    return matched


def evaluate_variant(label, gt_per_id, events, gt_per_frame, pred,
                     window=5, match_thresh=0.5):
    stats = defaultdict(lambda: [0, 0])  # eligible, recovered
    candidates = defaultdict(int)
    for seq, ids in gt_per_id.items():
        matched = (match_variant(gt_per_frame[seq], pred[seq], thresh=match_thresh)
                   if seq in pred else {})
        for gid, ev_list in events[seq].items():
            for (start, end) in ev_list:
                length = end - start + 1
                bucket = "short" if length < 30 else "long"
                candidates[bucket] += 1
                candidates["all"] += 1
                before = after = None
                for fr in range(start - 1, max(start - 1 - window, -1), -1):
                    if fr in matched.get(gid, {}):
                        before = matched[gid][fr]
                        break
                for fr in range(end + 1, end + 1 + window):
                    if fr in matched.get(gid, {}):
                        after = matched[gid][fr]
                        break
                if before is None or after is None:
                    continue
                for key in (bucket, "all"):
                    stats[key][0] += 1
                    stats[key][1] += int(before == after)
    rows = []
    for bucket in ["short", "long", "all"]:
        if candidates[bucket]:
            eligible, rec = stats[bucket]
            candidate_count = candidates[bucket]
            rows.append(
                {
                    "variant": label,
                    "event_length": bucket,
                    "candidate_events": candidate_count,
                    "eligible_events": eligible,
                    "recovered": rec,
                    "conditional_rate": round(rec / eligible, 6) if eligible else "",
                    "all_candidate_rate": round(rec / candidate_count, 6),
                    # Backward-compatible aliases: the old schema's event
                    # count and rate were conditional on eligibility.
                    "n_events": eligible,
                    "recovery_rate": round(rec / eligible, 4) if eligible else "",
                }
            )
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt-dir", required=True)
    ap.add_argument("--variant", action="append", required=True,
                    help="label=tracker-output-data-dir (repeatable)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--window", type=int, default=5,
                    help="frames searched before/after an event for an identity")
    ap.add_argument("--event-iou", type=float, default=0.25,
                    help="GT-GT IoU that flags an overlap frame")
    ap.add_argument("--match-iou", type=float, default=0.5,
                    help="GT-prediction IoU for greedy identity matching")
    ap.add_argument("--min-len", type=int, default=3,
                    help="minimum event length in frames")
    args = ap.parse_args()
    gt_per_id, gt_per_frame = parse_gt(Path(args.gt_dir))
    events = compute_events(gt_per_id, gt_per_frame, min_len=args.min_len,
                            iou_thresh=args.event_iou)
    total_events = sum(len(v) for seq in events.values() for v in seq.values())
    print(f"overlap events (all GT ids): {total_events}")
    rows = []
    for spec in args.variant:
        label, path = spec.split("=", 1)
        pred = parse_pred(Path(path))
        rows.extend(evaluate_variant(label, gt_per_id, events, gt_per_frame, pred,
                                     window=args.window, match_thresh=args.match_iou))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=["variant", "event_length", "candidate_events",
                           "eligible_events", "recovered", "conditional_rate",
                           "all_candidate_rate", "n_events", "recovery_rate"]
        )
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
