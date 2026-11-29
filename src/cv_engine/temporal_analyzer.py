"""Temporal Analyzer: rolling time-window utilities for VitalMoment StateBuilder."""
from __future__ import annotations

from typing import Any, Dict, Sequence


class TemporalAnalyzer:
    """Compute sustained-duration and trend metrics over time-windowed observations."""

    @staticmethod
    def duration_true(
        observations: Sequence[Dict[str, Any]],
        field: str,
        now: float,
        window: float,
        max_gap_s: float = 0.75,
    ) -> float:
        start = max(0.0, now - window)
        vals = [o for o in observations if o["timestamp"] >= start]
        if not vals:
            return 0.0
        duration = 0.0
        for a, b in zip(vals, vals[1:]):
            dt = b["timestamp"] - a["timestamp"]
            if a.get(field) and 0.0 <= dt <= max_gap_s:
                duration += dt
        return duration

    @staticmethod
    def bleeding_trend(observations: Sequence[Dict[str, Any]]) -> tuple[float, float, float]:
        """Return (overall_avg, first_third_avg, last_third_avg) of blood_pixels_pct."""
        if not observations:
            return 0.0, 0.0, 0.0
        n = len(observations)
        third = max(1, n // 3)
        avg = sum(o["blood_pixels_pct"] for o in observations) / n
        first_avg = sum(o["blood_pixels_pct"] for o in observations[:third]) / third
        last_avg = sum(o["blood_pixels_pct"] for o in observations[-third:]) / third
        return avg, first_avg, last_avg
