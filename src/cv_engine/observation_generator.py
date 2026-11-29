"""Observation Generator: converts raw CV measurements into standardized Observation Objects.

Matches VitalMoment workflow v6 Section 3.3: decouples downstream validation and
rule inference from the underlying detector (`hsv_*` vs `yolo_*`).
"""
from __future__ import annotations

from typing import Any, Dict


class ObservationGenerator:
    """Translate raw detector dictionaries into schema-stable Observation Objects."""

    def __init__(
        self,
        blood_detected_pct: float = 1.5,
        severe_enter_pct: float = 4.0,
        severe_exit_pct: float = 3.2,
        hand_near_cm: float = 5.0,
        cloth_overlap_pct: float = 40.0,
    ):
        self.blood_detected_pct = blood_detected_pct
        self.severe_enter_pct = severe_enter_pct
        self.severe_exit_pct = severe_exit_pct
        self.hand_near_cm = hand_near_cm
        self.cloth_overlap_pct = cloth_overlap_pct
        self._was_severe = False

    def from_raw(self, raw: Dict[str, Any], timestamp: float) -> Dict[str, Any]:
        pct = float(raw["blood_pixels_pct"])

        # Hysteresis band on severe/moderate boundary to prevent flicker
        if self._was_severe:
            severe = pct >= self.severe_exit_pct
        else:
            severe = pct > self.severe_enter_pct
        self._was_severe = severe

        blood_detected = pct > self.blood_detected_pct
        if severe:
            severity = "severe"
        elif blood_detected:
            severity = "moderate"
        else:
            severity = "none"

        return {
            "timestamp": float(timestamp),
            "wound_visible": bool(raw.get("wound_contour_present")),
            "blood_detected": blood_detected,
            "bleeding_severity": severity,
            "blood_pixels_pct": pct,
            "hand_near_wound": float(raw.get("hand_distance_to_wound_cm_est", 999.0)) < self.hand_near_cm,
            "cloth_on_wound": float(raw.get("cloth_overlap_pct", 0.0)) > self.cloth_overlap_pct,
            "detection_confidence": float(raw.get("detection_confidence", 0.0)),
            "detector_id": raw.get("detector_id", "unknown"),
            "threshold_set": raw.get("threshold_set", "unknown"),
        }
