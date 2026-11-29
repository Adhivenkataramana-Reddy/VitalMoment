from __future__ import annotations

import inspect
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Deque, Dict, List, Optional

from .anatomy_tracker import AnatomyTracker
from .observation_generator import ObservationGenerator
from .temporal_analyzer import TemporalAnalyzer
from .yolo_detector import create_detector


class ObservationValidator:
    def __init__(self, confidence_threshold: float = 0.4):
        self.confidence_threshold = confidence_threshold

    def validate(self, obs: Dict[str, Any]):
        if obs.get("detection_confidence", 0.0) < self.confidence_threshold:
            return False, "confidence"
        if not obs.get("blood_detected", False) and obs.get("bleeding_severity") == "severe":
            return False, "consistency"
        if obs.get("cloth_on_wound", False) and not obs.get("wound_visible", False) and not obs.get("blood_detected", False):
            return False, "sanity"
        return True, None


class StateBuilder:
    """Builds time-windowed Facts from validated observations."""

    def __init__(
        self,
        detector: Optional[Any] = None,
        tracker: Optional[Any] = None,
        buffer_seconds: float = 5.0,
        expected_hz: float = 10.0,
    ):
        self.detector = detector if detector is not None else create_detector("auto")
        self.tracker = tracker if tracker is not None else AnatomyTracker()
        self.obs_generator = ObservationGenerator()
        self.validator = ObservationValidator()
        self.buffer_seconds = buffer_seconds
        self.expected_hz = expected_hz
        self.observations: Deque[Dict[str, Any]] = deque()
        self.discards: List[Dict[str, Any]] = []
        self.last_facts: Optional[Dict[str, Any]] = None
        self.last_pressure = False
        self.pressure_true_since: Optional[float] = None
        self.last_change_time = 0.0
        self._last_wound_bbox: Optional[List[int]] = None
        self._last_wound_time: Optional[float] = None
        self._last_blood_pct: float = 0.0
        self._executor: Optional[ThreadPoolExecutor] = ThreadPoolExecutor(
            max_workers=2, thread_name_prefix="vm_cv"
        )
        self._tracker_accepts_ts = self._check_tracker_ts_arg(self.tracker)

    @staticmethod
    def _check_tracker_ts_arg(tracker: Any) -> bool:
        fn = getattr(tracker, "get_hand_landmarks", None)
        if fn is None:
            return False
        try:
            sig = inspect.signature(fn)
            return "timestamp_ms" in sig.parameters
        except (TypeError, ValueError):
            return False

    def _get_hands(self, frame: Any, timestamp: float) -> List[Dict[str, Any]]:
        if self._tracker_accepts_ts:
            return self.tracker.get_hand_landmarks(frame, timestamp_ms=int(timestamp * 1000))
        return self.tracker.get_hand_landmarks(frame)

    def set_detector(self, detector: Any) -> None:
        """Hot-swap the active wound detector while preserving temporal state."""
        self.detector = detector

    def _prune(self, timestamp: float) -> None:
        while self.observations and timestamp - self.observations[0]["timestamp"] > self.buffer_seconds:
            self.observations.popleft()

    def observation_from_raw(self, raw: Dict[str, Any], timestamp: float) -> Dict[str, Any]:
        return self.obs_generator.from_raw(raw, timestamp)

    def add_observation(self, obs: Dict[str, Any]) -> Dict[str, Any]:
        valid, reason = self.validator.validate(obs)
        if not valid:
            self.discards.append({"timestamp": obs.get("timestamp"), "reason": reason})
        else:
            self.observations.append(obs)
            self._prune(float(obs["timestamp"]))
        return self.build_facts(float(obs.get("timestamp", 0.0)))

    def _duration_true(self, field: str, now: float, window: float) -> float:
        return TemporalAnalyzer.duration_true(self.observations, field, now, window)

    def build_facts(self, now: float) -> Dict[str, Any]:
        self._prune(now)
        if not self.observations:
            return self.last_facts or {
                "bleeding": "none", "wound_visible": False, "pressure_applied": False,
                "pressure_recently_removed": False, "gauze_present": False,
                "time_since_last_change_s": 0.0, "confidence": 0.0,
                "facts_schema_version": "1.1",
            }

        obs = list(self.observations)
        window_start = obs[0]["timestamp"]
        expected = max(1.0, (min(self.buffer_seconds, now - window_start + 0.01)) * self.expected_hz)
        confidence = min(1.0, len(obs) / expected)
        recent = obs[-1]
        wound_visible = sum(o["wound_visible"] for o in obs) >= max(1, len(obs) * 0.3)

        pressure_input = bool(recent.get("hand_near_wound") or recent.get("cloth_on_wound"))
        if pressure_input:
            if self.pressure_true_since is None:
                self.pressure_true_since = now
        else:
            if self.pressure_true_since is not None:
                if now - self.pressure_true_since > 4.0:
                    self.pressure_true_since = None

        pressure_duration = self._duration_true("hand_near_wound", now, 3.0)
        cloth_duration = self._duration_true("cloth_on_wound", now, 3.0)
        pressure_applied = pressure_input and max(pressure_duration, cloth_duration) >= 2.0
        prior_pressure_duration = max(
            self._duration_true("hand_near_wound", now, 4.0),
            self._duration_true("cloth_on_wound", now, 4.0),
        )
        # Keep pressure_recently_removed true across the 4.0s trailing window so R-97
        # remains visible after pressure release rather than flashing for a single frame.
        pressure_recently_removed = (not pressure_input) and prior_pressure_duration >= 2.0

        avg, first_avg, last_avg = TemporalAnalyzer.bleeding_trend(obs)
        if avg > 4.0:
            bleeding = "severe"
        elif last_avg < first_avg * 0.75 and first_avg > 1.5:
            bleeding = "reducing"
        elif avg > 1.5:
            bleeding = "moderate"
        elif wound_visible:
            bleeding = "controlled"
        else:
            bleeding = "none"

        cloth_present = cloth_duration >= 2.0
        facts = {
            "bleeding": bleeding,
            "bleeding_basis": f"avg blood_pixels_pct={avg:.2f} over {now - window_start:.1f}s, trend={'decreasing' if last_avg < first_avg else 'flat'}",
            "wound_visible": wound_visible,
            "pressure_applied": pressure_applied,
            "pressure_basis": f"hand/cloth pressure duration={max(pressure_duration, cloth_duration):.1f}s over 3.0s",
            "pressure_recently_removed": pressure_recently_removed,
            "pressure_recently_removed_basis": f"prior pressure={prior_pressure_duration:.1f}s; current={pressure_input}",
            "gauze_present": cloth_present,
            "gauze_present_basis": f"cloth_on_wound duration={cloth_duration:.1f}s over 3.0s",
            "time_since_last_change_s": now - self.last_change_time,
            "confidence": confidence,
            "facts_schema_version": "1.1",
        }
        if self.last_facts is None or any(facts[k] != self.last_facts.get(k) for k in ("bleeding", "pressure_applied", "wound_visible", "gauze_present")):
            self.last_change_time = now
            facts["time_since_last_change_s"] = 0.0
        self.last_pressure = pressure_applied or pressure_input
        self.last_facts = facts
        return facts

    @staticmethod
    def _point_to_bbox_distance_px(px: float, py: float, bbox: List[int]) -> float:
        x, y, w, h = bbox
        dx = max(x - px, 0.0, px - (x + w))
        dy = max(y - py, 0.0, py - (y + h))
        return float((dx * dx + dy * dy) ** 0.5)

    def _min_hand_distance_cm(self, hands: List[Dict[str, Any]], bbox: List[int], fw: int, fh: int) -> float:
        min_dist_px = float("inf")
        for hand in hands:
            for key in ("index_tip", "middle_tip", "thumb_tip", "palm_center"):
                pt = hand.get(key)
                if pt is not None:
                    d = self._point_to_bbox_distance_px(pt["x"] * fw, pt["y"] * fh, bbox)
                    if d < min_dist_px:
                        min_dist_px = d
        return (min_dist_px / 10.0) if min_dist_px < float("inf") else 999.0

    def generate_state_payload(self, frame, timestamp: float) -> Dict[str, Any]:
        # Run detector and hand tracker concurrently only when not competing for
        # PyTorch OpenMP threads; otherwise sequential avoids CPU thread thrashing.
        det_id = getattr(getattr(self.detector, "config", None), "detector_id", "")
        use_parallel = self._executor is not None and not str(det_id).startswith("yolo")
        if use_parallel:
            fut_det = self._executor.submit(self.detector.detect, frame)
            fut_hands = self._executor.submit(self._get_hands, frame, timestamp)
            raw = dict(fut_det.result())
            hands = fut_hands.result()
        else:
            raw = dict(self.detector.detect(frame))
            hands = self._get_hands(frame, timestamp)
        fw, fh = frame.shape[1], frame.shape[0]
        raw["hand_distance_to_wound_cm_est"] = 999.0

        if raw.get("blood_bbox") and raw.get("wound_contour_present"):
            self._last_wound_bbox = list(raw["blood_bbox"])
            self._last_wound_time = timestamp
            self._last_blood_pct = float(raw.get("blood_pixels_pct", 0.0))

        if raw.get("blood_bbox") and hands:
            raw["hand_distance_to_wound_cm_est"] = self._min_hand_distance_cm(hands, raw["blood_bbox"], fw, fh)
        elif (
            hands
            and self._last_wound_bbox is not None
            and self._last_wound_time is not None
            and (timestamp - self._last_wound_time) <= 4.0
        ):
            # If the user's hand directly occludes the wound while applying pressure,
            # retain the wound ROI so pressure_applied can still be tracked.
            occ_dist = self._min_hand_distance_cm(hands, self._last_wound_bbox, fw, fh)
            if occ_dist < 5.0:
                raw["blood_bbox"] = list(self._last_wound_bbox)
                raw["wound_contour_present"] = True
                raw["detection_confidence"] = max(float(raw.get("detection_confidence", 0.0)), 0.65)
                raw["blood_pixels_pct"] = max(float(raw.get("blood_pixels_pct", 0.0)), self._last_blood_pct)
                raw["hand_distance_to_wound_cm_est"] = occ_dist
                self._last_wound_time = timestamp

        obs = self.observation_from_raw(raw, timestamp)
        facts = self.add_observation(obs)
        injuries = []
        if raw.get("blood_bbox") and raw.get("wound_contour_present"):
            x, y, w, h = raw["blood_bbox"]
            injuries.append({"object_type": "wound", "confidence": round(raw["detection_confidence"], 2), "bounding_box": [x, y, x + w, y + h]})
        tools = []
        if raw.get("cloth_overlap_pct", 0.0) > 40.0 and raw.get("blood_bbox"):
            x, y, w, h = raw["blood_bbox"]
            tools.append({"object_type": "gauze", "confidence": 0.8, "bounding_box": [x, y, x + w, y + h]})
        return {
            "timestamp": timestamp,
            "frame_size": [fw, fh],
            "detector_id": raw.get("detector_id", "unknown"),
            "tracker_mode": getattr(self.tracker, "mode", "unknown"),
            "hand_distance_to_wound_cm_est": raw["hand_distance_to_wound_cm_est"],
            "scene_understanding": {"injuries": injuries, "medical_tools": tools, "other_objects": []},
            "anatomy": {"hands": hands},
            "observation": obs,
            "facts": facts,
            "discard_log": list(self.discards[-10:]),
            "_roi_rect": raw.get("_roi_rect"),
        }

    def close(self):
        if self._executor is not None:
            self._executor.shutdown(wait=False)
            self._executor = None
        close = getattr(self.tracker, "close", None)
        if close:
            close()
