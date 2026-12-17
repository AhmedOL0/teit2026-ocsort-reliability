"""
    This script is adopted from the SORT script by Alex Bewley alex@bewley.ai
"""
from __future__ import print_function

import pickle
import os
import csv

import cv2
import torch
import torchvision

import numpy as np
from . import reliability
from .association import *
from .embedding import EmbeddingComputer
from .cmc import CMCComputer


def k_previous_obs(observations, cur_age, k):
    if len(observations) == 0:
        return [-1, -1, -1, -1, -1]
    for i in range(k):
        dt = k - i
        if cur_age - dt in observations:
            return observations[cur_age - dt]
    max_age = max(observations.keys())
    return observations[max_age]


def convert_bbox_to_z(bbox):
    """
    Takes a bounding box in the form [x1,y1,x2,y2] and returns z in the form
      [x,y,s,r] where x,y is the centre of the box and s is the scale/area and r is
      the aspect ratio
    """
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = bbox[0] + w / 2.0
    y = bbox[1] + h / 2.0
    s = w * h  # scale is just area
    r = w / float(h + 1e-6)
    return np.array([x, y, s, r]).reshape((4, 1))


def convert_bbox_to_z_new(bbox):
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = bbox[0] + w / 2.0
    y = bbox[1] + h / 2.0
    return np.array([x, y, w, h]).reshape((4, 1))


def convert_x_to_bbox_new(x):
    x, y, w, h = x.reshape(-1)[:4]
    return np.array([x - w / 2, y - h / 2, x + w / 2, y + h / 2]).reshape(1, 4)


def convert_x_to_bbox(x, score=None):
    """
    Takes a bounding box in the centre form [x,y,s,r] and returns it in the form
      [x1,y1,x2,y2] where x1,y1 is the top left and x2,y2 is the bottom right
    """
    w = np.sqrt(x[2] * x[3])
    h = x[2] / w
    if score == None:
        return np.array([x[0] - w / 2.0, x[1] - h / 2.0, x[0] + w / 2.0, x[1] + h / 2.0]).reshape((1, 4))
    else:
        return np.array([x[0] - w / 2.0, x[1] - h / 2.0, x[0] + w / 2.0, x[1] + h / 2.0, score]).reshape((1, 5))


def speed_direction(bbox1, bbox2):
    cx1, cy1 = (bbox1[0] + bbox1[2]) / 2.0, (bbox1[1] + bbox1[3]) / 2.0
    cx2, cy2 = (bbox2[0] + bbox2[2]) / 2.0, (bbox2[1] + bbox2[3]) / 2.0
    speed = np.array([cy2 - cy1, cx2 - cx1])
    norm = np.sqrt((cy2 - cy1) ** 2 + (cx2 - cx1) ** 2) + 1e-6
    return speed / norm


def new_kf_process_noise(w, h, p=1 / 20, v=1 / 160):
    Q = np.diag(
        (
            (p * w) ** 2,
            (p * h) ** 2,
            (p * w) ** 2,
            (p * h) ** 2,
            (v * w) ** 2,
            (v * h) ** 2,
            (v * w) ** 2,
            (v * h) ** 2,
        )
    )
    return Q


def new_kf_measurement_noise(w, h, m=1 / 20):
    w_var = (m * w) ** 2
    h_var = (m * h) ** 2
    R = np.diag((w_var, h_var, w_var, h_var))
    return R


class KalmanBoxTracker(object):
    """
    This class represents the internal state of individual tracked objects observed as bbox.
    """

    count = 0

    def __init__(self, bbox, delta_t=3, orig=False, emb=None, alpha=0, new_kf=False):
        """
        Initialises a tracker using initial bounding box.

        """
        # define constant velocity model
        if not orig:
            from .kalmanfilter import KalmanFilterNew as KalmanFilter
        else:
            from filterpy.kalman import KalmanFilter

        self.new_kf = new_kf
        if new_kf:
            self.kf = KalmanFilter(dim_x=8, dim_z=4)
            self.kf.F = np.array(
                [
                    # x y w h x' y' w' h'
                    [1, 0, 0, 0, 1, 0, 0, 0],
                    [0, 1, 0, 0, 0, 1, 0, 0],
                    [0, 0, 1, 0, 0, 0, 1, 0],
                    [0, 0, 0, 1, 0, 0, 0, 1],
                    [0, 0, 0, 0, 1, 0, 0, 0],
                    [0, 0, 0, 0, 0, 1, 0, 0],
                    [0, 0, 0, 0, 0, 0, 1, 0],
                    [0, 0, 0, 0, 0, 0, 0, 1],
                ]
            )
            self.kf.H = np.array(
                [
                    [1, 0, 0, 0, 0, 0, 0, 0],
                    [0, 1, 0, 0, 0, 0, 0, 0],
                    [0, 0, 1, 0, 0, 0, 0, 0],
                    [0, 0, 0, 1, 0, 0, 0, 0],
                ]
            )
            _, _, w, h = convert_bbox_to_z_new(bbox).reshape(-1)
            self.kf.P = new_kf_process_noise(w, h)
            self.kf.P[:4, :4] *= 4
            self.kf.P[4:, 4:] *= 100
            # Process and measurement uncertainty happen in functions
            self.bbox_to_z_func = convert_bbox_to_z_new
            self.x_to_bbox_func = convert_x_to_bbox_new
        else:
            self.kf = KalmanFilter(dim_x=7, dim_z=4)
            self.kf.F = np.array(
                [
                    # x  y  s  r  x' y' s'
                    [1, 0, 0, 0, 1, 0, 0],
                    [0, 1, 0, 0, 0, 1, 0],
                    [0, 0, 1, 0, 0, 0, 1],
                    [0, 0, 0, 1, 0, 0, 0],
                    [0, 0, 0, 0, 1, 0, 0],
                    [0, 0, 0, 0, 0, 1, 0],
                    [0, 0, 0, 0, 0, 0, 1],
                ]
            )
            self.kf.H = np.array(
                [
                    [1, 0, 0, 0, 0, 0, 0],
                    [0, 1, 0, 0, 0, 0, 0],
                    [0, 0, 1, 0, 0, 0, 0],
                    [0, 0, 0, 1, 0, 0, 0],
                ]
            )
            self.kf.R[2:, 2:] *= 10.0
            self.kf.P[4:, 4:] *= 1000.0  # give high uncertainty to the unobservable initial velocities
            self.kf.P *= 10.0
            self.kf.Q[-1, -1] *= 0.01
            self.kf.Q[4:, 4:] *= 0.01
            self.bbox_to_z_func = convert_bbox_to_z
            self.x_to_bbox_func = convert_x_to_bbox

            # Attempt
            # self.kf.P[2, 2] = 10000
            # self.kf.R[2, 2] = 10000

        self.kf.x[:4] = self.bbox_to_z_func(bbox)

        self.time_since_update = 0
        self.id = KalmanBoxTracker.count
        KalmanBoxTracker.count += 1
        self.history = []
        self.hits = 0
        self.hit_streak = 0
        self.age = 0
        """
        NOTE: [-1,-1,-1,-1,-1] is a compromising placeholder for non-observation status, the same for the return of 
        function k_previous_obs. It is ugly and I do not like it. But to support generate observation array in a 
        fast and unified way, which you would see below k_observations = np.array([k_previous_obs(...]]), let's bear it for now.
        """
        # Used for OCR
        self.last_observation = np.array([-1, -1, -1, -1, -1])  # placeholder
        # Used to output track after min_hits reached
        self.history_observations = []
        # Used for velocity
        self.observations = dict()
        self.velocity = None
        self.delta_t = delta_t

        self.emb = emb
        self.emb_gallery = []
        if emb is not None:
            self.emb_gallery.append(np.asarray(emb, dtype=np.float32).copy())
        self.occ_smooth = None

        self.frozen = False

    def update(self, bbox):
        """
        Updates the state vector with observed bbox.
        """
        if bbox is not None:
            self.frozen = False

            if self.last_observation.sum() >= 0:  # no previous observation
                previous_box = None
                for dt in range(self.delta_t, 0, -1):
                    if self.age - dt in self.observations:
                        previous_box = self.observations[self.age - dt]
                        break
                if previous_box is None:
                    previous_box = self.last_observation
                r"""
                  Estimate the track speed direction with observations \Delta t steps away
                """
                self.velocity = speed_direction(previous_box, bbox)
            """
              Insert new observations. This is a ugly way to maintain both self.observations
              and self.history_observations. Bear it for the moment.
            """
            self.last_observation = bbox
            self.observations[self.age] = bbox
            self.history_observations.append(bbox)

            self.time_since_update = 0
            self.history = []
            self.hits += 1
            self.hit_streak += 1
            if self.new_kf:
                R = new_kf_measurement_noise(self.kf.x[2, 0], self.kf.x[3, 0])
                self.kf.update(self.bbox_to_z_func(bbox), R=R, new_kf=True)
            else:
                self.kf.update(self.bbox_to_z_func(bbox))
        else:
            self.kf.update(bbox, new_kf=self.new_kf)
            self.frozen = True

    def update_emb(self, emb, alpha=0.9, template_mode="ema", gallery_size=10):
        if template_mode == "gallery":
            descriptor = np.asarray(emb, dtype=np.float32).copy()
            self.emb_gallery.append(descriptor)
            self.emb_gallery = self.emb_gallery[-gallery_size:]
            return
        self.emb = alpha * self.emb + (1 - alpha) * emb
        self.emb /= np.linalg.norm(self.emb)

    def get_emb(self, template_mode="ema", gallery_size=10):
        if template_mode == "gallery":
            gallery = self.emb_gallery[-gallery_size:]
            if not gallery:
                return self.emb
            if len(gallery) < gallery_size:
                gallery = [gallery[0]] * (gallery_size - len(gallery)) + gallery
            return np.stack(gallery, axis=0)
        return self.emb

    def apply_affine_correction(self, affine):
        m = affine[:, :2]
        t = affine[:, 2].reshape(2, 1)
        # For OCR
        if self.last_observation.sum() > 0:
            ps = self.last_observation[:4].reshape(2, 2).T
            ps = m @ ps + t
            self.last_observation[:4] = ps.T.reshape(-1)

        # Apply to each box in the range of velocity computation
        for dt in range(self.delta_t, -1, -1):
            if self.age - dt in self.observations:
                ps = self.observations[self.age - dt][:4].reshape(2, 2).T
                ps = m @ ps + t
                self.observations[self.age - dt][:4] = ps.T.reshape(-1)

        # Also need to change kf state, but might be frozen
        self.kf.apply_affine_correction(m, t, self.new_kf)

    def predict(self):
        """
        Advances the state vector and returns the predicted bounding box estimate.
        """
        # Don't allow negative bounding boxes
        if self.new_kf:
            if self.kf.x[2] + self.kf.x[6] <= 0:
                self.kf.x[6] = 0
            if self.kf.x[3] + self.kf.x[7] <= 0:
                self.kf.x[7] = 0

            # Stop velocity, will update in kf during OOS
            if self.frozen:
                self.kf.x[6] = self.kf.x[7] = 0
            Q = new_kf_process_noise(self.kf.x[2, 0], self.kf.x[3, 0])
        else:
            if (self.kf.x[6] + self.kf.x[2]) <= 0:
                self.kf.x[6] *= 0.0
            Q = None

        self.kf.predict(Q=Q)
        self.age += 1
        if self.time_since_update > 0:
            self.hit_streak = 0
        self.time_since_update += 1
        self.history.append(self.x_to_bbox_func(self.kf.x))
        return self.history[-1]

    def get_state(self):
        """
        Returns the current bounding box estimate.
        """
        return self.x_to_bbox_func(self.kf.x)

    def mahalanobis(self, bbox):
        """Should be run after a predict() call for accuracy."""
        return self.kf.md_for_measurement(self.bbox_to_z_func(bbox))


"""
    We support multiple ways for association cost calculation, by default
    we use IoU. GIoU may have better performance in some situations. We note 
    that we hardly normalize the cost by all methods to (0,1) which may not be 
    the best practice.
"""
ASSO_FUNCS = {
    "iou": iou_batch,
    "giou": giou_batch,
    "ciou": ciou_batch,
    "diou": diou_batch,
    "ct_dist": ct_dist,
}


def recovery_combined_cost(iou_left, det_embs_left, trk_embs_left,
                           w_association_emb, aw_off, aw_param, grid_off):
    """Combined IoU + appearance cost for the recovery (OCR) round.

    Mirrors the first-round combination: cosine similarity (single
    descriptor under ``grid_off``, split-patch cosine otherwise) times the
    effective appearance weight (adaptive when ``aw_off`` is false).
    Falls back to the plain IoU matrix when embeddings are unavailable.
    """
    iou_left = np.asarray(iou_left)
    try:
        det_embs_left = np.asarray(det_embs_left)
        trk_embs_left = np.asarray(trk_embs_left)
        if det_embs_left.ndim != 2 or trk_embs_left.ndim not in (2, 3):
            return iou_left
        if det_embs_left.size == 0 or trk_embs_left.size == 0:
            return iou_left
        if grid_off:
            if trk_embs_left.ndim == 3:
                emb_sim = np.max(
                    np.einsum("nd,tkd->ntk", det_embs_left, trk_embs_left), axis=2
                )
            else:
                emb_sim = det_embs_left @ trk_embs_left.T
        else:
            emb_sim = split_cosine_dist(det_embs_left, trk_embs_left)
        if emb_sim.shape != iou_left.shape:
            return iou_left
        if aw_off:
            weighted = emb_sim * w_association_emb
        else:
            weighted = emb_sim * compute_aw_new_metric(
                emb_sim, w_association_emb, aw_param
            )
        return iou_left + weighted
    except Exception:
        return iou_left


class OCSort(object):
    def __init__(
        self,
        det_thresh,
        max_age=30,
        min_hits=3,
        iou_threshold=0.3,
        delta_t=3,
        asso_func="iou",
        inertia=0.2,
        w_association_emb=0.75,
        alpha_fixed_emb=0.95,
        alpha_min=0.85,
        alpha_max=0.99,
        aw_param=0.5,
        embedding_off=False,
        cmc_off=False,
        aw_off=False,
        new_kf_off=False,
        grid_off=False,
        update_mode="score",
        occ_mode="union",
        occ_smooth_beta=0.0,
        use_staleness=True,
        recovery_emb=False,
        log_alpha=None,
        **kwargs,
    ):
        """
        Sets key parameters for SORT
        """
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.trackers = []
        self.frame_count = 0
        self.det_thresh = det_thresh
        self.delta_t = delta_t
        self.asso_func = ASSO_FUNCS[asso_func]
        self.inertia = inertia
        self.w_association_emb = w_association_emb
        self.alpha_fixed_emb = alpha_fixed_emb
        self.alpha_min = alpha_min
        self.alpha_max = alpha_max
        self._dets_r = None
        self.aw_param = aw_param
        KalmanBoxTracker.count = 0

        args = kwargs.get("args")
        self.selective_emb = bool(getattr(args, "selective_emb", False))
        self.selective_margin = float(getattr(args, "selective_margin", 0.15))
        self.selective_log_dir = getattr(args, "log_selective", None)
        self._last_embedding_counts = (0, 0)
        self.embedding_records = []
        if self.selective_emb and embedding_off:
            raise ValueError("selective embedding requires appearance embeddings")
        if self.selective_emb and not grid_off:
            raise ValueError("selective embedding currently requires --grid_off")
        if self.selective_emb and not getattr(args, "emb_cache_off", False):
            raise ValueError("selective embedding requires --emb_cache_off")
        self.embedder = EmbeddingComputer(
            args.dataset, args.test_dataset, grid_off,
            max_batch=getattr(args, "embedding_batch_size", 128),
            cache_enabled=not getattr(args, "emb_cache_off", False),
        )
        self.cmc = CMCComputer()
        self.embedding_off = embedding_off
        self.cmc_off = cmc_off
        self.aw_off = aw_off
        self.new_kf_off = new_kf_off
        self.grid_off = grid_off
        self.template_mode = getattr(kwargs.get("args"), "template_mode", "ema")
        self.gallery_size = getattr(kwargs.get("args"), "gallery_size", 10)
        if self.template_mode == "gallery" and not self.grid_off:
            raise ValueError("gallery templates require --grid_off")
        if self.gallery_size < 1:
            raise ValueError("gallery_size must be at least 1")

        self.update_mode = update_mode
        self.occ_mode = occ_mode
        self.occ_smooth_beta = occ_smooth_beta
        self.use_staleness = use_staleness
        self.recovery_emb = recovery_emb
        self.log_alpha_dir = log_alpha
        self.alpha_log = []
        self.comp_log = []
        self._comp = None
        if self.log_alpha_dir:
            os.makedirs(self.log_alpha_dir, exist_ok=True)
        if self.selective_log_dir:
            os.makedirs(self.selective_log_dir, exist_ok=True)

    def _selective_embedding_indices(self, dets):
        """Return detections needing appearance to resolve an uncertain match.

        A detection skips extraction only when exactly one track and exactly one
        detection are above the IoU gate, and its best IoU beats the runner-up
        by the configured margin. New, unmatched and contested detections keep
        their appearance feature for association or future template updates.
        """
        count = len(dets)
        selected = np.ones(count, dtype=bool)
        if not self.trackers or count == 0:
            return np.flatnonzero(selected)
        boxes = []
        for trk in self.trackers:
            box = np.asarray(trk.get_state()[0]).reshape(-1)[:4]
            if np.isfinite(box).all():
                boxes.append(box)
        if not boxes:
            return np.flatnonzero(selected)
        similarities = iou_batch(dets[:, :4], np.asarray(boxes))
        for det_idx, row in enumerate(similarities):
            eligible = np.flatnonzero(row > self.iou_threshold)
            if len(eligible) != 1:
                continue
            best_track = int(eligible[0])
            if np.count_nonzero(similarities[:, best_track] > self.iou_threshold) != 1:
                continue
            ordered = np.sort(row)
            second = ordered[-2] if len(ordered) > 1 else 0.0
            if row[best_track] - second >= self.selective_margin:
                selected[det_idx] = False
        return np.flatnonzero(selected)

    def _compute_embeddings(self, img_numpy, dets, tag):
        count = len(dets)
        if self.embedding_off or count == 0:
            self._last_embedding_counts = (count, 0)
            return np.ones((count, 1)), np.zeros(count, dtype=bool)
        if not self.selective_emb:
            embs = self.embedder.compute_embedding(img_numpy, dets[:, :4], tag)
            self._last_embedding_counts = (count, count)
            return embs, np.ones(count, dtype=bool)
        selected = self._selective_embedding_indices(dets)
        dimension = 512
        embs = np.zeros((count, dimension), dtype=np.float32)
        embedded = np.zeros(count, dtype=bool)
        if len(selected):
            embs[selected] = self.embedder.compute_embedding(
                img_numpy, dets[selected, :4], tag
            )
            embedded[selected] = True
        return embs, embedded

    def record_embedding_frame(self, tag, seconds):
        if not self.selective_log_dir:
            return
        video, frame = tag.split(":", 1)
        detections, extracted = self._last_embedding_counts
        self.embedding_records.append(
            (video, int(frame), detections, extracted, float(seconds))
        )

    def dump_selective_log(self):
        if not self.selective_log_dir or not self.embedding_records:
            return
        path = os.path.join(self.selective_log_dir, "embedding_profile.csv")
        write_header = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(["video", "frame", "detections", "embeddings_extracted", "seconds"])
            writer.writerows(self.embedding_records)
        self.embedding_records = []

    def _occlusion_ratio(self, dets, occ_mode=None):
        mode = occ_mode or self.occ_mode
        if mode == "sum":
            return reliability.occlusion_ratio_sum(dets)
        return reliability.occlusion_ratio(dets)

    def _applied_alpha_for_match(self, det_idx, trk, dets_alpha):
        """Coefficient for a matched pair, computed BEFORE trk.update().

        Capturing ``time_since_update`` here (before the track update resets
        it to zero) makes the staleness factor active when ``use_staleness``
        is set; the original experiment called the helper after the update,
        which neutralised the factor. Temporal smoothing also happens here:
        the track's stored occlusion estimate is blended with the current
        frame's estimate. Returns ``(alpha, occlusion_used)``.
        """
        occ_use = None
        if self._comp is not None:
            occ_use = float(self._comp["occ_applied"][det_idx])
        if self.update_mode != "reliability" or self._comp is None:
            return float(dets_alpha[det_idx]), occ_use
        tsu = trk.time_since_update
        occ_use = reliability.smooth_occlusion(
            getattr(trk, "occ_smooth", None), occ_use, self.occ_smooth_beta
        )
        trk.occ_smooth = occ_use
        r = float(self._comp["sigma"][det_idx]) * (1.0 - occ_use)
        if self.use_staleness:
            alpha = reliability.match_alpha(
                r, tsu, self.alpha_min, self.alpha_max
            )
        else:
            alpha = float(
                reliability.clip_alpha(
                    reliability.alpha_from_reliability(
                        r, self.alpha_min, self.alpha_max
                    )
                )
            )
        return float(alpha), occ_use

    def _log_alpha(self, tag, dets_alpha, matched_count):
        """Record per-frame gain statistics for the activation audit."""
        if not self.log_alpha_dir:
            return
        video, frame = tag.split(":", 1)
        n = len(dets_alpha)
        adaptive = int(np.sum(np.abs(dets_alpha - self.alpha_fixed_emb) > 1e-4)) if n else 0
        mean_alpha = float(np.mean(dets_alpha)) if n else 0.0
        std_alpha = float(np.std(dets_alpha)) if n else 0.0
        min_alpha = float(np.min(dets_alpha)) if n else 0.0
        max_alpha = float(np.max(dets_alpha)) if n else 0.0
        self.alpha_log.append(
            (
                video,
                frame,
                n,
                matched_count,
                adaptive,
                mean_alpha,
                std_alpha,
                min_alpha,
                max_alpha,
            )
        )

    def _log_components(self, tag, applied_alpha, applied_occ=None):
        """Record per-matched-detection audit rows (score, occlusion, alphas)."""
        if not self.log_alpha_dir or self._comp is None:
            return
        video, frame = tag.split(":", 1)
        comp = self._comp
        for det_idx in sorted(applied_alpha):
            a_score, a_occ, delta = reliability.matched_alpha_pair(
                comp["sigma"][det_idx],
                comp["occ_applied"][det_idx],
                self.alpha_min,
                self.alpha_max,
            )
            self.comp_log.append(
                (
                    video,
                    frame,
                    int(det_idx),
                    float(comp["scores"][det_idx]),
                    float(comp["sigma"][det_idx]),
                    float(comp["occ_union"][det_idx]),
                    float(comp["occ_sum"][det_idx]),
                    float(a_score),
                    float(a_occ),
                    float(applied_alpha[det_idx]),
                    float(delta),
                    float(
                        applied_occ[det_idx]
                        if applied_occ and det_idx in applied_occ
                        else comp["occ_applied"][det_idx]
                    ),
                )
            )

    def update(self, output_results, img_tensor, img_numpy, tag):
        """
        Params:
          dets - a numpy array of detections in the format [[x1,y1,x2,y2,score],[x1,y1,x2,y2,score],...]
        Requires: this method must be called once for each frame even with empty detections (use np.empty((0, 5)) for frames without detections).
        Returns the a similar array, where the last column is the object ID.
        NOTE: The number of objects returned may differ from the number of detections provided.
        """
        if output_results is None:
            return np.empty((0, 5))
        if not isinstance(output_results, np.ndarray):
            output_results = output_results.cpu().numpy()
        self.frame_count += 1
        if output_results.shape[1] == 5:
            scores = output_results[:, 4]
            bboxes = output_results[:, :4]
        else:
            output_results = output_results
            scores = output_results[:, 4] * output_results[:, 5]
            bboxes = output_results[:, :4]  # x1y1x2y2
        dets = np.concatenate((bboxes, np.expand_dims(scores, axis=-1)), axis=1)
        remain_inds = scores > self.det_thresh
        dets = dets[remain_inds]

        # Rescale
        scale = min(img_tensor.shape[2] / img_numpy.shape[0], img_tensor.shape[3] / img_numpy.shape[1])
        dets[:, :4] /= scale

        # CMC
        if not self.cmc_off:
            transform = self.cmc.compute_affine(img_numpy, dets[:, :4], tag)
            for trk in self.trackers:
                trk.apply_affine_correction(transform)

        trust = reliability.score_trust(dets[:, 4], self.det_thresh)
        af = self.alpha_fixed_emb
        self._dets_r = None
        self._comp = None
        if self.update_mode in ("reliability", "occlusion") or self.log_alpha_dir:
            # Components needed by the adaptive rule and/or the audit log.
            occ_union = reliability.occlusion_ratio(dets)
            occ_sum = reliability.occlusion_ratio_sum(dets)
            occ_applied = occ_sum if self.occ_mode == "sum" else occ_union
            self._comp = {
                "scores": dets[:, 4].copy(),
                "sigma": trust.copy(),
                "occ_union": occ_union,
                "occ_sum": occ_sum,
                "occ_applied": occ_applied,
            }
        if self.embedding_off or self.update_mode == "fixed":
            # Fixed-rate control: every matched observation gets the same gain.
            dets_alpha = reliability.fixed_alpha(len(dets), af)
        elif self.update_mode == "score":
            # Matched-range score-only rule: same limits as score+occlusion.
            dets_alpha = reliability.score_only_alpha(
                trust, self.alpha_min, self.alpha_max
            )
        elif self.update_mode == "occlusion":
            # Ablation: gain from the occlusion estimate alone, no score term.
            dets_alpha = reliability.occlusion_only_alpha(
                self._comp["occ_applied"], self.alpha_min, self.alpha_max
            )
        elif self.update_mode == "reliability":
            # Historical flag name. Executed rule: score + current-frame occlusion.
            # With occ_smooth_beta>0 or use_staleness, matched pairs override
            # this base alpha in _applied_alpha_for_match (called pre-update).
            occ = self._comp["occ_applied"]
            self._dets_r = reliability.detection_reliability(trust, occ)
            dets_alpha = reliability.alpha_from_reliability(
                self._dets_r, self.alpha_min, self.alpha_max
            )
        else:
            raise ValueError("unknown update_mode: {}".format(self.update_mode))
        dets_alpha = reliability.clip_alpha(dets_alpha)

        # get predicted locations from existing trackers.
        trks = np.zeros((len(self.trackers), 5))
        trk_embs = []
        to_del = []
        ret = []
        for t, trk in enumerate(trks):
            pos = self.trackers[t].predict()[0]
            trk[:] = [pos[0], pos[1], pos[2], pos[3], 0]
            if np.any(np.isnan(pos)):
                to_del.append(t)
            else:
                trk_embs.append(
                    self.trackers[t].get_emb(self.template_mode, self.gallery_size)
                )
        trks = np.ma.compress_rows(np.ma.masked_invalid(trks))
        # Shape = (num_trackers, 3, 512) if grid
        trk_embs = np.array(trk_embs)
        for t in reversed(to_del):
            self.trackers.pop(t)

        # Gate against camera-corrected, current Kalman predictions so the
        # geometric ambiguity test matches the boxes used by association.
        dets_embs, embedded_mask = self._compute_embeddings(img_numpy, dets, tag)

        velocities = np.array([trk.velocity if trk.velocity is not None else np.array((0, 0)) for trk in self.trackers])
        last_boxes = np.array([trk.last_observation for trk in self.trackers])
        k_observations = np.array([k_previous_obs(trk.observations, trk.age, self.delta_t) for trk in self.trackers])

        """
            First round of association
        """
        matched, unmatched_dets, unmatched_trks = associate(
            dets,
            trks,
            dets_embs,
            trk_embs,
            self.iou_threshold,
            velocities,
            k_observations,
            self.inertia,
            self.w_association_emb,
            self.aw_off,
            self.aw_param,
            self.embedding_off,
            self.grid_off,
        )
        applied_alpha = {}
        applied_occ = {}
        for m in matched:
            alpha, occ_use = self._applied_alpha_for_match(
                int(m[0]), self.trackers[m[1]], dets_alpha
            )
            self.trackers[m[1]].update(dets[m[0], :])
            if embedded_mask[m[0]]:
                self.trackers[m[1]].update_emb(
                    dets_embs[m[0]], alpha=alpha, template_mode=self.template_mode,
                    gallery_size=self.gallery_size
                )
            applied_alpha[int(m[0])] = float(alpha)
            if occ_use is not None:
                applied_occ[int(m[0])] = float(occ_use)
        """
            Second round of associaton by OCR
        """
        if unmatched_dets.shape[0] > 0 and unmatched_trks.shape[0] > 0:
            left_dets = dets[unmatched_dets]
            left_dets_embs = dets_embs[unmatched_dets]
            left_trks = last_boxes[unmatched_trks]
            left_trks_embs = trk_embs[unmatched_trks]

            iou_left = self.asso_func(left_dets, left_trks)
            iou_left = np.array(iou_left)
            cost_left = iou_left
            if self.recovery_emb and not self.embedding_off:
                cost_left = recovery_combined_cost(
                    iou_left,
                    left_dets_embs,
                    left_trks_embs,
                    self.w_association_emb,
                    self.aw_off,
                    self.aw_param,
                    self.grid_off,
                )
            if cost_left.max() > self.iou_threshold:
                """
                NOTE: by using a lower threshold, e.g., self.iou_threshold - 0.1, you may
                get a higher performance especially on MOT17/MOT20 datasets. But we keep it
                uniform here for simplicity
                """
                rematched_indices = linear_assignment(-cost_left)

                to_remove_det_indices = []
                to_remove_trk_indices = []
                for m in rematched_indices:
                    det_ind, trk_ind = unmatched_dets[m[0]], unmatched_trks[m[1]]
                    if iou_left[m[0], m[1]] < self.iou_threshold:
                        continue
                    alpha, occ_use = self._applied_alpha_for_match(
                        int(det_ind), self.trackers[trk_ind], dets_alpha
                    )
                    self.trackers[trk_ind].update(dets[det_ind, :])
                    if embedded_mask[det_ind]:
                        self.trackers[trk_ind].update_emb(
                            dets_embs[det_ind], alpha=alpha,
                            template_mode=self.template_mode,
                            gallery_size=self.gallery_size
                        )
                    applied_alpha[int(det_ind)] = float(alpha)
                    if occ_use is not None:
                        applied_occ[int(det_ind)] = float(occ_use)
                    to_remove_det_indices.append(det_ind)
                    to_remove_trk_indices.append(trk_ind)
                unmatched_dets = np.setdiff1d(unmatched_dets, np.array(to_remove_det_indices))
                unmatched_trks = np.setdiff1d(unmatched_trks, np.array(to_remove_trk_indices))

        for m in unmatched_trks:
            self.trackers[m].update(None)

        self._log_alpha(tag, dets_alpha, len(matched))
        self._log_components(tag, applied_alpha, applied_occ)

        # create and initialise new trackers for unmatched detections
        for i in unmatched_dets:
            trk = KalmanBoxTracker(
                dets[i, :], delta_t=self.delta_t, emb=dets_embs[i], alpha=dets_alpha[i], new_kf=not self.new_kf_off
            )
            if self._comp is not None:
                trk.occ_smooth = float(self._comp["occ_applied"][i])
            self.trackers.append(trk)
        self._last_embedding_counts = (len(dets), int(embedded_mask.sum()))
        i = len(self.trackers)
        for trk in reversed(self.trackers):
            if trk.last_observation.sum() < 0:
                d = trk.get_state()[0]
            else:
                """
                this is optional to use the recent observation or the kalman filter prediction,
                we didn't notice significant difference here
                """
                d = trk.last_observation[:4]
            if (trk.time_since_update < 1) and (trk.hit_streak >= self.min_hits or self.frame_count <= self.min_hits):
                # +1 as MOT benchmark requires positive
                ret.append(np.concatenate((d, [trk.id + 1])).reshape(1, -1))
            i -= 1
            # remove dead tracklet
            if trk.time_since_update > self.max_age:
                self.trackers.pop(i)
        if len(ret) > 0:
            return np.concatenate(ret)
        return np.empty((0, 5))

    def dump_cache(self):
        self.cmc.dump_cache()
        self.embedder.dump_cache()

    def dump_alpha_log(self):
        if not self.log_alpha_dir:
            return
        if self.alpha_log:
            path = os.path.join(self.log_alpha_dir, "alpha_log.csv")
            write_header = not os.path.exists(path)
            with open(path, "a", newline="") as f:
                writer = csv.writer(f)
                if write_header:
                    writer.writerow(
                        ["video", "frame", "num_dets", "matched", "adaptive", "mean_alpha", "std_alpha", "min_alpha", "max_alpha"]
                    )
                writer.writerows(self.alpha_log)
            self.alpha_log = []
        if self.comp_log:
            path = os.path.join(self.log_alpha_dir, "component_log.csv")
            write_header = not os.path.exists(path)
            with open(path, "a", newline="") as f:
                writer = csv.writer(f)
                if write_header:
                    writer.writerow(
                        ["video", "frame", "det_index", "score", "sigma",
                         "occ_union", "occ_sum", "alpha_score", "alpha_scoreocc",
                         "alpha_applied", "delta_alpha", "occ_smooth"]
                    )
                writer.writerows(self.comp_log)
            self.comp_log = []
