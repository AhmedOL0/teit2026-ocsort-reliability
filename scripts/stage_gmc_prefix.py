"""Build a full-length GMC cache with candidate first-half rows and SIFT tail."""

import argparse
from pathlib import Path


LENGTHS = {"MOT20-01": 429, "MOT20-02": 2782,
           "MOT20-03": 2405, "MOT20-05": 3315}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-dir", required=True, type=Path)
    parser.add_argument("--reference-dir", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for seq, total in LENGTHS.items():
        candidate = (args.candidate_dir / f"GMC-{seq}.txt").read_text().splitlines()
        reference = (args.reference_dir / f"GMC-{seq}.txt").read_text().splitlines()
        if not candidate or len(candidate) >= total or len(reference) != total:
            raise RuntimeError(
                f"{seq}: expected a nonempty prefix shorter than {total} "
                f"and a {total}-row reference; received {len(candidate)} and {len(reference)}"
            )
        rows = candidate + reference[len(candidate):]
        (args.out / f"GMC-{seq}.txt").write_text("\n".join(rows) + "\n")
        print(seq, "prefix", len(candidate), "full", len(rows))


if __name__ == "__main__":
    main()
