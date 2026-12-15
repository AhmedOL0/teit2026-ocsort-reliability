"""Integration test: applied EMA coefficient inside the real tracker update.

Stubs replace the OSNet embedder and CMC so the test exercises association,
template update and component logging without checkpoints. It verifies that
the coefficient computed from score/occlusion is the coefficient actually
applied to the matched track template (the call-order property the original
staleness bug violated), for both the score-only and score+occlusion modes
under the matched ranges.

Skipped automatically when torch/cv2 are unavailable (e.g. lightweight CI).
"""

import csv
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("cv2")
pytest.importorskip("torchvision")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trackers.integrated_ocsort_embedding import ocsort as occ_module  # noqa: E402
from trackers.integrated_ocsort_embedding import reliability  # noqa: E402


def _emb_for_box(box):
    v = np.array(
        [1.0, box[0] / 1000.0, box[1] / 1000.0, (box[2] - box[0]) / 1000.0],
        dtype=np.float64,
    )
    return v / np.linalg.norm(v)


class StubEmbedder:
    def __init__(self, *args, **kwargs):
        pass

    def compute_embedding(self, img, boxes, tag):
        boxes = np.asarray(boxes, dtype=np.float64)
        if len(boxes) == 0:
            return np.ones((0, 4), dtype=np.float32)
        return np.array([_emb_for_box(b) for b in boxes], dtype=np.float32)

    def dump_cache(self):
        pass


class StubCMC:
    def __init__(self, *args, **kwargs):
        pass

    def compute_affine(self, img, bbox, tag):
        return np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32)

    def dump_cache(self):
        pass


def _make_tracker(monkeypatch, tmp_path, update_mode, **extra):
    monkeypatch.setattr(occ_module, "EmbeddingComputer", StubEmbedder)
    monkeypatch.setattr(occ_module, "CMCComputer", StubCMC)
    args = SimpleNamespace(dataset="mot20", test_dataset=False)
    kwargs = dict(
        det_thresh=0.6,
        args=args,
        embedding_off=False,
        cmc_off=False,
        grid_off=True,
        update_mode=update_mode,
        occ_mode="union",
        alpha_min=0.85,
        alpha_max=0.99,
        use_staleness=False,
        log_alpha=str(tmp_path / "logs"),
    )
    kwargs.update(extra)
    return occ_module.OCSort(**kwargs)


def _run_two_frames(tracker):
    tensor = torch.zeros(1, 3, 480, 640)
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    frame1 = np.array(
        [
            [100.0, 100.0, 160.0, 260.0, 0.9],
            [300.0, 100.0, 360.0, 260.0, 0.9],
        ]
    )
    tracker.update(frame1, tensor, img, "MOT20-01:1")
    emb_a1 = _emb_for_box(frame1[0, :4])
    track_a = next(
        trk for trk in tracker.trackers if np.allclose(trk.emb, emb_a1)
    )
    emb_before = track_a.emb.copy()
    # Frame 2: target box matched again (score 0.8, sigma 0.5); a lower,
    # half-covering front box overlaps its lower half (union occlusion 0.5).
    frame2 = np.array(
        [
            [104.0, 100.0, 164.0, 260.0, 0.8],
            [104.0, 180.0, 164.0, 340.0, 0.9],
            [300.0, 100.0, 360.0, 260.0, 0.9],
        ]
    )
    tracker.update(frame2, tensor, img, "MOT20-01:2")
    return track_a, emb_before


def _expected_applied(update_mode):
    sigma = 0.5  # score 0.8 with det_thresh 0.6
    occ = 0.5
    a_score, a_occ, delta = reliability.matched_alpha_pair(
        np.array([sigma]), np.array([occ]), 0.85, 0.99
    )
    return (float(a_occ[0]), float(delta[0])) if update_mode == "reliability" else (
        float(a_score[0]),
        float(delta[0]),
    )


@pytest.mark.parametrize("update_mode", ["reliability", "score"])
def test_applied_alpha_matches_template_update(monkeypatch, tmp_path, update_mode):
    tracker = _make_tracker(monkeypatch, tmp_path, update_mode)
    track_a, emb_before = _run_two_frames(tracker)
    expected_alpha, _ = _expected_applied(update_mode)

    det2 = np.array([104.0, 100.0, 164.0, 260.0])
    new_emb = _emb_for_box(det2)
    expected = expected_alpha * emb_before + (1 - expected_alpha) * new_emb
    expected = expected / np.linalg.norm(expected)
    np.testing.assert_allclose(track_a.emb, expected, atol=1e-5)

    # The component log records the same applied coefficient for this match.
    tracker.dump_alpha_log()
    comp_path = tmp_path / "logs" / "component_log.csv"
    assert comp_path.exists()
    rows = list(csv.DictReader(open(comp_path)))
    row = next(r for r in rows if r["frame"] == "2" and r["det_index"] == "0")
    assert float(row["alpha_applied"]) == pytest.approx(expected_alpha, abs=1e-6)
    assert float(row["occ_union"]) == pytest.approx(0.5, abs=1e-6)
    assert float(row["sigma"]) == pytest.approx(0.5, abs=1e-6)


def _staleness_scenario(monkeypatch, tmp_path, use_staleness):
    tracker = _make_tracker(
        monkeypatch,
        tmp_path,
        "reliability",
        occ_smooth_beta=0.5,
        use_staleness=use_staleness,
    )
    tensor = torch.zeros(1, 3, 480, 640)
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    frame = np.array([[100.0, 100.0, 160.0, 260.0, 0.9]])
    tracker.update(frame, tensor, img, "MOT20-01:1")
    track_a = tracker.trackers[0]
    other = np.array([[400.0, 100.0, 460.0, 260.0, 0.9]])
    for fr in range(2, 6):
        tracker.update(other, tensor, img, f"MOT20-01:{fr}")
    emb_before = track_a.emb.copy()
    frame6 = np.array(
        [
            [104.0, 100.0, 164.0, 260.0, 0.8],
            [104.0, 180.0, 164.0, 340.0, 0.9],
            [400.0, 100.0, 460.0, 260.0, 0.9],
        ]
    )
    tracker.update(frame6, tensor, img, "MOT20-01:6")
    tracker.dump_alpha_log()
    rows = list(csv.DictReader(open(tmp_path / "logs" / "component_log.csv")))
    row = next(r for r in rows if r["frame"] == "6" and r["det_index"] == "0")
    return track_a, emb_before, row


def test_staleness_captured_pre_update_with_smoothing(monkeypatch, tmp_path):
    # Creation occlusion is 0 (single box); frame-6 occlusion is 0.5, so the
    # smoothed value with beta=0.5 is 0.25. Base alpha (no staleness):
    # sigma=0.5, r = 0.5*(1-0.25)=0.375 -> 0.99-0.14*0.375 = 0.9375.
    base_alpha = 0.9375

    track_off, emb_before_off, row_off = _staleness_scenario(
        monkeypatch, tmp_path / "off", use_staleness=False
    )
    assert float(row_off["occ_smooth"]) == pytest.approx(0.25, abs=1e-6)
    assert float(row_off["alpha_applied"]) == pytest.approx(base_alpha, abs=1e-6)

    track_on, emb_before_on, row_on = _staleness_scenario(
        monkeypatch, tmp_path / "on", use_staleness=True
    )
    applied_on = float(row_on["alpha_applied"])
    # Staleness captured before the update reset must move the coefficient
    # away from the no-staleness base value (towards slower updating).
    assert applied_on > base_alpha + 0.001
    det6 = np.array([104.0, 100.0, 164.0, 260.0])
    expected = applied_on * emb_before_on + (1 - applied_on) * _emb_for_box(det6)
    expected = expected / np.linalg.norm(expected)
    np.testing.assert_allclose(track_on.emb, expected, atol=1e-5)


def test_recovery_combined_cost():
    iou = np.array([[0.1, 0.4]])
    det_embs = np.array([[1.0, 0.0]])
    trk_embs = np.array([[1.0, 0.0], [0.0, 1.0]])
    fixed = occ_module.recovery_combined_cost(iou, det_embs, trk_embs, 0.75, True, 0.5, True)
    np.testing.assert_allclose(fixed, [[0.85, 0.4]])
    adaptive = occ_module.recovery_combined_cost(iou, det_embs, trk_embs, 0.75, False, 0.5, True)
    # Row margin bonus (capped at aw_param=0.5, halved) lifts the weight to 1.0.
    np.testing.assert_allclose(adaptive, [[1.1, 0.4]])
    empty = occ_module.recovery_combined_cost(
        iou, np.ones((0, 4)), trk_embs, 0.75, True, 0.5, True
    )
    np.testing.assert_allclose(empty, iou)
