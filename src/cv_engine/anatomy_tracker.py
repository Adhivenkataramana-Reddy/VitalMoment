"""Hand landmark tracker supporting MediaPipe Tasks, legacy MediaPipe Solutions, and OpenCV fallback."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

try:
    import mediapipe as mp
except ImportError:  # Optional: OpenCV fallback remains available.
    mp = None  # type: ignore[assignment]


DEFAULT_HAND_MODEL_PATH = (
    Path(__file__).resolve().parents[2] / "models" / "hand_landmarker.task"
)

# Standard 21-point MediaPipe hand skeleton connections for overlay rendering.
HAND_CONNECTIONS: Tuple[Tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),        # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),        # Index
    (5, 9), (9, 10), (10, 11), (11, 12),   # Middle
    (9, 13), (13, 14), (14, 15), (15, 16),  # Ring
    (13, 17), (17, 18), (18, 19), (19, 20),  # Pinky
    (0, 17),                               # Palm base
)


def _landmark_dict(lm: Any) -> Dict[str, float]:
    return {"x": float(lm.x), "y": float(lm.y), "z": float(getattr(lm, "z", 0.0))}


class AnatomyTracker:
    """Hand landmark adapter for VitalMoment.

    Priority order:
      1. MediaPipe Tasks ``HandLandmarker`` (MediaPipe >= 0.10.30 / 1.x) using
         ``models/hand_landmarker.task``.
      2. Legacy MediaPipe Solutions ``mp.solutions.hands`` (MediaPipe <= 0.10.21).
      3. Lightweight OpenCV skin-region contour fallback when MediaPipe is unavailable.
    """

    def __init__(
        self,
        max_num_hands: int = 2,
        min_detection_confidence: float = 0.55,
        min_tracking_confidence: float = 0.50,
        model_path: str | Path = DEFAULT_HAND_MODEL_PATH,
    ):
        self.max_num_hands = max_num_hands
        self.hands = None
        self.landmarker = None
        self.mode = "opencv_fallback"
        self.model_path = Path(model_path)
        self._last_timestamp_ms: int = -1
        self._fb_open_kernel = np.ones((5, 5), np.uint8)
        self._fb_close_kernel = np.ones((9, 9), np.uint8)
        self._fb_low1 = np.array([0, 25, 45], dtype=np.uint8)
        self._fb_high1 = np.array([25, 220, 255], dtype=np.uint8)
        self._fb_low2 = np.array([160, 25, 45], dtype=np.uint8)
        self._fb_high2 = np.array([180, 220, 255], dtype=np.uint8)

        if mp is not None and hasattr(mp, "tasks") and self.model_path.exists():
            try:
                from mediapipe.tasks import python as mp_python
                from mediapipe.tasks.python import vision

                options = vision.HandLandmarkerOptions(
                    base_options=mp_python.BaseOptions(model_asset_path=str(self.model_path)),
                    running_mode=vision.RunningMode.VIDEO,
                    num_hands=max_num_hands,
                    min_hand_detection_confidence=min_detection_confidence,
                    min_hand_presence_confidence=min_detection_confidence,
                    min_tracking_confidence=min_tracking_confidence,
                )
                self.landmarker = vision.HandLandmarker.create_from_options(options)
                self.mode = "mediapipe_tasks"
                return
            except Exception:
                self.landmarker = None

        if mp is not None and hasattr(mp, "solutions") and hasattr(mp.solutions, "hands"):
            self.mp_hands = mp.solutions.hands
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=max_num_hands,
                min_detection_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
            )
            self.mode = "mediapipe_solutions"

    def _opencv_fallback(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Estimate hand/fingertip locations from skin-colored connected regions."""
        h, w = frame.shape[:2]
        proc = frame
        if w > 480:
            scale = 480.0 / float(w)
            proc = cv2.resize(frame, (480, max(1, int(round(h * scale)))), interpolation=cv2.INTER_LINEAR)
        ph, pw = proc.shape[:2]
        hsv = cv2.cvtColor(proc, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self._fb_low1, self._fb_high1) | cv2.inRange(hsv, self._fb_low2, self._fb_high2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self._fb_open_kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self._fb_close_kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        output: List[Dict[str, Any]] = []

        for contour in contours[: self.max_num_hands]:
            area = cv2.contourArea(contour)
            if area < max(400.0, 0.003 * pw * ph):
                continue
            pts = contour.reshape(-1, 2)
            tip = pts[np.argmin(pts[:, 1])]
            center = np.mean(pts, axis=0)
            index_tip = {"x": float(tip[0] / max(1, pw)), "y": float(tip[1] / max(1, ph)), "z": 0.0}
            palm = {"x": float(center[0] / max(1, pw)), "y": float(center[1] / max(1, ph)), "z": 0.0}
            output.append({
                "index_tip": index_tip,
                "palm_center": palm,
                "landmarks": [],
                "handedness": "Unknown",
                "tracker_mode": self.mode,
            })
        return output

    @staticmethod
    def _format_hand(landmarks_seq: Any, handedness: str, mode: str) -> Dict[str, Any]:
        pts = [_landmark_dict(lm) for lm in landmarks_seq]
        return {
            "index_tip": pts[8],
            "middle_tip": pts[12],
            "thumb_tip": pts[4],
            "palm_center": pts[9],
            "wrist": pts[0],
            "landmarks": pts,
            "handedness": handedness,
            "tracker_mode": mode,
        }

    def get_hand_landmarks(self, frame: np.ndarray, timestamp_ms: Optional[int] = None) -> List[Dict[str, Any]]:
        if frame is None or frame.ndim != 3:
            return []

        if self.mode == "mediapipe_tasks" and self.landmarker is not None:
            h, w = frame.shape[:2]
            proc = frame
            if w > 480:
                scale = 480.0 / float(w)
                proc = cv2.resize(frame, (480, max(1, int(round(h * scale)))), interpolation=cv2.INTER_LINEAR)
            rgb = np.ascontiguousarray(cv2.cvtColor(proc, cv2.COLOR_BGR2RGB))
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            if timestamp_ms is None:
                ts_ms = max(self._last_timestamp_ms + 1, int(time.monotonic() * 1000))
            else:
                ts_ms = max(self._last_timestamp_ms + 1, int(timestamp_ms))
            self._last_timestamp_ms = ts_ms
            results = self.landmarker.detect_for_video(mp_image, ts_ms)
            output: List[Dict[str, Any]] = []
            if not results.hand_landmarks:
                return output
            for idx, hand_lms in enumerate(results.hand_landmarks):
                label = "Unknown"
                if results.handedness and idx < len(results.handedness) and results.handedness[idx]:
                    label = results.handedness[idx][0].category_name or "Unknown"
                output.append(self._format_hand(hand_lms, label, self.mode))
            return output

        if self.mode == "mediapipe_solutions" and self.hands is not None:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb)
            output = []
            if not results.multi_hand_landmarks:
                return output
            for idx, hand_lms in enumerate(results.multi_hand_landmarks):
                label = "Unknown"
                if results.multi_handedness and idx < len(results.multi_handedness):
                    label = results.multi_handedness[idx].classification[0].label or "Unknown"
                output.append(self._format_hand(hand_lms.landmark, label, self.mode))
            return output

        return self._opencv_fallback(frame)

    def close(self) -> None:
        if self.landmarker is not None:
            self.landmarker.close()
            self.landmarker = None
        if self.hands is not None:
            self.hands.close()
            self.hands = None
