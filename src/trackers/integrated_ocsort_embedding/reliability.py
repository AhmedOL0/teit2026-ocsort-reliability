"""Score, occlusion and gain helpers for the OC-SORT update.

Matched-range experiment (branch ``matched-range-experiment``):

- The score-only and score-plus-occlusion variants share the same gain
  limits ``[alpha_min, alpha_max]``. Score-only uses
  ``alpha = alpha_max - (alpha_max - alpha_min) * sigma`` and
  score-plus-occlusion uses the same limits with
  ``r = sigma * (1 - a)``, so the only difference between the two adaptive
  variants is the occlusion signal itself.
- ``occlusion_ratio`` computes the area covered by the union of the
  front-box intersections, so overlapping front boxes cannot double-count
  shared pixels. ``occlusion_ratio_sum`` keeps the original summed-area
  estimate for ablation and logging comparisons.
- ``match_alpha`` applies the staleness factor when enabled. The tracker
  passes ``time_since_update`` captured before updating the matched track.
"""

import numpy as np

ALPHA_FLOOR = 0.05
ALPHA_CEIL = 0.99
STALENESS_SCALE = 30.0


def _front_intersections(boxes, i):
    """Intersection rectangles of front boxes with box ``i``.

    A box is treated as potentially in front of ``i`` when its bottom edge
    lies lower in the image and its area is at least half that of ``i``.
    Returns an ``(k, 4)`` array of intersection rectangles, possibly empty.
    """
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    front = (y2 > y2[i]) & (areas >= 0.5 * areas[i])
    if not np.any(front):
        return np.empty((0, 4))
    ix1 = np.maximum(x1[i], x1[front])
    iy1 = np.maximum(y1[i], y1[front])
    ix2 = np.minimum(x2[i], x2[front])
    iy2 = np.minimum(y2[i], y2[front])
    keep = (ix2 > ix1) & (iy2 > iy1)
    if not np.any(keep):
        return np.empty((0, 4))
    return np.column_stack([ix1[keep], iy1[keep], ix2[keep], iy2[keep]])


def _union_area(rects):
    """Exact union area of axis-aligned rectangles (coordinate compression)."""
    if len(rects) == 0:
        return 0.0
    xs = np.unique(np.concatenate([rects[:, 0], rects[:, 2]]))
    ys = np.unique(np.concatenate([rects[:, 1], rects[:, 3]]))
    if len(xs) < 2 or len(ys) < 2:
        return 0.0
    cx = 0.5 * (xs[:-1] + xs[1:])
    cy = 0.5 * (ys[:-1] + ys[1:])
    covered = np.zeros((len(cy), len(cx)), dtype=bool)
    for rx1, ry1, rx2, ry2 in rects:
        covered |= (
            (cx[None, :] >= rx1) & (cx[None, :] < rx2)
            & (cy[:, None] >= ry1) & (cy[:, None] < ry2)
        )
    widths = np.diff(xs)
    heights = np.diff(ys)
    return float(np.sum(covered * heights[:, None] * widths[None, :]))


def occlusion_ratio(dets):
    """Fraction of each box covered by the union of front-box intersections."""
    n = len(dets)
    if n == 0:
        return np.zeros(0, dtype=np.float32)
    boxes = dets[:, :4]
    areas = np.maximum(0.0, boxes[:, 2] - boxes[:, 0]) * np.maximum(
        0.0, boxes[:, 3] - boxes[:, 1]
    )
    covered = np.zeros(n, dtype=np.float64)
    for i in range(n):
        covered[i] = _union_area(_front_intersections(boxes, i))
    return np.clip(covered / np.maximum(areas, 1e-6), 0.0, 1.0).astype(np.float32)


def occlusion_ratio_sum(dets):
    """Original summed-area estimate (kept for ablation and logging)."""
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


def score_only_alpha(trust, alpha_min, alpha_max):
    """Matched-range score-only rule: same limits as score-plus-occlusion."""
    return clip_alpha(alpha_max - (alpha_max - alpha_min) * trust)


def detection_reliability(trust, occlusion):
    """Score-and-occlusion weight, before the track staleness factor."""
    return trust * (1.0 - occlusion)


def alpha_from_reliability(reliability, alpha_min, alpha_max):
    return alpha_max - (alpha_max - alpha_min) * reliability


def matched_alpha_pair(trust, occlusion, alpha_min, alpha_max):
    """Return (score-only alpha, score+occlusion alpha, delta) for logging/audit.

    ``delta`` is the coefficient change caused by occlusion alone:
    ``(alpha_max - alpha_min) * sigma * a`` before clipping.
    """
    a_score = score_only_alpha(trust, alpha_min, alpha_max)
    r = detection_reliability(trust, occlusion)
    a_occ = clip_alpha(alpha_from_reliability(r, alpha_min, alpha_max))
    return a_score, a_occ, a_occ - a_score


def smooth_occlusion(previous, current, beta):
    """Temporal smoothing of a track's occlusion estimate.

    ``previous`` is the track's smoothed value from its last match (or
    ``None`` before the first match). With ``beta=0`` the current estimate
    is used unchanged.
    """
    if previous is None or beta <= 0:
        return float(current)
    return float(beta * previous + (1.0 - beta) * current)


def occlusion_only_alpha(occlusion, alpha_min, alpha_max):
    """Occlusion-only rule (ablation): gain from occlusion alone, no score."""
    return clip_alpha(alpha_from_reliability(1.0 - occlusion, alpha_min, alpha_max))


def match_alpha(reliability, time_since_update, alpha_min, alpha_max):
    """Apply staleness to a match's reliability before converting it to alpha.

    The tracker passes the matched track's pre-update ``time_since_update``.
    A stale track therefore receives a smaller reliability and a larger,
    slower-update alpha. The effect is absent when the caller disables
    staleness or passes a counter of zero.
    """
    r = reliability * np.exp(-float(time_since_update) / STALENESS_SCALE)
    return float(clip_alpha(alpha_from_reliability(r, alpha_min, alpha_max)))
