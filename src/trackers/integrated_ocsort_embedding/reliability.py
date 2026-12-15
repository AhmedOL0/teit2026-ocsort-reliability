"""Score, occlusion and gain helpers for the OC-SORT update.

The module name is historical. The executed adaptive variant uses detection
score and current-frame occlusion only. ``match_alpha`` is kept for provenance:
the tracker calls it after ``time_since_update`` has been reset, so its
staleness factor is always one.
"""

import numpy as np

ALPHA_FLOOR = 0.05
ALPHA_CEIL = 0.99
STALENESS_SCALE = 30.0


def occlusion_ratio(dets):
    """Fraction of each box covered by a lower, comparable-or-larger box."""
    n = len(dets)
    if n == 0:
        return np.zeros(0, dtype=np.float32)

    boxes = dets[:, :4]
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    covered = np.zeros(n, dtype=np.float32)

    for i in range(n):
        ix1 = np.maximum(x1[i], x1)
        iy1 = np.maximum(y1[i], y1)
        ix2 = np.minimum(x2[i], x2)
        iy2 = np.minimum(y2[i], y2)
        inter = np.maximum(0.0, ix2 - ix1) * np.maximum(0.0, iy2 - iy1)
        front = (y2 > y2[i]) & (areas >= 0.5 * areas[i])
        covered[i] = inter[front].sum()

    return np.clip(covered / np.maximum(areas, 1e-6), 0.0, 1.0)


def score_trust(scores, det_thresh):
    """Normalize detection scores over the range that passes the tracker threshold."""
    scale = max(1e-6, 1.0 - det_thresh)
    return np.clip((scores - det_thresh) / scale, 0.0, 1.0)


def clip_alpha(alpha):
    return np.clip(alpha, ALPHA_FLOOR, ALPHA_CEIL)


def fixed_alpha(count, alpha_fixed):
    return np.full(count, alpha_fixed, dtype=np.float32)


def score_only_alpha(trust, alpha_fixed):
    """Score-only rule inspired by Deep OC-SORT."""
    return clip_alpha(alpha_fixed + (1.0 - alpha_fixed) * (1.0 - trust))


def detection_reliability(trust, occlusion):
    """Score-and-occlusion weight, before the track staleness factor."""
    return trust * (1.0 - occlusion)


def alpha_from_reliability(reliability, alpha_min, alpha_max):
    return alpha_max - (alpha_max - alpha_min) * reliability


def match_alpha(reliability, time_since_update, alpha_min, alpha_max):
    """Historical staleness helper.

    The tracker calls this after resetting time_since_update, so the exponent
    is zero in the executed run and this returns the base alpha.
    """
    r = reliability * np.exp(-float(time_since_update) / STALENESS_SCALE)
    return float(clip_alpha(alpha_from_reliability(r, alpha_min, alpha_max)))
