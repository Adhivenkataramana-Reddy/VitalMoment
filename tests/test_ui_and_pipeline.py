import time
import unittest

import numpy as np

from main import draw_overlay
from src.cv_engine.detector import HSVBleedingDetector
from src.cv_engine.state_builder import StateBuilder
from src.protocol_engine.engine import FirstAidProtocolEngine


class _DummyTracker:
    mode = "dummy"

    def get_hand_landmarks(self, frame):
        return [
            {
                "index_tip": {"x": 0.45, "y": 0.48, "z": 0.0},
                "palm_center": {"x": 0.50, "y": 0.60, "z": 0.0},
                "landmarks": [],
                "handedness": "Right",
                "tracker_mode": "dummy",
            }
        ]

    def close(self):
        pass


class TestUIAndPipeline(unittest.TestCase):
    def _sample_payload_and_decision(self):
        payload = {
            "timestamp": 2.5,
            "frame_size": [960, 540],
            "detector_id": "yolo_wound_v1",
            "tracker_mode": "mediapipe_tasks",
            "hand_distance_to_wound_cm_est": 2.4,
            "scene_understanding": {
                "injuries": [{"object_type": "wound", "confidence": 0.89, "bounding_box": [380, 210, 500, 320]}],
                "medical_tools": [{"object_type": "gauze", "confidence": 0.80, "bounding_box": [380, 210, 500, 320]}],
                "other_objects": [],
            },
            "anatomy": {"hands": _DummyTracker().get_hand_landmarks(None)},
            "observation": {"blood_pixels_pct": 5.2},
            "facts": {
                "bleeding": "severe",
                "wound_visible": True,
                "pressure_applied": True,
                "pressure_recently_removed": False,
                "gauze_present": True,
                "time_since_last_change_s": 3.4,
                "confidence": 0.95,
            },
            "_roi_rect": [340, 180, 200, 180],
        }
        decision = FirstAidProtocolEngine().process_state(payload)
        return payload, decision

    def test_draw_overlay_preserves_input_and_renders_cleanly(self):
        frame = np.zeros((540, 960, 3), dtype=np.uint8)
        payload, decision = self._sample_payload_and_decision()

        out = draw_overlay(frame, payload, decision, fps=30.0, latency_ms=42.0, show_details=True, paused=False)
        self.assertEqual(out.shape, frame.shape)
        self.assertEqual(out.dtype, np.uint8)
        # Input frame must not be mutated
        self.assertEqual(int(frame.sum()), 0)
        # Output must have rendered HUD + annotations
        self.assertGreater(int(out.sum()), 0)

    def test_draw_overlay_compact_and_paused_modes(self):
        frame = np.zeros((360, 640, 3), dtype=np.uint8)
        payload, decision = self._sample_payload_and_decision()

        out = draw_overlay(frame, payload, decision, fps=24.5, latency_ms=18.0, show_details=False, paused=True)
        self.assertEqual(out.shape, frame.shape)
        self.assertGreater(int(out.sum()), 0)

    def test_draw_overlay_is_fast(self):
        frame = np.zeros((540, 960, 3), dtype=np.uint8)
        payload, decision = self._sample_payload_and_decision()
        draw_overlay(frame, payload, decision)  # warmup
        t0 = time.perf_counter()
        for _ in range(20):
            draw_overlay(frame, payload, decision, fps=30.0, latency_ms=40.0)
        avg_ms = (time.perf_counter() - t0) / 20.0 * 1000.0
        self.assertLess(avg_ms, 25.0)

    def test_state_builder_hot_swap_detector(self):
        b = StateBuilder(detector=HSVBleedingDetector(), tracker=_DummyTracker(), expected_hz=5.0)
        try:
            new_det = HSVBleedingDetector()
            b.set_detector(new_det)
            self.assertIs(b.detector, new_det)
            frame = np.zeros((240, 320, 3), dtype=np.uint8)
            payload = b.generate_state_payload(frame, 0.2)
            self.assertEqual(payload["detector_id"], "hsv_skin_guard_v3")
        finally:
            b.close()


if __name__ == "__main__":
    unittest.main()
