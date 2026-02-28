"""
RepCounterProcessor — YOLO pose keypoint state machine for exercise rep counting & form scoring.
Tracks joint angle changes across frames to identify reps and score form.
"""
import asyncio
from collections import deque
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np


@dataclass
class JointAngles:
    left_elbow: float = 0.0
    right_elbow: float = 0.0
    left_knee: float = 0.0
    right_knee: float = 0.0
    left_hip: float = 0.0
    right_hip: float = 0.0
    shoulder_width: float = 0.0
    spine_angle: float = 0.0


def angle_between(a, b, c) -> float:
    """Compute angle at point b formed by a-b-c."""
    ba = np.array(a) - np.array(b)
    bc = np.array(c) - np.array(b)
    cosine = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6)
    return float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))


class RepCounterProcessor:
    """
    Processes YOLO pose frames to count exercise reps and score form.

    YOLO pose keypoint order (0-indexed):
    0: nose, 1: left_eye, 2: right_eye, 3: left_ear, 4: right_ear
    5: left_shoulder, 6: right_shoulder, 7: left_elbow, 8: right_elbow
    9: left_wrist, 10: right_wrist, 11: left_hip, 12: right_hip
    13: left_knee, 14: right_knee, 15: left_ankle, 16: right_ankle
    """

    # Keypoint indices
    L_SHOULDER, R_SHOULDER = 5, 6
    L_ELBOW, R_ELBOW = 7, 8
    L_WRIST, R_WRIST = 9, 10
    L_HIP, R_HIP = 11, 12
    L_KNEE, R_KNEE = 13, 14
    L_ANKLE, R_ANKLE = 15, 16

    def __init__(self):
        self.rep_count = 0
        self.exercise = "unknown"
        self._angle_history: deque = deque(maxlen=30)
        self._phase = "up"  # "up" or "down"
        self._model = None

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
        # Use first detected person
        return results[0].keypoints.xy[0].cpu().numpy()

    def _classify_exercise(self, kps: np.ndarray) -> str:
        """Heuristic exercise classification from keypoint geometry."""
        l_elbow_angle = angle_between(kps[self.L_SHOULDER], kps[self.L_ELBOW], kps[self.L_WRIST])
        l_knee_angle = angle_between(kps[self.L_HIP], kps[self.L_KNEE], kps[self.L_ANKLE])

        if l_elbow_angle < 100:
            return "bicep_curl"
        elif l_knee_angle < 120:
            return "squat"
        else:
            return "general_movement"

    def _score_form(self, kps: np.ndarray, exercise: str) -> float:
        """Score form 0-10 based on joint alignment heuristics."""
        score = 10.0

        # Check spine alignment (shoulder-hip-knee should be roughly vertical)
        l_shoulder = kps[self.L_SHOULDER]
        l_hip = kps[self.L_HIP]
        l_knee = kps[self.L_KNEE]

        spine_angle = angle_between(l_shoulder, l_hip, l_knee)
        if spine_angle < 150:
            score -= 2.0  # hunched

        # Symmetry check
        l_elbow_angle = angle_between(kps[self.L_SHOULDER], kps[self.L_ELBOW], kps[self.L_WRIST])
        r_elbow_angle = angle_between(kps[self.R_SHOULDER], kps[self.R_ELBOW], kps[self.R_WRIST])
        asymmetry = abs(l_elbow_angle - r_elbow_angle)
        score -= min(3.0, asymmetry / 20.0)

        return max(0.0, min(10.0, score))

    async def process(self, frame) -> Optional[dict]:
        """Process a video frame and return rep/form data."""
        try:
            loop = asyncio.get_event_loop()
            kps = await loop.run_in_executor(None, self._extract_keypoints, frame)
            if kps is None or len(kps) < 17:
                return None

            exercise = self._classify_exercise(kps)
            self.exercise = exercise

            # Rep counting via elbow angle oscillation
            l_angle = angle_between(kps[self.L_SHOULDER], kps[self.L_ELBOW], kps[self.L_WRIST])
            self._angle_history.append(l_angle)

            if len(self._angle_history) >= 5:
                avg = float(np.mean(list(self._angle_history)[-5:]))
                if self._phase == "up" and avg < 80:
                    self._phase = "down"
                elif self._phase == "down" and avg > 140:
                    self._phase = "up"
                    self.rep_count += 1

            form_score = self._score_form(kps, exercise)

            return {
                "rep_count": self.rep_count,
                "current_exercise": exercise,
                "form_score": round(form_score, 1),
                "joint_angles": {
                    "left_elbow": round(angle_between(kps[self.L_SHOULDER], kps[self.L_ELBOW], kps[self.L_WRIST]), 1),
                    "right_elbow": round(angle_between(kps[self.R_SHOULDER], kps[self.R_ELBOW], kps[self.R_WRIST]), 1),
                    "left_knee": round(angle_between(kps[self.L_HIP], kps[self.L_KNEE], kps[self.L_ANKLE]), 1),
                },
            }
        except Exception as e:
            print(f"[RepCounterProcessor] Error: {e}")
            return None
