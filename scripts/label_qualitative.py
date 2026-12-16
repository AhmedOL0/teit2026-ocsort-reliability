"""Build a restrained, print-ready panel from reviewed overlap-event cases."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

OFFSETS = {"MOT20-01": 216, "MOT20-02": 1393, "MOT20-03": 1204, "MOT20-05": 1659}
TRACKERS = [("fixed", "Fixed-rate"), ("score", "Score-only"), ("scoreocc", "Score + occlusion")]


def crop_target(image, box, target_id, size=(680, 425)):
    x, y, w, h = box
    side = int(max(360, min(560, max(h * 3.2, w * 5.0))))
    cx, cy = x + w / 2, y + h / 2
    left = max(0, min(int(cx - side / 2), image.width - side))
    top = max(0, min(int(cy - side / 2), image.height - side))
    crop = image.crop((left, top, left + side, top + side)).resize(size, Image.Resampling.LANCZOS)
    sx, sy = size[0] / side, size[1] / side
    rect = ((x - left) * sx, (y - top) * sy, w * sx, h * sy)
    return crop, rect


def read_target_box(gtfile, frame, target_id):
    with gtfile.open(encoding="utf-8") as stream:
        for line in stream:
            fields = line.strip().split(",")
            if len(fields) >= 6 and int(float(fields[0])) == frame and int(float(fields[1])) == target_id:
                return tuple(float(value) for value in fields[2:6])
    raise ValueError(f"missing GT {gtfile.parent.name} frame {frame} identity {target_id}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--images-root", default="../ByteTrack_Project/datasets/MOT20/train")
    parser.add_argument("--cases", default="results/figures/qualitative_examples_cases.json")
    parser.add_argument("--out-prefix", default="results/figures/qualitative_examples_labeled")
    args = parser.parse_args()
    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))[:2]
    if len(cases) != 2:
        raise ValueError("the qualitative panel expects two reviewed cases")

    plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.titleweight": "regular"})
    fig = plt.figure(figsize=(7.16, 4.55), facecolor="white")
    outer = fig.add_gridspec(2, 1, left=0.035, right=0.985, top=0.98, bottom=0.035, hspace=0.17)
    for i, case in enumerate(cases):
        seq, frame, gid = case["seq"], int(case["frame"]), int(case["gt_id"])
        original = int(case.get("orig_frame", OFFSETS[seq] + frame - 1))
        img_path = Path(args.images_root) / seq / "img1" / f"{original:06d}.jpg"
        image = Image.open(img_path).convert("RGB")
        gtfile = Path("protocol") / "gt" / seq / "gt.txt"
        box = read_target_box(gtfile, frame, gid)
        crop, rect = crop_target(image, box, gid)

        row = outer[i].subgridspec(1, 2, width_ratios=(1.02, 1.0), wspace=0.075)
        ax_img = fig.add_subplot(row[0])
        ax_tab = fig.add_subplot(row[1])
        ax_img.imshow(crop)
        ax_img.set_title(f"{seq}   Frame {original:,}   GT {gid}", loc="left", fontsize=9, pad=5)
        ax_img.add_patch(Rectangle((rect[0], rect[1]), rect[2], rect[3], fill=False,
                                   edgecolor="#315d4a", linewidth=1.2))
        ax_img.text(rect[0], max(3, rect[1] - 17), f"GT {gid}", fontsize=7.5,
                    color="#203d31", ha="left", va="bottom",
                    bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.86, "pad": 1.2})
        ax_img.set_axis_off()

        ax_tab.set_xlim(0, 1)
        ax_tab.set_ylim(0, 1)
        ax_tab.axis("off")
        ax_tab.text(0, 0.97, f"Overlap event  ·  {int(case['length']):,} frames",
                    transform=ax_tab.transAxes, ha="left", va="top", fontsize=9)
        ax_tab.plot([0, 1], [0.82, 0.82], color="#555555", linewidth=0.65,
                    transform=ax_tab.transAxes, clip_on=False)
        ax_tab.text(0.01, 0.85, "Tracker", transform=ax_tab.transAxes, fontsize=8,
                    color="#444444", va="bottom")
        ax_tab.text(0.58, 0.85, "Identity before → after", transform=ax_tab.transAxes,
                    fontsize=8, color="#444444", va="bottom", ha="center")
        for j, (key, label) in enumerate(TRACKERS):
            yy = 0.69 - j * 0.205
            before, after = (int(v) for v in case["ids"][key])
            ax_tab.text(0.01, yy, label, transform=ax_tab.transAxes, fontsize=8.5, va="center")
            ax_tab.text(0.58, yy, f"{before}  →  {after}", transform=ax_tab.transAxes,
                        fontsize=9, va="center", ha="center")
            ax_tab.text(0.99, yy, "retained" if before == after else "switched",
                        transform=ax_tab.transAxes, fontsize=8, va="center", ha="right",
                        color="#333333")
            if j < len(TRACKERS) - 1:
                ax_tab.plot([0, 1], [yy - 0.105, yy - 0.105], color="#d1d1d1",
                            linewidth=0.45, transform=ax_tab.transAxes, clip_on=False)
        ax_tab.plot([0, 1], [0.10, 0.10], color="#555555", linewidth=0.65,
                    transform=ax_tab.transAxes, clip_on=False)

    out = Path(args.out_prefix)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out) + ".pdf", bbox_inches="tight", pad_inches=0.04)
    fig.savefig(str(out) + ".png", dpi=220, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print(f"wrote {out}.png / .pdf")


if __name__ == "__main__":
    main()
