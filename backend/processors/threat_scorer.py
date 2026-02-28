"""
ThreatScorerProcessor — YOLOv8 object detection with zone-based threat scoring.
Identifies persons/vehicles/packages and computes a 0-10 threat probability score.
"""
import asyncio
import time
from typing import List, Optional

import numpy as np


# Classes that contribute to threat scoring
THREAT_CLASSES = {
    "person": 3.0,
    "car": 1.5,
    "truck": 2.0,
    "backpack": 1.0,
    "handbag": 0.5,
    "suitcase": 1.5,
    "knife": 5.0,
    "scissors": 2.0,
    "cell phone": 0.2,
}


class ThreatScorerProcessor:
    """
    Processes video frames with YOLOv8 to detect objects and compute a threat score.
    Applies configurable zone polygons (defaults to whole frame).
    """

    def __init__(self, confidence_threshold: float = 0.45):
        self.confidence_threshold = confidence_threshold
        self._model = None
        self._frame_count = 0

    def _load_model(self):
        if self._model is None:
            from ultralytics import YOLO
            self._model = YOLO("yolov8n.pt")
        return self._model

    def _run_detection(self, frame):
        model = self._load_model()
        results = model(frame, verbose=False, conf=self.confidence_threshold)
        return results

    async def process(self, frame) -> Optional[dict]:
        """Detect objects, compute threat score, return structured signal."""
        try:
            self._frame_count += 1

            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self._run_detection, frame)

            if not results:
                return None

            result = results[0]
            detected_objects: List[str] = []
            bounding_boxes = []
            threat_score = 0.0
            zone_alerts = []

            for box in result.boxes:
                cls_id = int(box.cls[0])
                cls_name = result.names[cls_id]
                conf = float(box.conf[0])
                xyxy = box.xyxy[0].tolist()

                detected_objects.append(cls_name)
                bounding_boxes.append({
                    "class": cls_name,
                    "confidence": round(conf, 2),
                    "bbox": [round(v, 1) for v in xyxy],
                })

                # Accumulate threat score
                weight = THREAT_CLASSES.get(cls_name, 0.1)
                threat_score += weight * conf

                # Zone alert: person near top-right (entry zone heuristic)
                if cls_name == "person":
                    x1, y1, x2, y2 = xyxy
                    frame_h = frame.shape[0] if hasattr(frame, 'shape') else 480
                    frame_w = frame.shape[1] if hasattr(frame, 'shape') else 640
                    if y1 < frame_h * 0.4:  # upper portion = entry zone
                        zone_alerts.append("Person detected in entry zone")

            # Normalize to 0-10
            threat_score = min(10.0, threat_score)

            return {
                "threat_score": round(threat_score, 2),
                "detected_objects": list(set(detected_objects)),
                "bounding_boxes": bounding_boxes,
                "zone_alerts": zone_alerts,
                "timestamp": time.time(),
                "frame_index": self._frame_count,
            }

        except Exception as e:
            print(f"[ThreatScorerProcessor] Error: {e}")
            return None
