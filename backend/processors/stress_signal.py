"""
StressSignalProcessor — Core intelligence for MyBodyLanguageTranslator.
Extracts postural and gestural stress cues from YOLO pose keypoints.
Emits a structured stress-signal snapshot every frame.
"""
import asyncio
from collections import deque
from typing import List, Optional

import numpy as np


def angle_between(a, b, c) -> float:
    """Compute angle at joint b formed by a→b→c."""
    ba = np.array(a) - np.array(b)
    bc = np.array(c) - np.array(b)
    norm = np.linalg.norm(ba) * np.linalg.norm(bc)
    if norm < 1e-6:
        return 0.0
    cosine = np.dot(ba, bc) / norm
    return float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))


class StressSignalProcessor:
    """
    Analyzes YOLO pose keypoints to detect stress/resistance signals:
    - Crossed arms
    - Hunched / forward posture
    - Head tilt / rapid nodding
    - Fidgeting (high wrist position variance)
    - Defensive posture (arms tucked, narrow shoulder span)
    - Open / confident posture
    - Leg crossing (if visible)
    """

    # YOLO keypoint indices
    NOSE = 0
    L_EYE, R_EYE = 1, 2
    L_EAR, R_EAR = 3, 4
    L_SHOULDER, R_SHOULDER = 5, 6
    L_ELBOW, R_ELBOW = 7, 8
    L_WRIST, R_WRIST = 9, 10
    L_HIP, R_HIP = 11, 12
    L_KNEE, R_KNEE = 13, 14
    L_ANKLE, R_ANKLE = 15, 16

    def __init__(self):
        self._model = None
        self._wrist_history: deque = deque(maxlen=15)  # for fidget detection
        self._nose_y_history: deque = deque(maxlen=10)  # for nod/tilt detection
        self._stress_score_history: deque = deque(maxlen=8)

    def _load_model(self):
        if self._model is None:
            from ultralytics import YOLO
            self._model = YOLO("yolov8n-pose.pt")
        return self._model

    def _extract_keypoints(self, frame) -> Optional[np.ndarray]:
        model = self._load_model()
        results = model(frame, verbose=False)
        if not results or len(results[0].keypoints.xy) == 0:
            return None
        return results[0].keypoints.xy[0].cpu().numpy()

    def _detect_signals(self, kps: np.ndarray) -> tuple[List[str], float]:
        """
        Detect stress signals from keypoints.
        Returns (signal_list, raw_stress_score).
        """
        signals: List[str] = []
        raw_score = 0.0

        def kp(idx):
            return kps[idx] if len(kps) > idx else np.array([0.0, 0.0])

        # ── 1. Crossed arms ──────────────────────────────────────────────────
        l_wrist = kp(self.L_WRIST)
        r_wrist = kp(self.R_WRIST)
        l_shoulder = kp(self.L_SHOULDER)
        r_shoulder = kp(self.R_SHOULDER)

        # Left wrist near right shoulder (and vice versa) = crossed
        shoulder_width = float(np.linalg.norm(l_shoulder - r_shoulder)) + 1e-6
        l_wrist_to_r_shoulder = float(np.linalg.norm(l_wrist - r_shoulder))
        r_wrist_to_l_shoulder = float(np.linalg.norm(r_wrist - l_shoulder))
        if (
            l_wrist_to_r_shoulder < shoulder_width * 0.7
            and r_wrist_to_l_shoulder < shoulder_width * 0.7
        ):
            signals.append("crossed arms")
            raw_score += 2.5

        # ── 2. Hunched / forward posture ─────────────────────────────────────
        l_hip = kp(self.L_HIP)
        r_hip = kp(self.R_HIP)
        l_ear = kp(self.L_EAR)
        r_ear = kp(self.R_EAR)
        mid_shoulder = (l_shoulder + r_shoulder) / 2
        mid_hip = (l_hip + r_hip) / 2
        mid_ear = (l_ear + r_ear) / 2

        # Ear forward of shoulder = forward head / hunch
        if mid_ear[0] != 0 and mid_shoulder[0] != 0:
            ear_forward = abs(mid_ear[0] - mid_shoulder[0]) / (shoulder_width + 1e-6)
            if ear_forward > 0.3:
                signals.append("hunched posture")
                raw_score += 1.8

        # Shoulder elevation: shoulders up near ears = tension
        ear_shoulder_dist = float(np.linalg.norm(mid_ear - mid_shoulder))
        if ear_shoulder_dist < shoulder_width * 0.5:
            signals.append("raised shoulders (tension)")
            raw_score += 1.5

        # ── 3. Defensive / arms-tucked ───────────────────────────────────────
        l_elbow = kp(self.L_ELBOW)
        r_elbow = kp(self.R_ELBOW)
        elbow_span = float(np.linalg.norm(l_elbow - r_elbow))
        if elbow_span < shoulder_width * 0.6:
            signals.append("defensive posture (arms tucked)")
            raw_score += 1.5

        # ── 4. Open / confident posture ──────────────────────────────────────
        # Wide shoulder span relative to hips, upright spine
        hip_width = float(np.linalg.norm(l_hip - r_hip)) + 1e-6
        if shoulder_width > hip_width * 1.15 and elbow_span > shoulder_width * 0.9:
            signals.append("open confident posture")
            raw_score -= 1.5  # reduces stress score

        # ── 5. Fidgeting — high wrist position variance ───────────────────────
        wrist_center = (l_wrist + r_wrist) / 2
        self._wrist_history.append(wrist_center)
        if len(self._wrist_history) >= 8:
            wrist_positions = np.array(list(self._wrist_history))
            variance = float(np.std(wrist_positions))
            if variance > 12.0:
                signals.append("fidgeting")
                raw_score += 1.2

        # ── 6. Head tilt / nodding ───────────────────────────────────────────
        nose = kp(self.NOSE)
        self._nose_y_history.append(float(nose[1]))
        if len(self._nose_y_history) >= 6:
            nose_variance = float(np.std(list(self._nose_y_history)))
            if nose_variance > 8.0:
                signals.append("head nodding / tilt")
                raw_score += 0.8

        # ── 7. Leg crossing (if ankles visible) ──────────────────────────────
        l_ankle = kp(self.L_ANKLE)
        r_ankle = kp(self.R_ANKLE)
        if l_ankle[0] > 0 and r_ankle[0] > 0:
            ankle_x_diff = abs(float(l_ankle[0]) - float(r_ankle[0]))
            if ankle_x_diff < hip_width * 0.25:
                signals.append("legs crossed")
                raw_score += 0.7

        return signals, raw_score

    def _classify_posture(self, signals: List[str], score: float) -> str:
        if score >= 5.0:
            return "anxious"
        elif any(s in ["crossed arms", "defensive posture (arms tucked)"] for s in signals):
            return "defensive"
        elif "open confident posture" in signals:
            return "open"
        else:
            return "neutral"

    def _build_keypoint_snapshot(self, kps: np.ndarray) -> dict:
        """Pack key geometric angles for Gemini context."""
        def kp(i):
            return kps[i] if len(kps) > i else np.array([0.0, 0.0])

        return {
            "spine_angle": round(angle_between(
                kp(self.L_SHOULDER), kp(self.L_HIP), kp(self.L_KNEE)
            ), 1),
            "left_elbow_angle": round(angle_between(
                kp(self.L_SHOULDER), kp(self.L_ELBOW), kp(self.L_WRIST)
            ), 1),
            "right_elbow_angle": round(angle_between(
                kp(self.R_SHOULDER), kp(self.R_ELBOW), kp(self.R_WRIST)
            ), 1),
            "shoulder_width_px": round(float(np.linalg.norm(kp(self.L_SHOULDER) - kp(self.R_SHOULDER))), 1),
        }

    async def process(self, frame) -> Optional[dict]:
        """Process a video frame and return a stress-signal snapshot."""
        try:
            loop = asyncio.get_event_loop()
            kps = await loop.run_in_executor(None, self._extract_keypoints, frame)
            if kps is None or len(kps) < 13:
                return None

            signals, raw_score = self._detect_signals(kps)

            # Rolling weighted stress score (0–10)
            self._stress_score_history.append(raw_score)
            smoothed = float(np.mean(list(self._stress_score_history)))
            final_score = round(min(10.0, max(0.0, smoothed)), 2)

            posture_class = self._classify_posture(signals, final_score)
            keypoint_snapshot = self._build_keypoint_snapshot(kps)
            confidence = round(min(1.0, len(signals) / 4.0), 2) if signals else 0.1

            return {
                "stress_score": final_score,
                "signals": signals,
                "confidence": confidence,
                "posture_class": posture_class,
                "keypoint_snapshot": keypoint_snapshot,
            }

        except Exception as e:
            print(f"[StressSignalProcessor] Error: {e}")
            return None
