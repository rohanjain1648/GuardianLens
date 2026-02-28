"""
CoachAgent — Real-time sport/posture coaching with YOLO pose + Gemini.
Counts reps, scores form, and delivers live voice feedback like a personal trainer.
"""
import asyncio
import json
import os

from agents.base_agent import BaseAgent
from processors.rep_counter import RepCounterProcessor


COACH_SYSTEM_PROMPT = """You are an elite personal trainer and biomechanics expert.
You are watching a live video feed of someone exercising.
You will receive a JSON snapshot every few seconds with:
- rep_count: number of reps completed
- current_exercise: detected exercise type
- form_score: a 0-10 score for their current form
- joint_angles: key joint angle readings

Your response must be:
1. Concise (1-3 sentences max)
2. Encouraging but honest about form issues
3. Specific — mention the exact body part to correct
4. Natural — speak as if you're in the room with them

Do NOT repeat yourself excessively. Vary your feedback.
"""


class CoachAgent(BaseAgent):
    async def run(self, stop_event: asyncio.Event):
        import google.generativeai as genai

        genai.configure(api_key=self._get_gemini_key())
        model = genai.GenerativeModel("gemini-2.0-flash-exp")

        processor = RepCounterProcessor()
        last_rep_count = 0

        print("[CoachAgent] Running — watching for exercise movements...")

        while not stop_event.is_set():
            try:
                # Get latest processed data from the rep counter
                if self._call and hasattr(self._call, "video_frames"):
                    async for frame in self._call.video_frames(timeout=4.0):
                        signal = await processor.process(frame)
                        if signal is None:
                            continue

                        # Only coach when reps change or every ~8 reps
                        if (
                            signal["rep_count"] != last_rep_count
                            or signal["form_score"] < 5
                        ):
                            last_rep_count = signal["rep_count"]
                            prompt = f"Athlete data snapshot:\n{json.dumps(signal, indent=2)}"

                            response = model.generate_content(
                                [COACH_SYSTEM_PROMPT, prompt],
                                stream=True,
                            )

                            full_text = ""
                            for chunk in response:
                                full_text += chunk.text

                            # Send transcript back via custom event
                            if self._call:
                                await self._call.send_custom_event(
                                    {
                                        "type": "ai_transcript",
                                        "mode": "coach",
                                        "text": full_text,
                                        "data": signal,
                                    }
                                )
                            break

                await asyncio.sleep(4.0)

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[CoachAgent] Error: {e}")
                await asyncio.sleep(2.0)
