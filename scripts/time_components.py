"""Measure detector and OSNet embedding forward time per frame.

Run from the patched Deep-OC-SORT checkout with the experiment venv:

    python scripts/time_components.py --frames 214 --warmup 10

The detector cache is cleared in-memory so every frame is forwarded, and
embedding calls use suffixed tags so the embedding cache is bypassed too.
Association/tracker time is obtained separately from cold end-to-end runs
(printed FPS), not here.
"""

import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=214)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--dataset-root", default="data/MOT20/train")
    args = ap.parse_args()

    sys.path.insert(0, str(Path.cwd()))
    import dataset as ds_mod
    from external.adaptors import detector as det_mod
    from trackers.integrated_ocsort_embedding.embedding import EmbeddingComputer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    det = det_mod.Detector("yolox", "external/weights/bytetrack_ablation.pth.tar", "mot20")
    det.cache.clear()
    loader = ds_mod.get_mot_loader("mot20", False, size=(800, 1440), split="val_half", workers=2)

    frames = []  # (tag, file_name, img_shape, boxes_xyxy_scores)
    det_times = []
    it = iter(loader)
    det_iter = 0
    for _ in range(args.frames + args.warmup):
        try:
            (tensor, _img), _target, info, _id = next(it)
        except StopIteration:
            break
        _fid = info[2][0] if isinstance(info[2], (list, tuple)) else info[2]
        _fn = info[4][0] if isinstance(info[4], (list, tuple)) else info[4]
        frame_id, file_name = int(_fid), str(_fn)
        seq = file_name.split("/")[0]
        tag = f"{seq}:{frame_id}"
        t = tensor.to(device) if device == "cuda" else tensor
        torch.cuda.synchronize() if device == "cuda" else None
        t0 = time.perf_counter()
        pred = det(t, tag)
        if device == "cuda":
            torch.cuda.synchronize()
        dt = time.perf_counter() - t0
        if det_iter >= args.warmup:
            det_times.append(dt)
        det_iter += 1
        if pred is None:
            continue
        arr = pred.cpu().numpy() if hasattr(pred, "cpu") else np.asarray(pred)
        frames.append((tag, file_name, arr))

    ec = EmbeddingComputer("mot20", False, True)
    ec.cache.clear()
    ec.cache_name = ""
    emb_times, crop_counts = [], []
    timed = 0
    for tag, file_name, arr in frames:
        img = cv2.imread(str(Path(args.dataset_root) / file_name))
        if img is None or len(arr) == 0:
            continue
        scores = arr[:, 4] * (arr[:, 5] if arr.shape[1] > 5 else 1.0)
        boxes = arr[scores > 0.6][:, :4]
        if len(boxes) == 0:
            continue
        # Tracker rescales detector boxes to original image coordinates.
        scale = min(800 / img.shape[0], 1440 / img.shape[1])
        boxes = boxes / scale
        compute_emb = ec.compute_embedding
        if timed >= args.warmup:
            t0 = time.perf_counter()
            compute_emb(img, boxes, tag + "_timing")
            emb_times.append(time.perf_counter() - t0)
            crop_counts.append(len(boxes))
        else:
            compute_emb(img, boxes, tag + "_timing")
        timed += 1

    def stats(xs):
        a = np.array(xs) * 1000
        return f"mean {a.mean():.1f} ms, median {np.median(a):.1f} ms, n={len(a)}"

    print(f"device={device} frames_collected={len(frames)}")
    print(f"detector forward/frame: {stats(det_times)}")
    print(f"OSNet embedding/frame:  {stats(emb_times)} (mean crops {np.mean(crop_counts):.1f})")
    print(f"det+emb per frame: {(np.mean(det_times)+np.mean(emb_times))*1000:.1f} ms")


if __name__ == "__main__":
    main()
