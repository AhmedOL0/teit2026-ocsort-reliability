"""Build a clean qualitative panel from reviewed overlap-event cases.

The selected MOT20 frame is shown once per case with only the focal GT box.
Tracker identity transitions are shown alongside it, avoiding dense overlays of
every person in these crowded scenes.
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OFFSETS = {"MOT20-01": 216, "MOT20-02": 1393, "MOT20-03": 1204, "MOT20-05": 1659}
TRACKERS = [
    ("fixed", "Fixed-rate", (191, 112, 31)),
    ("score", "Score-only", (42, 109, 154)),
    ("scoreocc", "Score + occlusion", (180, 75, 69)),
]


def font(size, bold=False):
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),
    ]
    for path in candidates:
        if path.is_file():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default(size=size)


def focused_frame(image, box, target_id, out_size=(690, 430)):
    x, y, w, h = box
    side = int(max(360, min(560, max(h * 3.2, w * 5.0))))
    cx, cy = x + w / 2, y + h / 2
    left = max(0, min(int(cx - side / 2), image.width - side))
    top = max(0, min(int(cy - side / 2), image.height - side))
    crop = image.crop((left, top, left + side, top + side)).resize(out_size, Image.Resampling.LANCZOS)
    sx, sy = out_size[0] / side, out_size[1] / side
    draw = ImageDraw.Draw(crop)
    rect = ((x - left) * sx, (y - top) * sy, (x + w - left) * sx, (y + h - top) * sy)
    draw.rectangle(rect, outline=(28, 132, 92), width=5)
    label = f"GT {target_id}"
    box_xy = (max(8, rect[0]), max(6, rect[1] - 38))
    draw.rounded_rectangle((box_xy[0] - 5, box_xy[1] - 3, box_xy[0] + 112, box_xy[1] + 32), radius=4, fill=(17, 57, 47))
    draw.text(box_xy, label, font=font(25, True), fill=(255, 255, 255))
    return crop


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images-root", default="../ByteTrack_Project/datasets/MOT20/train")
    ap.add_argument("--cases", default="results/figures/qualitative_examples_cases.json")
    ap.add_argument("--out-prefix", default="results/figures/qualitative_examples_labeled")
    args = ap.parse_args()
    root = Path(".")
    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))[:2]
    if len(cases) < 2:
        raise ValueError("the qualitative panel expects two reviewed cases")

    width, height = 1500, 1160
    margin, header_h, row_h, gap = 28, 100, 510, 20
    canvas = Image.new("RGB", (width, height), (248, 249, 250))
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 20), "Identity continuity at overlap boundaries", font=font(36, True), fill=(28, 42, 54))
    draw.text((margin, 61), "Same reference frame per case · only the focal ground-truth person is outlined", font=font(20), fill=(78, 91, 103))

    img_w, img_h = 690, 430
    outcome_x = margin + img_w + 28
    outcome_w = width - outcome_x - margin
    case_titles = {
        "scoreocc_wins": "Adaptive variants preserve the identity",
        "fixed_wins": "Fixed-rate preserves the identity",
    }

    for idx, case in enumerate(cases):
        y0 = header_h + idx * (row_h + gap)
        draw.rounded_rectangle((margin, y0, width - margin, y0 + row_h), radius=10, fill=(255, 255, 255), outline=(218, 224, 229), width=2)
        seq, frame, gid = case["seq"], int(case["frame"]), int(case["gt_id"])
        original = int(case.get("orig_frame", OFFSETS[seq] + frame - 1))
        img_path = Path(args.images_root) / seq / "img1" / f"{original:06d}.jpg"
        image = Image.open(img_path).convert("RGB")
        gtfile = root / "protocol" / "gt" / seq / "gt.txt"
        target_box = None
        with gtfile.open(encoding="utf-8") as stream:
            for line in stream:
                fields = line.strip().split(",")
                if len(fields) >= 6 and int(float(fields[0])) == frame and int(float(fields[1])) == gid:
                    target_box = tuple(float(v) for v in fields[2:6])
                    break
        if target_box is None:
            raise ValueError(f"missing GT {seq} frame {frame} identity {gid}")

        crop = focused_frame(image, target_box, gid, (img_w, img_h))
        canvas.paste(crop, (margin, y0 + 60))
        draw.text((margin + 2, y0 + 14), f"{seq} · frame {original:,} · GT identity {gid}", font=font(21, True), fill=(39, 57, 70))

        title = case_titles.get(case.get("kind"), "Identity transition across the overlap event")
        draw.text((outcome_x, y0 + 14), f"CASE {idx + 1}  ·  {title}", font=font(22, True), fill=(39, 57, 70))
        draw.text((outcome_x, y0 + 48), f"Overlap event: {int(case['length']):,} frames · ID before → ID after", font=font(17), fill=(88, 100, 111))
        table_y = y0 + 104
        col_method = outcome_x
        col_transition = outcome_x + 238
        col_status = outcome_x + 480
        draw.line((outcome_x, table_y + 31, width - margin - 12, table_y + 31), fill=(191, 199, 205), width=2)
        draw.text((col_method, table_y), "Tracker", font=font(16, True), fill=(75, 88, 98))
        draw.text((col_transition, table_y), "Identity transition", font=font(16, True), fill=(75, 88, 98))
        draw.text((col_status, table_y), "Outcome", font=font(16, True), fill=(75, 88, 98))
        for row, (key, label, color) in enumerate(TRACKERS):
            yy = table_y + 48 + row * 89
            before, after = (int(v) for v in case["ids"][key])
            stable = before == after
            draw.rounded_rectangle((outcome_x, yy, width - margin - 12, yy + 68), radius=6,
                                   fill=(246, 248, 249) if row % 2 == 0 else (255, 255, 255))
            draw.text((col_method + 10, yy + 20), label, font=font(19, True), fill=color)
            draw.text((col_transition + 14, yy + 18), f"{before}  →  {after}", font=font(23, True), fill=(33, 48, 59))
            status = "Preserved" if stable else "ID switch"
            status_color = (31, 123, 82) if stable else (170, 65, 60)
            draw.rounded_rectangle((col_status, yy + 15, width - margin - 25, yy + 54), radius=16, fill=status_color)
            draw.text((col_status + 13, yy + 23), status, font=font(16, True), fill=(255, 255, 255))

    out = Path(args.out_prefix)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out) + ".png")
    canvas.save(str(out) + ".pdf", resolution=220)
    print(f"wrote {out}.png / .pdf")


if __name__ == "__main__":
    main()
