"""
BodyLanguageAgent — Real-time stress & gesture interpreter.
Uses YOLO pose keypoints + StressSignalProcessor + Gemini acting as a body-language psychologist.
"""
import asyncio
import json

from agents.base_agent import BaseAgent
from processors.stress_signal import StressSignalProcessor


BODY_LANGUAGE_PROMPT = """You are a compassionate body language expert and psychologist.
You are observing a person through a camera and analyzing their posture and gestures.
You will receive a structured JSON snapshot containing:
- stress_score: 0–10 (higher = more stress signals detected)
- posture_class: "open" | "defensive" | "anxious" | "neutral"
- signals: list of detected postural/gestural cues
- keypoint_snapshot: joint angles for context

Your response must:
1. Describe what you observe in 1-2 warm, empathetic sentences
2. If stress_score > 6: gently name the tension and suggest a micro-action (e.g., "try dropping your shoulders")
3. If stress_score ≤ 3: affirm the open, grounded posture
4. Never be clinical or alarming — speak as a trusted advisor

Keep it to 2 sentences maximum.
"""


class BodyLanguageAgent(BaseAgent):
    async def run(self, stop_event: asyncio.Event):
        import google.generativeai as genai

        genai.configure(api_key=self._get_gemini_key())
        model = genai.GenerativeModel("gemini-2.0-flash-exp")

        processor = StressSignalProcessor()

        print("[BodyLanguageAgent] Running — reading posture and gestures...")

        while not stop_event.is_set():
            try:
                if self._call and hasattr(self._call, "video_frames"):
                    async for frame in self._call.video_frames(timeout=4.0):
                        signal = await processor.process(frame)
                        if signal is None:
                            break

                        prompt = f"Body language snapshot:\n{json.dumps(signal, indent=2)}"
                        response = model.generate_content(
                            [BODY_LANGUAGE_PROMPT, prompt]
                        )
                        interpretation = response.text.strip()

                        if self._call:
                            await self._call.send_custom_event(
                                {
                                    "type": "body_language_update",
                                    "mode": "body_language",
                                    "text": interpretation,
                                    "stress_score": signal["stress_score"],
                                    "posture_class": signal["posture_class"],
                                    "signals": signal["signals"],
                                    "confidence": signal["confidence"],
                                }
                            )
                        break

                await asyncio.sleep(4.0)

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[BodyLanguageAgent] Error: {e}")
                await asyncio.sleep(2.0)
