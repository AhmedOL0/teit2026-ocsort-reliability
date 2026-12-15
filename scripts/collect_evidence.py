"""Write the checksum table for the checkpoints, cache and half-split GT."""

import argparse
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--deep-ocsort",
        type=Path,
        default=ROOT.parent / "Deep-OC-SORT",
        help="Path to the patched Deep-OC-SORT checkout",
    )
    parser.add_argument(
        "--trackeval",
        type=Path,
        default=ROOT.parent / "TrackEval",
        help="Path to the TrackEval checkout",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "evidence",
        help="Folder for checksums.txt",
    )
    return parser.parse_args()


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    args = parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    files = [
        ("detector_cache", args.deep_ocsort / "cache" / "det_bytetrack_ablation.pkl"),
        ("detector_mot17", args.deep_ocsort / "external" / "weights" / "bytetrack_ablation.pth.tar"),
        ("reid_osnet_msmt17", args.deep_ocsort / "external" / "weights" / "osnet_x1_0_msmt17.pth"),
        (
            "seqmap_mot20",
            args.trackeval / "data" / "gt" / "mot_challenge" / "seqmaps" / "MOT20-train.txt",
        ),
    ]
    for seq in ["MOT20-01", "MOT20-02", "MOT20-03", "MOT20-05"]:
        files.append(
            (
                f"gt_{seq}",
                args.trackeval
                / "data"
                / "gt"
                / "mot_challenge"
                / "MOT20-train"
                / seq
                / "gt"
                / "gt.txt",
            )
        )

    with (args.out / "checksums.txt").open("w", encoding="utf-8") as handle:
        handle.write("name,sha256,path\n")
        for name, path in files:
            value = sha256(path) if path.exists() else "MISSING"
            handle.write(f"{name},{value},{path}\n")

    print("wrote", args.out / "checksums.txt")


if __name__ == "__main__":
    main()
