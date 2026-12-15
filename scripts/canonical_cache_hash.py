"""Compute a deterministic SHA-256 hash over a detector cache pickle."""

import argparse
import hashlib
import pickle

import numpy as np
import torch


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=argparse.FileType("rb"), help="Detector cache pickle")
    return parser.parse_args()


def main():
    args = parse_args()
    cache = pickle.load(args.cache)

    digest = hashlib.sha256()
    for key in sorted(cache):
        value = cache[key]
        array = value.detach().cpu().numpy() if torch.is_tensor(value) else np.asarray(value)
        digest.update(key.encode("utf-8"))
        digest.update(str(array.shape).encode("utf-8"))
        digest.update(str(array.dtype).encode("utf-8"))
        digest.update(array.tobytes())

    print(f"entries={len(cache)}")
    print(f"canonical_sha256={digest.hexdigest()}")


if __name__ == "__main__":
    main()
