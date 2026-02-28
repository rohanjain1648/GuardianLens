"""
SentinelAgent — Smart security camera with AI threat detection and natural-language alerts.
Uses YOLOv8 for object detection, ThreatScorerProcessor for zone analysis, Gemini for alerts.
"""
import asyncio
import json

from agents.base_agent import BaseAgent
from processors.threat_scorer import ThreatScorerProcessor


SENTINEL_SYSTEM_PROMPT = """You are an intelligent security system providing concise alerts.
You have detected something in the camera feed. Your job is to:
1. Briefly describe what has been detected (1 sentence)
2. Assess the threat level: LOW / MEDIUM / HIGH
3. Recommend an immediate action

Be factual, calm, and direct. No filler words. Maximum 2 sentences total.
Format: "[THREAT LEVEL]: <description>. <action>."
"""


class SentinelAgent(BaseAgent):
    async def run(self, stop_event: asyncio.Event):
        import google.generativeai as genai

        genai.configure(api_key=self._get_gemini_key())
        model = genai.GenerativeModel("gemini-2.0-flash-exp")

        processor = ThreatScorerProcessor()
        last_threat_time = 0

        print("[SentinelAgent] Running — monitoring for threats...")

        while not stop_event.is_set():
            try:
                if self._call and hasattr(self._call, "video_frames"):
                    async for frame in self._call.video_frames(timeout=2.0):
                        signal = await processor.process(frame)
                        if signal is None:
                            continue

                        current_time = asyncio.get_event_loop().time()
                        # Debounce: only alert if threat level ≥ 4 and cooldown passed
                        if (
                            signal["threat_score"] >= 4.0
                            and current_time - last_threat_time > 10.0
                        ):
                            last_threat_time = current_time
                            prompt = f"Security snapshot:\n{json.dumps(signal, indent=2)}"

                            response = model.generate_content(
                                [SENTINEL_SYSTEM_PROMPT, prompt]
                            )
                            alert_text = response.text.strip()

                            if self._call:
                                await self._call.send_custom_event(
                                    {
                                        "type": "security_alert",
                                        "mode": "sentinel",
                                        "text": alert_text,
                                        "threat_score": signal["threat_score"],
                                        "detected_objects": signal["detected_objects"],
                                        "zone_alerts": signal["zone_alerts"],
                                    }
                                )
                        else:
                            # Periodic status heartbeat
                            await self._call.send_custom_event(
                                {
                                    "type": "sentinel_status",
                                    "mode": "sentinel",
                                    "threat_score": signal["threat_score"],
                                    "detected_objects": signal["detected_objects"],
                                    "bounding_boxes": signal.get("bounding_boxes", []),
                                }
                            )
                        break

                await asyncio.sleep(2.0)

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[SentinelAgent] Error: {e}")
                await asyncio.sleep(2.0)
