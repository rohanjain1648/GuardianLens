"""
SceneNarratorProcessor — Moondream VLM rolling scene captioner for the Companion agent.
Maintains a deduped rolling context of captions and only emits on meaningful changes.
"""
import asyncio
from collections import deque
from typing import Optional

import numpy as np


class SceneNarratorProcessor:
    """
    Uses Moondream to caption frames, maintains a 5-caption rolling context,
    and filters duplicate/static scenes to avoid repetitive narration.
    """

    def __init__(self, caption_interval: float = 2.0, similarity_threshold: float = 0.75):
        self._model = None
        self._caption_history: deque = deque(maxlen=5)
        self._last_caption: str = ""
        self.caption_interval = caption_interval

    def _load_model(self):
        if self._model is None:
            try:
                from transformers import AutoModelForCausalLM, AutoTokenizer
                import torch

                model_id = "vikhyatk/moondream2"
                revision = "2024-08-26"
                self._tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision)
                self._model = AutoModelForCausalLM.from_pretrained(
                    model_id,
                    trust_remote_code=True,
                    revision=revision,
                )
                self._model.eval()
                print("[SceneNarratorProcessor] Moondream loaded.")
            except Exception as e:
                print(f"[SceneNarratorProcessor] Could not load Moondream: {e}")
                self._model = "fallback"
        return self._model

    def _caption_frame(self, frame) -> str:
        model = self._load_model()
        if model == "fallback" or model is None:
            return "A room with various objects visible."

        try:
            from PIL import Image
            if isinstance(frame, np.ndarray):
                img = Image.fromarray(frame)
            else:
                img = frame

            enc_img = self._model.encode_image(img)
            caption = self._model.answer_question(
                enc_img,
                "Describe what you see in the scene in one sentence.",
                self._tokenizer,
            )
            return caption.strip()
        except Exception as e:
            print(f"[SceneNarratorProcessor] Caption error: {e}")
            return ""

    def _is_significant_change(self, new_caption: str) -> bool:
        """Check if the new caption adds meaningful new information."""
        if not self._last_caption:
            return True
        # Simple word overlap heuristic
        old_words = set(self._last_caption.lower().split())
        new_words = set(new_caption.lower().split())
        if not old_words:
            return True
        overlap = len(old_words & new_words) / len(old_words | new_words)
        return overlap < 0.8  # 80% overlap = basically the same scene

    async def process(self, frame) -> Optional[str]:
        """Caption the frame and return description if meaningfully different."""
        try:
            loop = asyncio.get_event_loop()
            caption = await loop.run_in_executor(None, self._caption_frame, frame)

            if not caption:
                return None

            self._caption_history.append(caption)

            if self._is_significant_change(caption):
                self._last_caption = caption
                # Provide rolling context for richer narration
                context = " | ".join(list(self._caption_history)[-3:])
                return context

            # Even if static, occasionally narrate to reassure user
            if len(self._caption_history) % 5 == 0:
                return f"The scene remains steady: {caption}"

            return None

        except Exception as e:
            print(f"[SceneNarratorProcessor] Error: {e}")
            return None
