"""YOLOv8/YOLOv11 wound detector integrated with HSV blood-severity and dressing estimation.

Produces the exact same raw-detection dictionary schema as ``HSVBleedingDetector``
so ObservationGenerator, ObservationValidator, StateBuilder, and FirstAidProtocolEngine
work unchanged (per VitalMoment workflow v6 Section 3.2 / Section 9).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from .detector import DetectorConfig, HSVBleedingDetector

try:
    import torch
except ImportError:  # pragma: no cover
    torch = None  # type: ignore[assignment]

try:
    from ultralytics import YOLO
except ImportError:  # pragma: no cover - handled gracefully by create_detector
    YOLO = None  # type: ignore[assignment]


DEFAULT_MODEL_PATH = (
    Path(__file__).resolve().parents[2] / "models" / "wound_detector" / "weights" / "best.pt"
)


class YOLOWoundDetector:
    """Detect wounds with a trained Ultralytics YOLO checkpoint (`best.pt`) and
    measure blood pixel coverage and blue/green dressing overlap within the wound ROI.
    """

    def __init__(
        self,
        model_path: str | Path = DEFAULT_MODEL_PATH,
        conf_threshold: float = 0.35,
        config: Optional[DetectorConfig] = None,
        device: Optional[str] = None,
        imgsz: int = 320,
    ):
        if YOLO is None:
            raise ImportError(
                "ultralytics is not installed. Run `pip install ultralytics` or use HSVBleedingDetector."
            )
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"YOLO weights not found at: {self.model_path}")

        self.conf_threshold = float(conf_threshold)
        self.imgsz = int(imgsz)
        self.config = config or DetectorConfig(
            detector_id="yolo_wound_v1",
            threshold_set="yolo_v1",
        )
        self.device = device
        if torch is not None and (device is None or str(device).startswith("cpu")) and not torch.cuda.is_available():
            # Avoid OpenMP oversubscription/contention with MediaPipe XNNPACK on CPU
            torch.set_num_threads(min(4, os.cpu_count() or 4))
        self.model = YOLO(str(self.model_path))

        # Temporal smoothing & occlusion memory (for gauze covering the wound)
        self._smooth_bbox: Optional[List[float]] = None
        self._last_bbox: Optional[Tuple[int, int, int, int]] = None
        self._consecutive_misses: int = 0
        self._blue_low = np.array([self.config.blue_hue_low, 80, 40], dtype=np.uint8)
        self._blue_high = np.array([self.config.blue_hue_high, 255, 255], dtype=np.uint8)

    def _smooth(self, bbox: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
        raw = [float(v) for v in bbox]
        alpha = self.config.bbox_ema_alpha
        if self._smooth_bbox is None:
            self._smooth_bbox = raw
        else:
            self._smooth_bbox = [
                alpha * r + (1.0 - alpha) * s for r, s in zip(raw, self._smooth_bbox)
            ]
        return tuple(int(round(v)) for v in self._smooth_bbox)  # type: ignore[return-value]

    def _measure_blood_and_cloth(
        self, frame: np.ndarray, bbox: Tuple[int, int, int, int]
    ) -> Tuple[float, float]:
        """Compute full-frame blood_pixels_pct inside `bbox` and cloth_overlap_pct over `bbox`."""
        full_h, full_w = frame.shape[:2]
        full_total_pixels = float(max(1, full_h * full_w))

        bx, by, bw, bh = bbox
        x1 = max(0, bx)
        y1 = max(0, by)
        x2 = min(full_w, bx + bw)
        y2 = min(full_h, by + bh)
        if x2 <= x1 or y2 <= y1:
            return 0.0, 0.0

        roi = frame[y1:y2, x1:x2]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        bf = roi[:, :, 0].astype(np.float32)
        gf = roi[:, :, 1].astype(np.float32)
        rf = roi[:, :, 2].astype(np.float32)

        h_ch = hsv[:, :, 0]
        red_hue = (h_ch <= 12) | (h_ch >= 168)
        red_excess = rf - ((gf + bf) * 0.5)
        blood_mask = (
            red_hue
            & (hsv[:, :, 1] >= 55)
            & (hsv[:, :, 2] >= 35)
            & ((rf - gf) >= 22)
            & ((rf - bf) >= 28)
            & (red_excess >= 32)
        )
        blood_pixels = float(np.count_nonzero(blood_mask))
        blood_pct = (blood_pixels / full_total_pixels) * 100.0

        blue_mask = cv2.inRange(hsv, self._blue_low, self._blue_high)
        cloth_overlap_pct = float(cv2.countNonZero(blue_mask)) / float(max(1, roi.shape[0] * roi.shape[1])) * 100.0
        return blood_pct, cloth_overlap_pct

    def detect(self, frame: np.ndarray) -> Dict[str, Any]:
        if frame is None or frame.ndim != 3:
            raise ValueError("frame must be a BGR image with shape (H, W, 3)")

        full_h, full_w = frame.shape[:2]
        if torch is not None:
            with torch.inference_mode():
                results = self.model.predict(
                    frame,
                    conf=self.conf_threshold,
                    imgsz=self.imgsz,
                    verbose=False,
                    device=self.device,
                )
        else:
            results = self.model.predict(
                frame,
                conf=self.conf_threshold,
                imgsz=self.imgsz,
                verbose=False,
                device=self.device,
            )

        best_box: Optional[Tuple[int, int, int, int]] = None
        best_conf: float = 0.0

        if results and len(results) > 0 and results[0].boxes is not None and len(results[0].boxes) > 0:
            boxes = results[0].boxes
            confs = boxes.conf.detach().cpu().numpy()
            xyxys = boxes.xyxy.detach().cpu().numpy()
            top_idx = int(np.argmax(confs))
            best_conf = float(confs[top_idx])
            x1, y1, x2, y2 = xyxys[top_idx]
            ix1 = max(0, int(round(x1)))
            iy1 = max(0, int(round(y1)))
            ix2 = min(full_w, int(round(x2)))
            iy2 = min(full_h, int(round(y2)))
            if ix2 > ix1 and iy2 > iy1:
                best_box = (ix1, iy1, ix2 - ix1, iy2 - iy1)

        blood_pct = 0.0
        cloth_overlap_pct = 0.0
        wound_present = False
        confidence = 0.20
        blood_bbox: Optional[Tuple[int, int, int, int]] = None

        if best_box is not None:
            blood_bbox = self._smooth(best_box)
            self._last_bbox = blood_bbox
            self._consecutive_misses = 0
            blood_pct, cloth_overlap_pct = self._measure_blood_and_cloth(frame, blood_bbox)
            confidence = max(0.0, min(1.0, best_conf))
            wound_present = confidence >= 0.40
        else:
            # Check if a blue/green dressing is occluding the previously detected wound.
            if self._last_bbox is not None:
                _, occ_cloth_pct = self._measure_blood_and_cloth(frame, self._last_bbox)
                if occ_cloth_pct > 40.0:
                    blood_bbox = self._last_bbox
                    cloth_overlap_pct = occ_cloth_pct
                    wound_present = True
                    confidence = 0.75
                    self._consecutive_misses = 0
                else:
                    self._consecutive_misses += 1
            else:
                self._consecutive_misses += 1

            if self._consecutive_misses >= self.config.roi_miss_limit:
                self._last_bbox = None
                self._smooth_bbox = None
                self._consecutive_misses = 0

        return {
            "detector_id": self.config.detector_id,
            "threshold_set": self.config.threshold_set,
            "blood_pixels_pct": blood_pct,
            "blood_bbox": list(blood_bbox) if blood_bbox else None,
            "wound_contour_present": wound_present,
            "cloth_overlap_pct": cloth_overlap_pct,
            "detection_confidence": confidence,
            "_roi_rect": list(blood_bbox) if blood_bbox else None,
        }


def create_detector(
    mode: str = "auto",
    model_path: str | Path = DEFAULT_MODEL_PATH,
    conf_threshold: float = 0.35,
):
    """Instantiate the requested detector (`auto`, `yolo`, or `hsv`).

    In `auto` mode, uses `YOLOWoundDetector` when `ultralytics` and `best.pt` are
    available, and falls back to `HSVBleedingDetector` otherwise.
    """
    normalized = (mode or "auto").strip().lower()
    if normalized == "hsv":
        return HSVBleedingDetector()
    if normalized == "yolo":
        return YOLOWoundDetector(model_path=model_path, conf_threshold=conf_threshold)
    if normalized == "auto":
        if YOLO is not None and Path(model_path).exists():
            try:
                return YOLOWoundDetector(model_path=model_path, conf_threshold=conf_threshold)
            except Exception:
                return HSVBleedingDetector()
        return HSVBleedingDetector()
    raise ValueError(f"Unsupported detector mode '{mode}'. Choose 'auto', 'yolo', or 'hsv'.")
