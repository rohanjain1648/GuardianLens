"""
CompanionAgent — Accessibility narrator that describes the visual world via Moondream + Gemini.
Provides warm, real-time scene narration for low-vision users.
"""
import asyncio

from agents.base_agent import BaseAgent
from processors.scene_narrator import SceneNarratorProcessor


COMPANION_SYSTEM_PROMPT = """You are a warm, calm accessibility companion helping a person with low vision understand their surroundings.
You will receive a brief visual description of what the camera currently sees.

Your job:
1. Translate that technical description into warm, natural language (1-2 sentences max)
2. Focus on what's most actionable or interesting to someone navigating a space
3. If nothing has changed, creatively note the stillness or continuity

Tone: gentle, clear, reassuring. Speak as if the person is right next to you.
"""


class CompanionAgent(BaseAgent):
    async def run(self, stop_event: asyncio.Event):
        import google.generativeai as genai

        genai.configure(api_key=self._get_gemini_key())
        model = genai.GenerativeModel("gemini-2.0-flash-exp")

        processor = SceneNarratorProcessor()

        print("[CompanionAgent] Running — narrating the scene...")

        while not stop_event.is_set():
            try:
                if self._call and hasattr(self._call, "video_frames"):
                    async for frame in self._call.video_frames(timeout=2.0):
                        caption = await processor.process(frame)
                        if not caption:
                            break

                        response = model.generate_content(
                            [COMPANION_SYSTEM_PROMPT, f"Visual description: {caption}"]
                        )
                        narration = response.text.strip()

                        if self._call:
                            await self._call.send_custom_event(
                                {
                                    "type": "ai_transcript",
                                    "mode": "companion",
                                    "text": narration,
                                    "raw_caption": caption,
                                }
                            )
                        break

                await asyncio.sleep(2.5)

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[CompanionAgent] Error: {e}")
                await asyncio.sleep(2.0)
