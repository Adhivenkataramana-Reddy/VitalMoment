"""VitalMoment offline-first live prototype.

Run:
    python main.py
    python main.py --detector yolo --model models/wound_detector/weights/best.pt
    python main.py --video path/to/demo.mp4
Press Q or ESC to quit, D to switch detector, H to toggle HUD details, P to pause.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np

from src.cv_engine.state_builder import StateBuilder
from src.cv_engine.yolo_detector import DEFAULT_MODEL_PATH, create_detector
from src.protocol_engine.engine import FirstAidProtocolEngine
from src.ui.hud import draw_overlay

WINDOW_TITLE = "VitalMoment - Adaptive First Aid Assistant"


def _open_camera(camera: int, width: int, height: int) -> cv2.VideoCapture:
    """Open webcam with low-latency settings (DirectShow first on Windows)."""
    if sys.platform.startswith("win"):
        cap = cv2.VideoCapture(camera, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(camera)
    else:
        cap = cv2.VideoCapture(camera)

    if not cap.isOpened():
        raise RuntimeError(
            f"Could not open video source {camera!r}. Check camera permissions or use --camera <index> / --video <path>."
        )
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, 30)
    return cap


class _ThreadedCamera:
    """Continuously drains camera frames in a background thread to eliminate buffer lag."""

    def __init__(self, cap: cv2.VideoCapture):
        self._cap = cap
        self._lock = threading.Lock()
        self._frame: Optional[np.ndarray] = None
        self._seq: int = 0
        self._ok: bool = True
        self._stopped = threading.Event()
        self._thread = threading.Thread(target=self._reader_loop, name="vm_cam", daemon=True)
        self._thread.start()

    def _reader_loop(self) -> None:
        while not self._stopped.is_set():
            ok, frame = self._cap.read()
            if not ok:
                time.sleep(0.005)
                continue
            with self._lock:
                self._frame = frame
                self._seq += 1
                self._ok = True

    def read_latest(self) -> Tuple[bool, Optional[np.ndarray], int]:
        with self._lock:
            if self._frame is None:
                return False, None, self._seq
            return self._ok, self._frame, self._seq

    def stop(self) -> None:
        self._stopped.set()
        self._thread.join(timeout=1.0)


class _AsyncInferenceWorker:
    """Runs CV + Protocol inference asynchronously on the latest camera frame."""

    def __init__(
        self,
        cam: _ThreadedCamera,
        builder: StateBuilder,
        engine: FirstAidProtocolEngine,
        start_time: float,
    ):
        self._cam = cam
        self._builder = builder
        self._engine = engine
        self._start_time = start_time
        self._state_lock = threading.Lock()
        self._builder_lock = threading.Lock()
        self._latest_payload: Optional[Dict[str, Any]] = None
        self._latest_decision: Optional[Dict[str, Any]] = None
        self._latency_ms: float = 0.0
        self._paused = False
        self._stopped = threading.Event()
        self._last_seq = -1
        self._thread = threading.Thread(target=self._infer_loop, name="vm_infer", daemon=True)
        self._thread.start()

    def set_paused(self, paused: bool) -> None:
        self._paused = paused

    def switch_detector(self, detector: Any) -> None:
        with self._builder_lock:
            self._builder.set_detector(detector)

    def _infer_loop(self) -> None:
        while not self._stopped.is_set():
            if self._paused:
                time.sleep(0.02)
                continue
            ok, frame, seq = self._cam.read_latest()
            if not ok or frame is None or seq == self._last_seq:
                time.sleep(0.002)
                continue
            self._last_seq = seq
            t0 = time.perf_counter()
            timestamp = time.monotonic() - self._start_time
            with self._builder_lock:
                payload = self._builder.generate_state_payload(frame, timestamp)
                decision = self._engine.process_state(payload)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            with self._state_lock:
                self._latest_payload = payload
                self._latest_decision = decision
                self._latency_ms = (
                    elapsed_ms
                    if self._latency_ms == 0.0
                    else (0.25 * elapsed_ms + 0.75 * self._latency_ms)
                )

    def get_latest(self) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], float]:
        with self._state_lock:
            return self._latest_payload, self._latest_decision, self._latency_ms

    def stop(self) -> None:
        self._stopped.set()
        self._thread.join(timeout=2.0)


def _toggle_detector(
    current_mode: str,
    model_path: str | Path,
    conf_threshold: float,
) -> Tuple[str, Any]:
    """Switch between YOLO and HSV detectors cleanly."""
    next_mode = "hsv" if "yolo" in current_mode else "yolo"
    try:
        det = create_detector(mode=next_mode, model_path=model_path, conf_threshold=conf_threshold)
        det_id = getattr(getattr(det, "config", None), "detector_id", next_mode)
        return det_id, det
    except Exception as exc:
        print(f"Could not switch to {next_mode}: {exc}")
        det = create_detector(mode="hsv")
        return "hsv_skin_guard_v3", det


def _run_live_camera(
    camera: int,
    width: int,
    height: int,
    builder: StateBuilder,
    engine: FirstAidProtocolEngine,
    model_path: str | Path,
    conf_threshold: float,
    display: bool,
) -> None:
    cap = _open_camera(camera, width, height)
    cam = _ThreadedCamera(cap)
    start = time.monotonic()
    worker = _AsyncInferenceWorker(cam, builder, engine, start)

    show_details = True
    paused = False
    paused_frame: Optional[np.ndarray] = None
    last_print = 0.0
    last_rule: Optional[str] = None
    fps_ema = 0.0
    prev_render_t = time.perf_counter()
    active_det_id = getattr(getattr(builder.detector, "config", None), "detector_id", "auto")

    if display:
        cv2.namedWindow(WINDOW_TITLE, cv2.WINDOW_NORMAL)

    try:
        while True:
            if not paused:
                ok, frame, _ = cam.read_latest()
                if not ok or frame is None:
                    time.sleep(0.005)
                    continue
            else:
                frame = paused_frame

            payload, decision, latency_ms = worker.get_latest()
            now_t = time.perf_counter()
            dt = max(1e-4, now_t - prev_render_t)
            prev_render_t = now_t
            inst_fps = 1.0 / dt
            fps_ema = inst_fps if fps_ema == 0.0 else (0.15 * inst_fps + 0.85 * fps_ema)

            if payload is not None and decision is not None:
                ts = float(payload.get("timestamp", 0.0))
                rule_now = decision["rule_fired"]
                if rule_now != last_rule or (ts - last_print >= 1.0):
                    print(
                        json.dumps(
                            {
                                "t": round(ts, 2),
                                "rule": rule_now,
                                "latency_ms": round(latency_ms, 1),
                                "detector": payload.get("detector_id"),
                                "tracker": payload.get("tracker_mode"),
                                "facts": payload["facts"],
                            },
                            indent=2,
                        )
                    )
                    last_print = ts
                    last_rule = rule_now

                if display and frame is not None:
                    vis = draw_overlay(
                        frame,
                        payload,
                        decision,
                        fps=fps_ema,
                        latency_ms=latency_ms,
                        show_details=show_details,
                        paused=paused,
                    )
                    cv2.imshow(WINDOW_TITLE, vis)
            elif display and frame is not None:
                cv2.imshow(WINDOW_TITLE, frame)

            if display:
                if cv2.getWindowProperty(WINDOW_TITLE, cv2.WND_PROP_VISIBLE) < 1:
                    break
                key = cv2.waitKey(10) & 0xFF
                if key in (ord("q"), ord("Q"), 27):
                    break
                elif key in (ord("h"), ord("H")):
                    show_details = not show_details
                elif key in (ord("p"), ord("P"), 32):
                    paused = not paused
                    paused_frame = frame.copy() if (paused and frame is not None) else None
                    worker.set_paused(paused)
                elif key in (ord("d"), ord("D")):
                    active_det_id, new_det = _toggle_detector(active_det_id, model_path, conf_threshold)
                    worker.switch_detector(new_det)
                    print(f"Switched detector to: {active_det_id}")
            else:
                time.sleep(0.02)
    except KeyboardInterrupt:
        pass
    finally:
        worker.stop()
        cam.stop()
        cap.release()


def _run_video_file(
    video_path: str,
    builder: StateBuilder,
    engine: FirstAidProtocolEngine,
    model_path: str | Path,
    conf_threshold: float,
    display: bool,
) -> None:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video file {video_path!r}.")

    show_details = True
    paused = False
    start = time.monotonic()
    last_print = 0.0
    fps_ema = 0.0
    active_det_id = getattr(getattr(builder.detector, "config", None), "detector_id", "auto")
    last_vis: Optional[np.ndarray] = None

    if display:
        cv2.namedWindow(WINDOW_TITLE, cv2.WINDOW_NORMAL)

    try:
        while True:
            if not paused:
                ok, frame = cap.read()
                if not ok:
                    break
                t0 = time.perf_counter()
                timestamp = time.monotonic() - start
                payload = builder.generate_state_payload(frame, timestamp)
                decision = engine.process_state(payload)
                latency_ms = (time.perf_counter() - t0) * 1000.0
                inst_fps = 1000.0 / max(1.0, latency_ms)
                fps_ema = inst_fps if fps_ema == 0.0 else (0.2 * inst_fps + 0.8 * fps_ema)

                if timestamp - last_print >= 1.0:
                    print(
                        json.dumps(
                            {
                                "t": round(timestamp, 2),
                                "rule": decision["rule_fired"],
                                "latency_ms": round(latency_ms, 1),
                                "detector": payload.get("detector_id"),
                                "tracker": payload.get("tracker_mode"),
                                "facts": payload["facts"],
                            },
                            indent=2,
                        )
                    )
                    last_print = timestamp

                if display:
                    last_vis = draw_overlay(
                        frame,
                        payload,
                        decision,
                        fps=fps_ema,
                        latency_ms=latency_ms,
                        show_details=show_details,
                        paused=paused,
                    )

            if display and last_vis is not None:
                cv2.imshow(WINDOW_TITLE, last_vis)
                if cv2.getWindowProperty(WINDOW_TITLE, cv2.WND_PROP_VISIBLE) < 1:
                    break
                key = cv2.waitKey(15 if paused else 1) & 0xFF
                if key in (ord("q"), ord("Q"), 27):
                    break
                elif key in (ord("h"), ord("H")):
                    show_details = not show_details
                elif key in (ord("p"), ord("P"), 32):
                    paused = not paused
                elif key in (ord("d"), ord("D")):
                    active_det_id, new_det = _toggle_detector(active_det_id, model_path, conf_threshold)
                    builder.set_detector(new_det)
                    print(f"Switched detector to: {active_det_id}")
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()


def run(
    camera: int = 0,
    width: int = 960,
    height: int = 540,
    detector_mode: str = "auto",
    model_path: str | Path = DEFAULT_MODEL_PATH,
    conf_threshold: float = 0.35,
    video_path: Optional[str] = None,
    display: bool = True,
):
    detector = create_detector(
        mode=detector_mode,
        model_path=model_path,
        conf_threshold=conf_threshold,
    )
    det_id = getattr(getattr(detector, "config", None), "detector_id", "")
    expected_hz = 6.0 if det_id.startswith("yolo") else 10.0
    builder = StateBuilder(detector=detector, expected_hz=expected_hz)
    engine = FirstAidProtocolEngine()
    print(
        f"VitalMoment started | detector={det_id or type(detector).__name__} "
        f"| tracker={builder.tracker.mode}"
    )

    try:
        if video_path is not None:
            _run_video_file(video_path, builder, engine, model_path, conf_threshold, display)
        else:
            _run_live_camera(camera, width, height, builder, engine, model_path, conf_threshold, display)
    finally:
        builder.close()
        if display:
            cv2.destroyAllWindows()
        engine.save_firing_log("firing_log.json")
        print("Firing log saved to firing_log.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VitalMoment live prototype")
    parser.add_argument("--camera", type=int, default=0, help="Webcam index (default: 0)")
    parser.add_argument("--width", type=int, default=960, help="Capture width (default: 960)")
    parser.add_argument("--height", type=int, default=540, help="Capture height (default: 540)")
    parser.add_argument("--video", type=str, default=None, help="Optional path to a video file")
    parser.add_argument(
        "--detector",
        choices=("auto", "yolo", "hsv"),
        default="auto",
        help="Wound detector backend (default: auto)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=str(DEFAULT_MODEL_PATH),
        help="Path to YOLO weights (best.pt)",
    )
    parser.add_argument("--conf", type=float, default=0.35, help="YOLO confidence threshold")
    parser.add_argument("--no-display", action="store_true", help="Run without OpenCV GUI window")
    args = parser.parse_args()
    run(
        camera=args.camera,
        width=args.width,
        height=args.height,
        detector_mode=args.detector,
        model_path=args.model,
        conf_threshold=args.conf,
        video_path=args.video,
        display=not args.no_display,
    )
