"""Unit tests for the reliability update math."""

import importlib.util
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "src" / "trackers" / "integrated_ocsort_embedding" / "reliability.py"

spec = importlib.util.spec_from_file_location("reliability", MODULE_PATH)
reliability = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reliability)


def test_score_trust_range():
    scores = np.array([0.3, 0.6, 0.8, 1.0])
    trust = reliability.score_trust(scores, det_thresh=0.6)
    np.testing.assert_allclose(trust, [0.0, 0.0, 0.5, 1.0])


def test_occlusion_ratio_partial_overlap():
    dets = np.array(
        [
            [0.0, 0.0, 10.0, 10.0, 0.9],
            [0.0, 5.0, 10.0, 15.0, 0.9],
        ]
    )
    ratio = reliability.occlusion_ratio(dets)
    np.testing.assert_allclose(ratio, [0.5, 0.0], atol=1e-6)


def test_reliability_alpha_and_staleness():
    trust = np.array([0.5])
    occlusion = np.array([0.2])
    r = reliability.detection_reliability(trust, occlusion)
    np.testing.assert_allclose(r, [0.4])

    alpha = reliability.alpha_from_reliability(r, 0.85, 0.99)
    np.testing.assert_allclose(alpha, [0.934])

    assert np.isclose(reliability.match_alpha(0.4, 0, 0.85, 0.99), 0.934)
    assert np.isclose(
        reliability.match_alpha(0.4, 30, 0.85, 0.99),
        0.99 - 0.14 * 0.4 * np.exp(-1.0),
    )


def test_alpha_modes_and_clipping():
    trust = np.array([0.0, 0.5, 1.0])
    np.testing.assert_allclose(
        reliability.fixed_alpha(3, 0.95), [0.95, 0.95, 0.95], atol=1e-6
    )
    # Matched-range score-only rule: same limits (0.85, 0.99) as score+occlusion.
    np.testing.assert_allclose(
        reliability.score_only_alpha(trust, 0.85, 0.99), [0.99, 0.92, 0.85]
    )
    assert reliability.clip_alpha(np.array([0.0, 0.5, 1.2])).tolist() == [0.05, 0.5, 0.99]


def test_empty_occlusion():
    ratio = reliability.occlusion_ratio(np.empty((0, 5)))
    assert ratio.shape == (0,)


def test_matched_pair_delta_is_occlusion_effect():
    trust = np.array([1.0, 0.5, 0.0])
    occ = np.array([0.5, 0.5, 0.5])
    a_score, a_occ, delta = reliability.matched_alpha_pair(trust, occ, 0.85, 0.99)
    np.testing.assert_allclose(a_score, [0.85, 0.92, 0.99])
    np.testing.assert_allclose(a_occ, [0.92, 0.955, 0.99])
    # Delta equals (alpha_max - alpha_min) * sigma * a before clipping.
    np.testing.assert_allclose(delta, 0.14 * trust * occ, atol=1e-6)
    # No occlusion -> no difference between the two adaptive variants.
    _, _, delta0 = reliability.matched_alpha_pair(trust, np.zeros(3), 0.85, 0.99)
    np.testing.assert_allclose(delta0, [0.0, 0.0, 0.0], atol=1e-6)


def test_occlusion_union_no_double_counting():
    dets = np.array(
        [
            [0.0, 0.0, 10.0, 10.0, 0.9],   # target
            [0.0, 5.0, 10.0, 15.0, 0.9],   # front, covers lower half of target
            [5.0, 5.0, 15.0, 15.0, 0.9],   # front, overlap subset of the first
        ]
    )
    union_ratio = reliability.occlusion_ratio(dets)
    sum_ratio = reliability.occlusion_ratio_sum(dets)
    # Union covers 50 of 100 px; the summed estimate double-counts 25 px.
    np.testing.assert_allclose(union_ratio[0], 0.5, atol=1e-6)
    np.testing.assert_allclose(sum_ratio[0], 0.75, atol=1e-6)
    assert union_ratio[0] < sum_ratio[0]


def test_smooth_occlusion():
    assert reliability.smooth_occlusion(None, 0.4, 0.5) == 0.4
    assert reliability.smooth_occlusion(0.2, 0.6, 0.5) == 0.4
    assert reliability.smooth_occlusion(0.2, 0.6, 0.0) == 0.6


def test_occlusion_only_alpha():
    occ = np.array([0.0, 0.5, 1.0])
    np.testing.assert_allclose(
        reliability.occlusion_only_alpha(occ, 0.85, 0.99), [0.85, 0.92, 0.99]
    )
