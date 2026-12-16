import os
import shutil
import time

import torch
import cv2
import numpy as np

import dataset
import utils
from external.adaptors import detector
from trackers import integrated_ocsort_embedding as tracker_module


def get_main_args():
    parser = tracker_module.args.make_parser()
    parser.add_argument("--dataset", type=str, default="mot17")
    parser.add_argument("--result_folder", type=str, default="results/trackers/")
    parser.add_argument("--test_dataset", action="store_true")
    parser.add_argument("--exp_name", type=str, default="exp1")
    parser.add_argument("--min_box_area", type=float, default=10, help="filter out tiny boxes")
    parser.add_argument(
        "--aspect_ratio_thresh",
        type=float,
        default=1.6,
        help="threshold for filtering out boxes of which aspect ratio are above the given value.",
    )
    parser.add_argument(
        "--post",
        action="store_true",
        help="run post-processing linear interpolation.",
    )
    parser.add_argument("--w_assoc_emb", type=float, default=0.75, help="Combine weight for emb cost")
    parser.add_argument(
        "--alpha_fixed_emb",
        type=float,
        default=0.95,
        help="Alpha fixed for EMA embedding",
    )
    parser.add_argument(
        "--template_mode",
        type=str,
        default="ema",
        choices=["ema", "gallery"],
        help="appearance template: exponential moving average or bounded feature gallery",
    )
    parser.add_argument(
        "--gallery_size",
        type=int,
        default=10,
        help="maximum descriptors per track when template_mode=gallery",
    )
    parser.add_argument("--alpha_min", type=float, default=0.85, help="fastest EMA gain for reliable observations")
    parser.add_argument("--alpha_max", type=float, default=0.99, help="slowest EMA gain for unreliable observations")
    parser.add_argument("--emb_off", action="store_true")
    parser.add_argument("--cmc_off", action="store_true")
    parser.add_argument("--aw_off", action="store_true")
    parser.add_argument("--aw_param", type=float, default=0.5)
    parser.add_argument("--new_kf_off", action="store_true")
    parser.add_argument("--grid_off", action="store_true")
    parser.add_argument(
        "--selective_emb",
        action="store_true",
        help="extract embeddings only for ambiguous or unmatched detection candidates",
    )
    parser.add_argument(
        "--selective_margin",
        type=float,
        default=0.15,
        help="minimum IoU gap required before a geometric match skips appearance extraction",
    )
    parser.add_argument(
        "--emb_cache_off",
        action="store_true",
        help="bypass the disk/in-memory embedding cache (for real extraction timing)",
    )
    parser.add_argument(
        "--embedding_batch_size",
        type=int,
        default=128,
        help="OSNet crop batch size; use a smaller value to reduce VRAM use",
    )
    parser.add_argument(
        "--log_selective",
        type=str,
        default=None,
        help="write per-frame embedding extraction counts and elapsed time to this directory",
    )
    parser.add_argument(
        "--update_mode",
        type=str,
        default="score",
        choices=["fixed", "score", "reliability", "occlusion"],
        help="appearance update rule: constant alpha, matched-range score-only, score + current-frame occlusion (flag name is historical), or occlusion-only ablation",
    )
    parser.add_argument(
        "--occ_mode",
        type=str,
        default="union",
        choices=["union", "sum"],
        help="occlusion estimate for reliability mode and audit logs: union of front-box intersections (default) or original summed areas",
    )
    parser.add_argument(
        "--occ_smooth_beta",
        type=float,
        default=0.0,
        help="temporal smoothing for the per-track occlusion estimate in reliability mode (0 = current frame only)",
    )
    parser.add_argument(
        "--staleness_off",
        action="store_true",
        help="disable the staleness factor in reliability mode (it is captured before the track update when enabled)",
    )
    parser.add_argument(
        "--log_alpha",
        type=str,
        default=None,
        help="directory for per-frame appearance-update logs; enables the activation audit",
    )
    parser.add_argument(
        "--split",
        type=str,
        default="val_half",
        choices=["val_half", "first_half", "full"],
        help="MOT20 split: second half (default, original experiment), first half (validation), or full train sequences",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="dataloader workers (throughput only; order is sequential)",
    )
    parser.add_argument(
        "--recovery_emb",
        action="store_true",
        help="use appearance similarity in the observation-centric recovery round",
    )
    parser.add_argument(
        "--max_frames",
        type=int,
        default=0,
        help="stop after this many frames (0 = all); use only for smoke tests",
    )
    args = parser.parse_args()

    if args.dataset == "mot17":
        args.result_folder = os.path.join(args.result_folder, "MOT17-val")
    elif args.dataset == "mot20":
        args.result_folder = os.path.join(args.result_folder, "MOT20-val")
    elif args.dataset == "dance":
        args.result_folder = os.path.join(args.result_folder, "DANCE-val")
    if args.test_dataset:
        args.result_folder.replace("-val", "-test")
    return args


def main():
    np.set_printoptions(suppress=True, precision=5)
    # Set dataset and detector
    args = get_main_args()

    if args.dataset == "mot17":
        if args.test_dataset:
            detector_path = "external/weights/bytetrack_x_mot17.pth.tar"
        else:
            detector_path = "external/weights/bytetrack_ablation.pth.tar"
        size = (800, 1440)
    elif args.dataset == "mot20":
        if args.test_dataset:
            detector_path = "external/weights/bytetrack_x_mot20.tar"
            size = (896, 1600)
        else:
            # The MOT20 val split is held out for the MOT17 ablation checkpoint:
            # that checkpoint was trained on CrowdHuman + MOT17 half-train only.
            # Do not use the in-sample MOT20 checkpoint for the held-out claim.
            detector_path = "external/weights/bytetrack_ablation.pth.tar"
            size = (800, 1440)
    elif args.dataset == "dance":
        # Same model for test and validation
        detector_path = "external/weights/bytetrack_dance_model.pth.tar"
        size = (800, 1440)
    else:
        raise RuntimeError("Need to update paths for detector for extra datasets.")
    det = detector.Detector("yolox", detector_path, args.dataset)
    loader = dataset.get_mot_loader(args.dataset, args.test_dataset, size=size, split=args.split, workers=args.workers)

    # Set up tracker
    oc_sort_args = dict(
        args=args,
        det_thresh=args.track_thresh,
        iou_threshold=args.iou_thresh,
        asso_func=args.asso,
        delta_t=args.deltat,
        inertia=args.inertia,
        w_association_emb=args.w_assoc_emb,
        alpha_fixed_emb=args.alpha_fixed_emb,
        alpha_min=args.alpha_min,
        alpha_max=args.alpha_max,
        embedding_off=args.emb_off,
        cmc_off=args.cmc_off,
        aw_off=args.aw_off,
        aw_param=args.aw_param,
        new_kf_off=args.new_kf_off,
        grid_off=args.grid_off,
        update_mode=args.update_mode,
        occ_mode=args.occ_mode,
        occ_smooth_beta=args.occ_smooth_beta,
        use_staleness=not args.staleness_off,
        recovery_emb=args.recovery_emb,
        log_alpha=args.log_alpha,
    )
    tracker = tracker_module.ocsort.OCSort(**oc_sort_args)
    results = {}
    frame_count = 0
    total_time = 0
    folder = os.path.join(args.result_folder, args.exp_name, "data")
    os.makedirs(folder, exist_ok=True)

    # See __getitem__ of dataset.MOTDataset
    for (img, np_img), label, info, idx in loader:
        # Frame info
        frame_id = info[2].item()
        video_name = info[4][0].split("/")[0]

        # Hacky way to skip SDP and DPM when testing
        if "FRCNN" not in video_name and args.dataset == "mot17":
            continue
        tag = f"{video_name}:{frame_id}"
        if video_name not in results:
            results[video_name] = []
        img = img.cuda()

        # Initialize tracker on first frame of a new video
        print(f"Processing {video_name}:{frame_id}\r", end="")
        if frame_id == 1:
            print(f"Initializing tracker for {video_name}")
            print(f"Time spent: {total_time:.3f}, FPS {frame_count / (total_time + 1e-9):.2f}")
            tracker.dump_alpha_log()
            tracker.dump_selective_log()
            tracker.dump_cache()
            # Flush completed sequences so a timeout does not lose them.
            for name, res in results.items():
                if name == video_name:
                    continue
                utils.write_results_no_score(os.path.join(folder, f"{name}.txt"), res)
            tracker = tracker_module.ocsort.OCSort(**oc_sort_args)

        start_time = time.time()

        # Nx5 of (x1, y1, x2, y2, conf), pass in tag for caching
        pred = det(img, tag)
        if pred is None:
            continue
        # Nx5 of (x1, y1, x2, y2, ID)
        targets = tracker.update(pred, img, np_img[0].numpy(), tag)
        tracker.record_embedding_frame(tag, time.time() - start_time)
        tlwhs, ids = utils.filter_targets(targets, args.aspect_ratio_thresh, args.min_box_area)

        total_time += time.time() - start_time
        frame_count += 1

        results[video_name].append((frame_id, tlwhs, ids))

        if args.max_frames and frame_count >= args.max_frames:
            break

    print(f"Time spent: {total_time:.3f}, FPS {frame_count / (total_time + 1e-9):.2f}")
    # Save detector results
    det.dump_cache()
    tracker.dump_alpha_log()
    tracker.dump_selective_log()
    tracker.dump_cache()

    # Save for all sequences
    folder = os.path.join(args.result_folder, args.exp_name, "data")
    os.makedirs(folder, exist_ok=True)
    for name, res in results.items():
        result_filename = os.path.join(folder, f"{name}.txt")
        utils.write_results_no_score(result_filename, res)
    print(f"Finished, results saved to {folder}")
    if args.post:
        post_folder = os.path.join(args.result_folder, args.exp_name + "_post")
        pre_folder = os.path.join(args.result_folder, args.exp_name)
        if os.path.exists(post_folder):
            print(f"Overwriting previous results in {post_folder}")
            shutil.rmtree(post_folder)
        shutil.copytree(pre_folder, post_folder)
        post_folder_data = os.path.join(post_folder, "data")
        utils.dti(post_folder_data, post_folder_data)
        print(f"Linear interpolation post-processing applied, saved to {post_folder_data}.")


def draw(name, pred, i):
    pred = pred.cpu().numpy()
    name = os.path.join("data/mot/train", name)
    img = cv2.imread(name)
    for s in pred:
        p = np.round(s[:4]).astype(np.int32)
        cv2.rectangle(img, (p[0], p[1]), (p[2], p[3]), (255, 0, 0), 3)
    for s in pred:
        p = np.round(s[:4]).astype(np.int32)
        cv2.putText(
            img,
            str(int(round(s[4], 2) * 100)),
            (p[0] + 20, p[1] + 20),
            cv2.FONT_HERSHEY_PLAIN,
            2,
            (0, 0, 255),
            thickness=3,
        )
    cv2.imwrite(f"debug/{i}.png", img)


if __name__ == "__main__":
    main()
