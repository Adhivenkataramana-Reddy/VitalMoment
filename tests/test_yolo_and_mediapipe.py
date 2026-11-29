import unittest
from pathlib import Path

import cv2
import numpy as np

from src.cv_engine.anatomy_tracker import AnatomyTracker
from src.cv_engine.detector import HSVBleedingDetector
from src.cv_engine.state_builder import StateBuilder
from src.cv_engine.yolo_detector import DEFAULT_MODEL_PATH, YOLOWoundDetector, create_detector
from src.protocol_engine.engine import FirstAidProtocolEngine


class TestYOLODetector(unittest.TestCase):
    def test_create_detector_modes(self):
        hsv = create_detector("hsv")
        self.assertIsInstance(hsv, HSVBleedingDetector)

        if DEFAULT_MODEL_PATH.exists():
            auto = create_detector("auto")
            self.assertIsInstance(auto, YOLOWoundDetector)
            yolo = create_detector("yolo")
            self.assertIsInstance(yolo, YOLOWoundDetector)

    def test_best_pt_inference_schema(self):
        if not DEFAULT_MODEL_PATH.exists():
            self.skipTest("best.pt not present")
        detector = YOLOWoundDetector(model_path=DEFAULT_MODEL_PATH, conf_threshold=0.25)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        raw = detector.detect(frame)
        for key in (
            "detector_id",
            "threshold_set",
            "blood_pixels_pct",
            "blood_bbox",
            "wound_contour_present",
            "cloth_overlap_pct",
            "detection_confidence",
        ):
            self.assertIn(key, raw)
        self.assertEqual(raw["detector_id"], "yolo_wound_v1")
        self.assertFalse(raw["wound_contour_present"])

    def test_gauze_occlusion_preserves_wound_roi(self):
        if not DEFAULT_MODEL_PATH.exists():
            self.skipTest("best.pt not present")
        detector = YOLOWoundDetector(model_path=DEFAULT_MODEL_PATH)
        # Seed a prior wound bbox and verify blue cloth occlusion is measured over it
        detector._last_bbox = (240, 160, 140, 140)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.rectangle(frame, (240, 160), (380, 300), (255, 0, 0), -1)
        raw = detector.detect(frame)
        self.assertGreater(raw["cloth_overlap_pct"], 40.0)
        self.assertTrue(raw["wound_contour_present"])


class TestMediaPipeAnatomyTracker(unittest.TestCase):
    def test_mediapipe_tasks_mode_active(self):
        tracker = AnatomyTracker()
        try:
            self.assertIn(tracker.mode, ("mediapipe_tasks", "mediapipe_solutions"))
            frame = np.zeros((240, 320, 3), dtype=np.uint8)
            hands = tracker.get_hand_landmarks(frame)
            self.assertEqual(hands, [])
        finally:
            tracker.close()

    def test_opencv_fallback_when_model_missing(self):
        tracker = AnatomyTracker(model_path=Path("nonexistent_hand_model.task"))
        try:
            self.assertEqual(tracker.mode, "opencv_fallback")
            frame = np.full((240, 320, 3), (70, 100, 150), dtype=np.uint8)
            hands = tracker.get_hand_landmarks(frame)
            self.assertIsInstance(hands, list)
        finally:
            tracker.close()


class TestEndToEndWithYOLOAndMediaPipe(unittest.TestCase):
    def test_state_builder_and_protocol_engine_pipeline(self):
        builder = StateBuilder()
        engine = FirstAidProtocolEngine()
        try:
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            payload = builder.generate_state_payload(frame, timestamp=0.1)
            decision = engine.process_state(payload)
            self.assertIn("detector_id", payload)
            self.assertIn("tracker_mode", payload)
            self.assertEqual(decision["rule_fired"], "R-100")
        finally:
            builder.close()

    def test_r97_persists_across_multiple_frames_after_release(self):
        class DummyTracker:
            mode = "dummy"
            def get_hand_landmarks(self, frame):
                return []
            def close(self):
                pass

        b = StateBuilder(tracker=DummyTracker(), expected_hz=2)
        e = FirstAidProtocolEngine()
        for t in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5):
            b.add_observation({
                "timestamp": t, "wound_visible": True, "blood_detected": True,
                "bleeding_severity": "severe", "blood_pixels_pct": 8.0,
                "hand_near_wound": True, "cloth_on_wound": False,
                "detection_confidence": 0.9, "detector_id": "test", "threshold_set": "test",
            })
        # Release pressure across two consecutive frames -> both should fire R-97 (not 1-frame flash)
        rules = []
        for t in (3.0, 3.3):
            facts = b.add_observation({
                "timestamp": t, "wound_visible": True, "blood_detected": True,
                "bleeding_severity": "severe", "blood_pixels_pct": 8.0,
                "hand_near_wound": False, "cloth_on_wound": False,
                "detection_confidence": 0.9, "detector_id": "test", "threshold_set": "test",
            })
            rules.append(e.evaluate(facts, t)["rule_fired"])
        self.assertEqual(rules, ["R-97", "R-97"])

    def test_hand_occlusion_retains_wound_roi_for_pressure(self):
        class OccludingDetector:
            def __init__(self):
                self.occluded = False
            def detect(self, frame):
                if not self.occluded:
                    return {
                        "detector_id": "mock", "threshold_set": "mock",
                        "blood_pixels_pct": 6.0, "blood_bbox": [100, 100, 80, 80],
                        "wound_contour_present": True, "cloth_overlap_pct": 0.0,
                        "detection_confidence": 0.9,
                    }
                return {
                    "detector_id": "mock", "threshold_set": "mock",
                    "blood_pixels_pct": 0.0, "blood_bbox": None,
                    "wound_contour_present": False, "cloth_overlap_pct": 0.0,
                    "detection_confidence": 0.2,
                }

        class HandOverWoundTracker:
            mode = "mock_mp"
            def get_hand_landmarks(self, frame):
                return [{"index_tip": {"x": 140 / 640, "y": 140 / 480, "z": 0.0}}]
            def close(self):
                pass

        det = OccludingDetector()
        b = StateBuilder(detector=det, tracker=HandOverWoundTracker(), expected_hz=2)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        b.generate_state_payload(frame, 0.0)
        det.occluded = True
        payload = b.generate_state_payload(frame, 1.0)
        self.assertTrue(payload["observation"]["wound_visible"])
        self.assertTrue(payload["observation"]["hand_near_wound"])
        self.assertEqual(len(b.discards), 0)

    def test_hsv_full_blue_cloth_occlusion_preserves_wound_roi(self):
        det = HSVBleedingDetector()
        wound_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.rectangle(wound_frame, (250, 170), (390, 310), (0, 0, 255), -1)
        det.detect(wound_frame)

        cloth_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.rectangle(cloth_frame, (240, 160), (400, 320), (255, 0, 0), -1)
        raw = det.detect(cloth_frame)
        self.assertTrue(raw["wound_contour_present"])
        self.assertGreater(raw["cloth_overlap_pct"], 40.0)


if __name__ == "__main__":
    unittest.main()
