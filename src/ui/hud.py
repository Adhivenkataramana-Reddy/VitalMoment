"""Production-grade, low-overhead OpenCV HUD renderer for VitalMoment."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from src.cv_engine.anatomy_tracker import HAND_CONNECTIONS

# BGR color palette
_BG_DARK = (24, 20, 16)
_BORDER_SUBTLE = (68, 60, 52)
_TEXT_PRIMARY = (245, 245, 245)
_TEXT_MUTED = (165, 172, 182)

_RED = (60, 68, 240)
_AMBER = (40, 185, 245)
_GREEN = (115, 210, 75)
_CYAN = (235, 195, 55)
_BLUE = (245, 145, 50)
_SLATE = (145, 140, 132)
_YELLOW = (60, 225, 245)

_RULE_COLORS: Dict[str, Tuple[int, int, int]] = {
    "R-100": _SLATE,
    "R-99": _SLATE,
    "R-97": _RED,
    "R-96": _AMBER,
    "R-95": _RED,
    "R-90": _RED,
    "R-85": _AMBER,
    "R-80": _CYAN,
    "R-75": _GREEN,
    "R-70": _GREEN,
    "R-10": _GREEN,
}

_BLEEDING_COLORS: Dict[str, Tuple[int, int, int]] = {
    "severe": _RED,
    "moderate": _AMBER,
    "reducing": _CYAN,
    "controlled": _GREEN,
    "none": _SLATE,
}


def _blend_rect(
    img: np.ndarray,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    color: Tuple[int, int, int] = _BG_DARK,
    alpha: float = 0.72,
) -> None:
    """Alpha-blend a solid rectangle directly on the target ROI (fast, no full-frame copy)."""
    h, w = img.shape[:2]
    cx1, cy1 = max(0, x1), max(0, y1)
    cx2, cy2 = min(w, x2), min(h, y2)
    if cx2 <= cx1 or cy2 <= cy1:
        return
    roi = img[cy1:cy2, cx1:cx2]
    # Fast vectorized blend against scalar color
    overlay = np.empty_like(roi)
    overlay[:] = color
    cv2.addWeighted(overlay, alpha, roi, 1.0 - alpha, 0.0, dst=roi)


def _draw_corner_box(
    img: np.ndarray,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    color: Tuple[int, int, int],
    thickness: int = 2,
    corner_len: int = 16,
) -> None:
    """Draw clean corner-bracketed bounding box."""
    bw = max(1, x2 - x1)
    bh = max(1, y2 - y1)
    cl = max(6, min(corner_len, bw // 3, bh // 3))

    # Subtle thin full outline
    cv2.rectangle(img, (x1, y1), (x2, y2), color, 1, cv2.LINE_AA)
    # Bold corners
    cv2.line(img, (x1, y1), (x1 + cl, y1), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x1, y1), (x1, y1 + cl), color, thickness, cv2.LINE_AA)

    cv2.line(img, (x2, y1), (x2 - cl, y1), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x2, y1), (x2, y1 + cl), color, thickness, cv2.LINE_AA)

    cv2.line(img, (x1, y2), (x1 + cl, y2), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x1, y2), (x1, y2 - cl), color, thickness, cv2.LINE_AA)

    cv2.line(img, (x2, y2), (x2 - cl, y2), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x2, y2), (x2, y2 - cl), color, thickness, cv2.LINE_AA)


def _draw_pill(
    img: np.ndarray,
    text: str,
    x: int,
    y: int,
    bg_color: Tuple[int, int, int],
    text_color: Tuple[int, int, int] = (18, 18, 18),
    scale: float = 0.45,
    thickness: int = 1,
    pad_x: int = 7,
    pad_y: int = 4,
) -> int:
    """Draw a compact label pill with top-left at (x, y) and return its width."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    (tw, th), baseline = cv2.getTextSize(text, font, scale, thickness)
    pw = tw + pad_x * 2
    ph = th + pad_y * 2
    h, w = img.shape[:2]
    px1 = max(0, min(x, w - pw))
    py1 = max(0, min(y, h - ph))
    cv2.rectangle(img, (px1, py1), (px1 + pw, py1 + ph), bg_color, -1)
    cv2.putText(
        img,
        text,
        (px1 + pad_x, py1 + pad_y + th),
        font,
        scale,
        text_color,
        thickness,
        cv2.LINE_AA,
    )
    return pw


def _draw_progress_bar(
    img: np.ndarray,
    x: int,
    y: int,
    width: int,
    height: int,
    fraction: float,
    fill_color: Tuple[int, int, int],
) -> None:
    """Draw a clean horizontal progress bar."""
    frac = max(0.0, min(1.0, float(fraction)))
    cv2.rectangle(img, (x, y), (x + width, y + height), (48, 44, 40), -1)
    fill_w = int(round(width * frac))
    if fill_w > 0:
        cv2.rectangle(img, (x, y), (x + fill_w, y + height), fill_color, -1)


def _wrap_text(text: str, max_width: int, font: int, scale: float, thickness: int) -> List[str]:
    """Word-wrap text so it never clips outside `max_width` pixels."""
    words = text.split()
    if not words:
        return [""]
    lines: List[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        (tw, _), _ = cv2.getTextSize(candidate, font, scale, thickness)
        if tw <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _draw_hands(out: np.ndarray, payload: Dict[str, Any]) -> None:
    """Render MediaPipe 21-point hand skeletons or OpenCV fallback contact points."""
    h, w = out.shape[:2]
    hands = payload.get("anatomy", {}).get("hands", [])
    injuries = payload.get("scene_understanding", {}).get("injuries", [])
    wound_center: Optional[Tuple[int, int]] = None
    if injuries:
        wx1, wy1, wx2, wy2 = injuries[0]["bounding_box"]
        wound_center = (int((wx1 + wx2) / 2), int((wy1 + wy2) / 2))

    hand_dist = payload.get("hand_distance_to_wound_cm_est", 999.0)

    for hand in hands:
        landmarks = hand.get("landmarks") or []
        if len(landmarks) >= 21:
            pts = [(int(lm["x"] * w), int(lm["y"] * h)) for lm in landmarks]
            for a, b in HAND_CONNECTIONS:
                cv2.line(out, pts[a], pts[b], (240, 200, 60), 2, cv2.LINE_AA)
            for idx, pt in enumerate(pts):
                color = _GREEN if idx in (4, 8, 9, 12) else (240, 200, 60)
                radius = 5 if idx in (8, 9) else 3
                cv2.circle(out, pt, radius, color, -1, cv2.LINE_AA)

        tip = hand.get("index_tip")
        if tip is not None:
            tx, ty = int(tip["x"] * w), int(tip["y"] * h)
            cv2.circle(out, (tx, ty), 7, _GREEN, 2, cv2.LINE_AA)
            label = f"HAND ({hand.get('handedness', 'Unknown')})"
            _draw_pill(out, label, tx + 10, max(44, ty - 22), _GREEN, (15, 20, 15), scale=0.40)
            if wound_center is not None:
                cv2.line(out, (tx, ty), wound_center, _CYAN, 1, cv2.LINE_AA)
                if hand_dist < 500:
                    mx = (tx + wound_center[0]) // 2
                    my = (ty + wound_center[1]) // 2
                    _draw_pill(out, f"{hand_dist:.1f}cm", mx + 4, my - 10, _BG_DARK, _CYAN, scale=0.40)


def draw_overlay(
    frame: np.ndarray,
    payload: Dict[str, Any],
    decision: Dict[str, Any],
    *,
    fps: float = 0.0,
    latency_ms: float = 0.0,
    show_details: bool = True,
    paused: bool = False,
) -> np.ndarray:
    """Render clean, production-level VitalMoment HUD and scene annotations."""
    out = frame.copy()
    h, w = out.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX

    obs = payload.get("observation") or {}
    facts = payload.get("facts") or {}
    rule_id = str(decision.get("rule_fired", "R-99"))
    rule_color = _RULE_COLORS.get(rule_id, _SLATE)
    guidance = str(decision.get("guidance", ""))

    # 1. Scene overlays (ROI, wound, gauze, hands)
    if show_details:
        roi = payload.get("_roi_rect") or (obs.get("_roi_rect") if obs else None)
        if roi:
            rx, ry, rw, rh = [int(v) for v in roi]
            _draw_corner_box(out, rx, ry, rx + rw, ry + rh, _YELLOW, thickness=1, corner_len=12)
            _draw_pill(out, "ROI", rx + 4, ry + 4, _BG_DARK, _YELLOW, scale=0.38, pad_x=5, pad_y=3)

    for injury in payload.get("scene_understanding", {}).get("injuries", []):
        x1, y1, x2, y2 = map(int, injury["bounding_box"])
        _draw_corner_box(out, x1, y1, x2, y2, _RED, thickness=2, corner_len=18)
        _draw_pill(
            out,
            f"WOUND {injury['confidence']:.2f}",
            x1,
            max(42, y1 - 24),
            _RED,
            (255, 255, 255),
            scale=0.45,
        )

    for tool in payload.get("scene_understanding", {}).get("medical_tools", []):
        x1, y1, x2, y2 = map(int, tool["bounding_box"])
        _draw_corner_box(out, x1, y1, x2, y2, _BLUE, thickness=2, corner_len=14)
        _draw_pill(
            out,
            "GAUZE",
            x1,
            min(h - 70, y2 + 4),
            _BLUE,
            (255, 255, 255),
            scale=0.45,
        )

    _draw_hands(out, payload)

    # 2. Top Header Bar
    header_h = 38
    _blend_rect(out, 0, 0, w, header_h, _BG_DARK, alpha=0.82)
    cv2.line(out, (0, header_h), (w, header_h), _BORDER_SUBTLE, 1)

    status_color = _AMBER if paused else _GREEN
    cv2.circle(out, (16, header_h // 2), 5, status_color, -1, cv2.LINE_AA)
    cv2.putText(out, "VITALMOMENT", (28, 25), font, 0.56, _TEXT_PRIMARY, 2, cv2.LINE_AA)

    badge_x = 165
    badge_w = _draw_pill(out, rule_id, badge_x, 7, rule_color, (15, 15, 15), scale=0.48, thickness=2, pad_x=9, pad_y=4)
    if paused:
        _draw_pill(out, "PAUSED", badge_x + badge_w + 8, 7, _AMBER, (15, 15, 15), scale=0.44, thickness=1, pad_x=8, pad_y=4)

    detector_id = str(payload.get("detector_id", "unknown"))
    tracker_mode = str(payload.get("tracker_mode", "unknown"))
    det_short = "YOLO" if "yolo" in detector_id else "HSV"
    trk_short = "MP" if "mediapipe" in tracker_mode else "CV"
    perf_parts = []
    if fps > 0.0:
        perf_parts.append(f"{fps:4.1f} FPS")
    if latency_ms > 0.0:
        perf_parts.append(f"{latency_ms:3.0f} ms")
    perf_parts.append(f"{det_short}+{trk_short}")
    perf_text = "  |  ".join(perf_parts)
    (ptw, _), _ = cv2.getTextSize(perf_text, font, 0.44, 1)
    cv2.putText(out, perf_text, (max(260, w - ptw - 14), 24), font, 0.44, _TEXT_MUTED, 1, cv2.LINE_AA)

    # 3. Compact Left Telemetry Card
    if show_details and h >= 320:
        card_x, card_y = 12, header_h + 10
        card_w, card_h = 252, 186
        _blend_rect(out, card_x, card_y, card_x + card_w, card_y + card_h, _BG_DARK, alpha=0.76)
        cv2.rectangle(out, (card_x, card_y), (card_x + card_w, card_y + card_h), _BORDER_SUBTLE, 1)

        bleeding = str(facts.get("bleeding", "none")).lower()
        bleed_color = _BLEEDING_COLORS.get(bleeding, _SLATE)
        blood_pct = float(obs.get("blood_pixels_pct", 0.0)) if obs else 0.0
        conf = float(facts.get("confidence", 0.0))
        pressure = bool(facts.get("pressure_applied", False))
        removed = bool(facts.get("pressure_recently_removed", False))
        gauze = bool(facts.get("gauze_present", False))
        hand_dist = float(payload.get("hand_distance_to_wound_cm_est", 999.0))
        dist_str = f"{hand_dist:.1f} cm" if hand_dist < 500 else "--"
        hold_s = float(facts.get("time_since_last_change_s", 0.0))

        # Row 1: Bleeding status pill
        cv2.putText(out, "BLEEDING", (card_x + 12, card_y + 24), font, 0.43, _TEXT_MUTED, 1, cv2.LINE_AA)
        _draw_pill(out, bleeding.upper(), card_x + 128, card_y + 8, bleed_color, (15, 15, 15), scale=0.42, thickness=1, pad_x=8, pad_y=3)

        # Row 2: Blood % + bar
        cv2.putText(out, f"BLOOD: {blood_pct:.1f}%", (card_x + 12, card_y + 52), font, 0.42, _TEXT_PRIMARY, 1, cv2.LINE_AA)
        _draw_progress_bar(out, card_x + 128, card_y + 42, 110, 8, blood_pct / 10.0, bleed_color)

        # Row 3: Confidence + bar
        cv2.putText(out, f"CONF: {conf:.2f}", (card_x + 12, card_y + 78), font, 0.42, _TEXT_PRIMARY, 1, cv2.LINE_AA)
        _draw_progress_bar(out, card_x + 128, card_y + 68, 110, 8, conf, _GREEN if conf >= 0.4 else _RED)

        cv2.line(out, (card_x + 10, card_y + 92), (card_x + card_w - 10, card_y + 92), _BORDER_SUBTLE, 1)

        # Row 4: Pressure
        if pressure:
            p_label, p_col = "APPLIED", _GREEN
        elif removed:
            p_label, p_col = "RELEASED!", _RED
        else:
            p_label, p_col = "NONE", _SLATE
        cv2.putText(out, "PRESSURE", (card_x + 12, card_y + 114), font, 0.42, _TEXT_MUTED, 1, cv2.LINE_AA)
        cv2.putText(out, p_label, (card_x + 128, card_y + 114), font, 0.44, p_col, 2 if removed else 1, cv2.LINE_AA)

        # Row 5: Gauze
        g_label, g_col = ("PRESENT", _CYAN) if gauze else ("NONE", _SLATE)
        cv2.putText(out, "GAUZE", (card_x + 12, card_y + 138), font, 0.42, _TEXT_MUTED, 1, cv2.LINE_AA)
        cv2.putText(out, g_label, (card_x + 128, card_y + 138), font, 0.44, g_col, 1, cv2.LINE_AA)

        # Row 6: Hand distance + Hold timer
        cv2.putText(out, f"HAND: {dist_str}", (card_x + 12, card_y + 166), font, 0.42, _TEXT_PRIMARY, 1, cv2.LINE_AA)
        cv2.putText(out, f"STATE: {hold_s:.1f}s", (card_x + 128, card_y + 166), font, 0.42, _TEXT_MUTED, 1, cv2.LINE_AA)

    # 4. Bottom Guidance Banner (auto-wrapped, high-contrast)
    g_scale = 0.56 if w >= 720 else 0.48
    g_thick = 2 if w >= 720 else 1
    wrapped = _wrap_text(guidance, max(200, w - 48), font, g_scale, g_thick)[:2]
    banner_h = 34 + 24 * len(wrapped)
    by1 = max(header_h + 10, h - banner_h)
    _blend_rect(out, 0, by1, w, h, _BG_DARK, alpha=0.84)
    cv2.line(out, (0, by1), (w, by1), _BORDER_SUBTLE, 1)
    # Urgency accent bar on left
    cv2.rectangle(out, (0, by1), (6, h), rule_color, -1)

    ty = by1 + 26
    for line in wrapped:
        cv2.putText(out, line, (18, ty), font, g_scale, _TEXT_PRIMARY, g_thick, cv2.LINE_AA)
        ty += 24

    hint = "Q Quit  |  D Switch Detector  |  H Toggle HUD  |  P Pause"
    (htw, _), _ = cv2.getTextSize(hint, font, 0.37, 1)
    cv2.putText(out, hint, (max(18, w - htw - 14), h - 8), font, 0.37, _TEXT_MUTED, 1, cv2.LINE_AA)

    return out
