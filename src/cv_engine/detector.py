"""Offline-first visual detector used by the VitalMoment prototype.

The detector deliberately contains no workflow decisions. It only extracts raw visual
measurements which are converted to observations by StateBuilder.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np


@dataclass(frozen=True)
class DetectorConfig:
    detector_id: str = "hsv_skin_guard_v3"
    threshold_set: str = "v3_skin_guard"
    min_red_pixels: int = 250
    wound_presence_pct: float = 0.75
    blue_hue_low: int = 90
    blue_hue_high: int = 140

    # --- ROI lock-on settings ---
    # Expansion factor applied to the last-known wound bbox to form the search ROI.
    roi_expand_factor: float = 2.5
    # How many consecutive misses before we reset the ROI and scan the full frame.
    roi_miss_limit: int = 8

    # --- Temporal bbox smoothing ---
    # EMA alpha for bbox coordinates. Lower = smoother but slower to react.
    bbox_ema_alpha: float = 0.35


class HSVBleedingDetector:
    """Detect staged blood/red regions and a blue dressing prop with OpenCV only."""

    def __init__(self, config: Optional[DetectorConfig] = None):
        self.config = config or DetectorConfig()
        # --- ROI lock-on state ---
        self._last_bbox: Optional[Tuple[int, int, int, int]] = None  # (x, y, w, h)
        self._consecutive_misses: int = 0
        # --- Temporal smoothing state ---
        self._smooth_bbox: Optional[List[float]] = None  # [x, y, w, h] as floats
        # --- Pre-allocated kernels and bounds ---
        self._open_kernel = np.ones((3, 3), np.uint8)
        self._close_kernel = np.ones((7, 7), np.uint8)
        self._blue_low = np.array([self.config.blue_hue_low, 80, 40], dtype=np.uint8)
        self._blue_high = np.array([self.config.blue_hue_high, 255, 255], dtype=np.uint8)

    def _compute_roi(self, frame_h: int, frame_w: int) -> Optional[Tuple[int, int, int, int]]:
        """Return (x, y, w, h) of the ROI to search, or None for full-frame."""
        if self._last_bbox is None:
            return None
        lx, ly, lw, lh = self._last_bbox
        cx, cy = lx + lw / 2.0, ly + lh / 2.0
        expand = self.config.roi_expand_factor
        rw = int(lw * expand)
        rh = int(lh * expand)
        rx = max(0, int(cx - rw / 2.0))
        ry = max(0, int(cy - rh / 2.0))
        rw = min(rw, frame_w - rx)
        rh = min(rh, frame_h - ry)
        if rw < 20 or rh < 20:
            return None
        return (rx, ry, rw, rh)

    def _smooth(self, bbox: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
        """Apply exponential moving average to stabilise the bounding box."""
        raw = [float(v) for v in bbox]
        alpha = self.config.bbox_ema_alpha
        if self._smooth_bbox is None:
            self._smooth_bbox = raw
        else:
            self._smooth_bbox = [alpha * r + (1 - alpha) * s for r, s in zip(raw, self._smooth_bbox)]
        return tuple(int(round(v)) for v in self._smooth_bbox)  # type: ignore[return-value]

    def detect(self, frame: np.ndarray) -> Dict[str, Any]:
        if frame is None or frame.ndim != 3:
            raise ValueError("frame must be a BGR image with shape (H, W, 3)")

        full_h, full_w = frame.shape[:2]
        full_total_pixels = float(full_h * full_w)

        # --- ROI selection -------------------------------------------------------
        roi_rect = self._compute_roi(full_h, full_w)
        if roi_rect is not None:
            rx, ry, rw, rh = roi_rect
            search_frame = frame[ry:ry + rh, rx:rx + rw]
            roi_offset = (rx, ry)
        else:
            search_frame = frame
            roi_offset = (0, 0)

        h, w = search_frame.shape[:2]
        total_pixels = float(h * w)
        hsv = cv2.cvtColor(search_frame, cv2.COLOR_BGR2HSV)
        ycrcb = cv2.cvtColor(search_frame, cv2.COLOR_BGR2YCrCb)
        bf = search_frame[:, :, 0].astype(np.float32)
        gf = search_frame[:, :, 1].astype(np.float32)
        rf = search_frame[:, :, 2].astype(np.float32)

        # A plain HSV red threshold is too permissive for skin. In particular, normal
        # warm skin can fall inside H=0..12 and produce enormous false wound regions.
        # Keep HSV as the first gate, then require red dominance and local contrast.
        h_ch = hsv[:, :, 0]
        s_ch = hsv[:, :, 1]
        v_ch = hsv[:, :, 2]
        red_hue = (h_ch <= 12) | (h_ch >= 168)
        red_excess = rf - ((gf + bf) * 0.5)
        red_minus_green = rf - gf
        red_minus_blue = rf - bf
        local_red_excess = red_excess - cv2.GaussianBlur(red_excess, (0, 0), 7)

        # --- Tighter thresholds to reduce false positives from skin ---------------
        broad_red = (
            red_hue
            & (s_ch >= 70)
            & (v_ch >= 40)
            & (red_minus_green >= 40)   # balanced: rejects skin, keeps blood
            & (red_minus_blue >= 48)    # balanced: rejects skin, keeps blood
            & (red_excess >= 58)        # balanced: rejects skin, keeps blood
        )

        # Approximate skin mask. It is NOT used to blanket-reject blood, because fresh
        # blood on skin can share some skin chroma. It is used only when a red component
        # is diffuse and skin-like rather than locally distinct.
        cr_ch = ycrcb[:, :, 1]
        cb_ch = ycrcb[:, :, 2]
        skin = (
            (cr_ch >= 135) & (cr_ch <= 180)
            & (cb_ch >= 85) & (cb_ch <= 135)
        )

        candidate = ((broad_red & (local_red_excess >= 5)).view(np.uint8)) * 255
        candidate = cv2.morphologyEx(candidate, cv2.MORPH_OPEN, self._open_kernel)
        candidate = cv2.morphologyEx(candidate, cv2.MORPH_CLOSE, self._close_kernel)

        # --- Minimum contour area: ignore noise below 0.05% of search region -----
        min_contour_area = max(float(self.config.min_red_pixels), total_pixels * 0.0005)

        # Select a coherent wound-like component. Large diffuse skin regions are rejected;
        # compact, strongly red/local-contrast regions remain eligible.
        contours, _ = cv2.findContours(candidate, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        best = None
        best_contour = None
        best_score = -1.0
        for contour in contours:
            area = float(cv2.contourArea(contour))
            if area < min_contour_area:
                continue
            x, y, bw, bh = cv2.boundingRect(contour)
            # Evaluate on tight bounding-box slice instead of full-frame allocation.
            comp = np.zeros((bh, bw), dtype=np.uint8)
            cv2.drawContours(comp, [contour], -1, 255, -1, offset=(-x, -y))
            pix = comp > 0
            pix_count = max(1, int(np.count_nonzero(pix)))
            skin_roi = skin[y:y + bh, x:x + bw]
            skin_fraction = float(np.count_nonzero(skin_roi & pix)) / pix_count
            mean_excess = float(np.mean(red_excess[y:y + bh, x:x + bw][pix]))
            mean_local = float(np.mean(local_red_excess[y:y + bh, x:x + bw][pix]))
            mean_sat = float(np.mean(s_ch[y:y + bh, x:x + bw][pix]))
            area_pct = area / total_pixels * 100.0

            # Normal skin tends to be broad, low-local-contrast and skin-dominant.
            # A compact red region with strong red excess/local contrast is retained.
            strong_blood = mean_excess >= 75.0 and mean_local >= 7.0
            diffuse_skin = skin_fraction >= 0.75 and mean_local < 12.0 and mean_excess < 85.0
            too_large = area_pct > 20.0  # was 45.0 — lowered to reject unreasonably large regions
            if diffuse_skin or too_large:
                continue

            # Score favors red dominance and local contrast, with a mild compactness term.
            perimeter = max(float(cv2.arcLength(contour, True)), 1.0)
            compactness = min(1.0, (4.0 * np.pi * area) / (perimeter * perimeter))
            score = (
                min(2.0, mean_excess / 55.0)
                + min(2.0, mean_local / 12.0)
                + min(1.0, mean_sat / 140.0)
                + compactness
            )
            if strong_blood:
                score += 1.0
            if skin_fraction > 0.65:
                score -= 0.5

            if score > best_score:
                best_score = score
                best = (x, y, bw, bh, area, mean_excess, mean_local, skin_fraction, strong_blood)
                best_contour = contour

        if best is not None and best_contour is not None:
            x, y, bw, bh, area, mean_excess, mean_local, skin_fraction, strong_blood = best
            # Only expose the winning component as the blood mask. This prevents unrelated
            # red facial/background pixels from inflating blood_pixels_pct.
            blood_mask = np.zeros_like(candidate)
            cv2.drawContours(blood_mask, [best_contour], -1, 255, -1)

            # --- Translate bbox back to full-frame coordinates --------------------
            abs_x = x + roi_offset[0]
            abs_y = y + roi_offset[1]
            raw_bbox = (abs_x, abs_y, bw, bh)

            # --- Apply temporal smoothing -----------------------------------------
            blood_bbox = self._smooth(raw_bbox)

            blood_area = area
            evidence = max(0.0, min(1.0, 0.45 * min(1.0, mean_excess / 100.0) + 0.35 * min(1.0, mean_local / 20.0) + 0.20 * min(1.0, mean_sat / 180.0)))
            confidence = 0.35 + 0.60 * evidence
            if skin_fraction > 0.70 and not strong_blood:
                confidence *= 0.65

            # --- Update ROI lock-on state only when a real wound is present ------
            if blood_area >= self.config.min_red_pixels and (area / full_total_pixels * 100.0) >= self.config.wound_presence_pct and confidence >= 0.45:
                self._last_bbox = blood_bbox
                self._consecutive_misses = 0
        else:
            blood_mask = np.zeros((0, 0), dtype=np.uint8)
            blood_bbox = None
            blood_area = 0.0
            confidence = 0.20

            # --- ROI miss tracking ------------------------------------------------
            self._consecutive_misses += 1
            if self._consecutive_misses >= self.config.roi_miss_limit:
                # Too many misses — reset to full-frame scanning
                self._last_bbox = None
                self._smooth_bbox = None
                self._consecutive_misses = 0

        # blood_pct relative to the *full frame* for consistent thresholding
        blood_pct = (float(cv2.countNonZero(blood_mask)) / full_total_pixels) * 100.0 if blood_mask.size else 0.0
        wound_present = bool(
            blood_bbox
            and blood_area >= self.config.min_red_pixels
            and blood_pct >= self.config.wound_presence_pct
            and confidence >= 0.45
        )

        # Blue/green staged cloth. We measure overlap against the selected wound box,
        # or against _last_bbox if the cloth completely occluded the red wound.
        blue_mask = cv2.inRange(hsv, self._blue_low, self._blue_high)
        cloth_overlap_pct = 0.0
        check_bbox = blood_bbox or self._last_bbox
        if check_bbox:
            bx, by, bbw, bbh = check_bbox
            # Translate back to search-frame coordinates for the overlap check
            local_bx = bx - roi_offset[0]
            local_by = by - roi_offset[1]
            roi = blue_mask[max(0, local_by):min(h, local_by + bbh), max(0, local_bx):min(w, local_bx + bbw)]
            if roi.size:
                cloth_overlap_pct = float(cv2.countNonZero(roi)) / float(roi.size) * 100.0
            if blood_bbox is None and cloth_overlap_pct > 40.0:
                blood_bbox = self._last_bbox
                wound_present = True
                confidence = 0.75
                self._consecutive_misses = 0

        return {
            "detector_id": self.config.detector_id,
            "threshold_set": self.config.threshold_set,
            "blood_pixels_pct": blood_pct,
            "blood_bbox": list(blood_bbox) if blood_bbox else None,
            "wound_contour_present": wound_present,
            "cloth_overlap_pct": cloth_overlap_pct,
            "detection_confidence": confidence,
            # Expose ROI for overlay drawing (optional, ignored by downstream)
            "_roi_rect": list(roi_rect) if roi_rect else None,
        }
