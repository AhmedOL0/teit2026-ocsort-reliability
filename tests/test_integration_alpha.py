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


def _make_tracker(monkeypatch, tmp_path, update_mode):
    monkeypatch.setattr(occ_module, "EmbeddingComputer", StubEmbedder)
    monkeypatch.setattr(occ_module, "CMCComputer", StubCMC)
    args = SimpleNamespace(dataset="mot20", test_dataset=False)
    return occ_module.OCSort(
        det_thresh=0.6,
        args=args,
        embedding_off=False,
        cmc_off=False,
        grid_off=True,
        update_mode=update_mode,
        occ_mode="union",
        alpha_min=0.85,
        alpha_max=0.99,
        log_alpha=str(tmp_path / "logs"),
    )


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
