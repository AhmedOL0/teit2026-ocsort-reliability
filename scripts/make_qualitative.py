"""Build qualitative example panels from real frames and tracker outputs.

Selects overlap events (see recovery_metric.py for the definition) where the
variants disagree, plus one case where all fail, then renders cropped panels
showing GT boxes and the predicted identity matched to the focal GT person
for the fixed, score-only and score+occlusion variants. The occlusion value
annotated per panel is computed from GT boxes in that frame with the same
front-box rule as the tracker (bottom edge lower, area at least half), so it
is an illustration aid, not the tracker's applied coefficient.

Usage (run with the experiment venv):
    python scripts/make_qualitative.py \
        --gt-dir protocol/gt \
        --images-root ../ByteTrack_Project/datasets/MOT20/train \
        --variant fixed=.../ocsort_fixed_m/data \
        --variant score=.../ocsort_score_m/data \
        --variant scoreocc=.../ocsort_reliability_m/data \
        --out-prefix results/figures/qualitative_examples
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OFFSETS = {"MOT20-01": 216, "MOT20-02": 1393, "MOT20-03": 1204, "MOT20-05": 1659}
COLORS = {"fixed": (255, 170, 0), "score": (0, 170, 255), "scoreocc": (255, 60, 60)}


def iou_xywh(a, b):
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    iw = max(0.0, min(ax1 + aw, bx1 + bw) - max(ax1, bx1))
    ih = max(0.0, min(ay1 + ah, by1 + bh) - max(ay1, by1))
    inter = iw * ih
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


def parse_gt(gt_dir):
    per_id, per_frame = {}, {}
    for seq_dir in sorted(Path(gt_dir).iterdir()):
        if not seq_dir.is_dir():
            continue
        per_id[seq_dir.name] = defaultdict(dict)
        per_frame[seq_dir.name] = defaultdict(dict)
        for line in open(seq_dir / "gt.txt"):
            p = line.strip().split(",")
            if len(p) < 6:
                continue
            fr, gid = int(float(p[0])), int(float(p[1]))
            box = tuple(float(x) for x in p[2:6])
            per_id[seq_dir.name][gid][fr] = box
            per_frame[seq_dir.name][fr][gid] = box
    return per_id, per_frame


def parse_pred(pred_dir):
    out = {}
    for f in sorted(Path(pred_dir).glob("MOT20-*.txt")):
        frames = defaultdict(dict)
        for line in open(f):
            p = line.strip().split(",")
            if len(p) < 6:
                continue
            frames[int(float(p[0]))][int(float(p[1]))] = tuple(
                float(x) for x in p[2:6]
            )
        out[f.stem] = frames
    return out


def match_frame(gt_frame, pred_frame, thresh=0.5):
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


def gt_occlusion_union(gt_frame, gid):
    """Union front-box coverage of gid computed from GT boxes (illustration)."""
    boxes = gt_frame
    tx, ty, tw, th = boxes[gid]
    tarea = tw * th
    rects = []
    for oid, (ox, oy, ow, oh) in boxes.items():
        if oid == gid:
            continue
        if oy + oh > ty + th and ow * oh >= 0.5 * tarea:
            ix1, iy1 = max(tx, ox), max(ty, oy)
            ix2, iy2 = min(tx + tw, ox + ow), min(ty + th, oy + oh)
            if ix2 > ix1 and iy2 > iy1:
                rects.append((ix1, iy1, ix2, iy2))
    if not rects:
        return 0.0
    xs = sorted({r[0] for r in rects} | {r[2] for r in rects})
    ys = sorted({r[1] for r in rects} | {r[3] for r in rects})
    area = 0.0
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(r[0] <= cx < r[2] and r[1] <= cy < r[3] for r in rects):
                area += (xs[i + 1] - xs[i]) * (ys[j + 1] - ys[j])
    return min(1.0, area / tarea) if tarea > 0 else 0.0


def find_cases(gt_per_id, gt_per_frame, preds):
    labels = list(preds)
    matched = {}
    for lab in labels:
        matched[lab] = {}
        for seq, ids in gt_per_id.items():
            per_seq = defaultdict(dict)
            for fr, gframe in gt_per_frame[seq].items():
                m = match_frame(gframe, preds[lab].get(seq, {}).get(fr, {}))
                for gid, pid in m.items():
                    per_seq[gid][fr] = pid
            matched[lab][seq] = per_seq

    def before_after(lab, seq, gid, start, end):
        before = after = None
        for fr in range(start - 1, max(start - 6, -1), -1):
            if fr in matched[lab][seq][gid]:
                before = matched[lab][seq][gid][fr]
                break
        for fr in range(end + 1, end + 6):
            if fr in matched[lab][seq][gid]:
                after = matched[lab][seq][gid][fr]
                break
        return before, after

    found = {"scoreocc_wins": [], "fixed_wins": [], "all_fail": []}
    for seq, ids in gt_per_id.items():
        for gid, frames in ids.items():
            # overlap events for this GT id
            fr_sorted = sorted(frames)
            flags = {
                fr: any(
                    oid != gid and iou_xywh(frames[fr], ob) >= 0.25
                    for oid, ob in gt_per_frame[seq][fr].items()
                )
                for fr in fr_sorted
            }
            events, run = [], []
            for fr in fr_sorted:
                if flags[fr] and (not run or fr == run[-1] + 1):
                    run.append(fr)
                else:
                    if len(run) >= 3:
                        events.append((run[0], run[-1]))
                    run = [fr] if flags[fr] else []
            if len(run) >= 3:
                events.append((run[0], run[-1]))
            for start, end in events:
                res = {}
                ok = True
                for lab in labels:
                    b, a = before_after(lab, seq, gid, start, end)
                    if b is None or a is None:
                        ok = False
                        break
                    res[lab] = (b, a, b == a)
                if not ok:
                    continue
                case = {
                    "seq": seq,
                    "gt_id": gid,
                    "event": [start, end],
                    "length": end - start + 1,
                    "frame": end,
                    "ids": {lab: [res[lab][0], res[lab][1]] for lab in labels},
                }
                if res["scoreocc"][2] and not res["fixed"][2]:
                    found["scoreocc_wins"].append(case)
                elif res["fixed"][2] and not res["scoreocc"][2]:
                    found["fixed_wins"].append(case)
                elif not any(res[lab][2] for lab in labels):
                    found["all_fail"].append(case)
    chosen = []
    for kind in ["scoreocc_wins", "fixed_wins", "all_fail"]:
        cands = sorted(found[kind], key=lambda c: -c["length"])
        if cands:
            c = dict(cands[0])
            c["kind"] = kind
            chosen.append(c)
    return chosen


def render(images_root, gt_per_frame, preds, chosen, labels, out_prefix):
    font = ImageFont.load_default(size=22)
    small = ImageFont.load_default(size=18)
    panel_w = 640
    rows = []
    meta = []
    for case in chosen:
        seq, fr, gid = case["seq"], case["frame"], case["gt_id"]
        orig = OFFSETS[seq] + fr - 1
        img_path = Path(images_root) / seq / "img1" / f"{orig:06d}.jpg"
        img = Image.open(img_path).convert("RGB")
        gt_frame = gt_per_frame[seq][fr]
        gx, gy, gw, gh = gt_frame[gid]
        occ = gt_occlusion_union(gt_frame, gid)
        # crop around focal GT box
        cx = min(max(gx - 1.5 * gw, 0), max(img.width - panel_w, 0))
        cy = min(max(gy - 1.5 * gh, 0), max(img.height - panel_w, 0))
        crop_box = (int(cx), int(cy), int(cx + panel_w), int(cy + panel_w))
        row = []
        for lab in labels:
            panel = img.crop(crop_box).copy()
            d = ImageDraw.Draw(panel)
            m = match_frame(gt_frame, preds[lab].get(seq, {}).get(fr, {}))
            pid = m.get(gid)
            for ogid, (ox, oy, ow, oh) in gt_frame.items():
                x1, y1 = ox - cx, oy - cy
                if ogid == gid:
                    d.rectangle([x1, y1, x1 + ow, y1 + oh], outline=(0, 255, 0), width=4)
                    d.text((x1 + 2, y1 - 24), f"GT {gid}", fill=(0, 255, 0), font=small)
                else:
                    d.rectangle([x1, y1, x1 + ow, y1 + oh], outline=(120, 220, 120), width=1)
            if pid is not None:
                px, py, pw, ph = preds[lab][seq][fr][pid]
                x1, y1 = px - cx, py - cy
                col = COLORS.get(lab, (255, 255, 255))
                d.rectangle([x1, y1, x1 + pw, y1 + ph], outline=col, width=4)
                d.text((x1 + 2, y1 + ph + 4), f"pred {pid}", fill=col, font=small)
            title = f"{lab}: ids {case['ids'][lab][0]}->{case['ids'][lab][1]} occGT={occ:.2f}"
            d.rectangle([0, 0, panel_w, 26], fill=(0, 0, 0))
            d.text((6, 4), title, fill=(255, 255, 255), font=small)
            row.append(panel)
        rows.append(row)
        meta.append({**case, "orig_frame": orig, "occ_gt_union": round(occ, 4)})
    if not rows:
        raise SystemExit("no qualitative cases found")
    canvas = Image.new("RGB", (panel_w * len(labels), panel_w * len(rows)), "white")
    for r, row in enumerate(rows):
        for c, panel in enumerate(row):
            canvas.paste(panel, (c * panel_w, r * panel_w))
    out_prefix = Path(out_prefix)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out_prefix) + ".png")
    canvas.save(str(out_prefix) + ".pdf", resolution=200)
    with open(str(out_prefix) + "_cases.json", "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta, indent=2))
    print(f"wrote {out_prefix}.png / .pdf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt-dir", required=True)
    ap.add_argument("--images-root", required=True)
    ap.add_argument("--variant", action="append", required=True,
                    help="label=pred-dir; labels must include fixed, score, scoreocc")
    ap.add_argument("--out-prefix", required=True)
    args = ap.parse_args()
    gt_per_id, gt_per_frame = parse_gt(Path(args.gt_dir))
    preds = {}
    labels = []
    for spec in args.variant:
        label, path = spec.split("=", 1)
        labels.append(label)
        preds[label] = parse_pred(Path(path))
    chosen = find_cases(gt_per_id, gt_per_frame, preds)
    print(f"chosen cases: {[(c['kind'], c['seq'], c['gt_id'], c['frame']) for c in chosen]}")
    render(Path(args.images_root), gt_per_frame, preds, chosen, labels, args.out_prefix)


if __name__ == "__main__":
    main()
