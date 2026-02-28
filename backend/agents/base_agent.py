"""
BaseAgent — Shared Stream WebRTC connection logic for all GuardianLens agents.
"""
import asyncio
import os
from abc import ABC, abstractmethod

from dotenv import load_dotenv

load_dotenv()


class BaseAgent(ABC):
    """
    Provides shared connect/disconnect logic via the Stream Video SDK.
    Subclasses implement `run()` with their specific processor pipeline.
    """

    def __init__(self, call_id: str, user_id: str, api_key: str, api_secret: str):
        self.call_id = call_id
        self.user_id = user_id
        self.api_key = api_key
        self.api_secret = api_secret
        self._client = None
        self._call = None

    async def connect(self):
        """Join the Stream call as an AI agent participant."""
        try:
            from vision_agents.integrations.getstream import StreamVideoClient
            self._client = StreamVideoClient(
                api_key=self.api_key,
                api_secret=self.api_secret,
                user_id=self.user_id,
            )
            self._call = await self._client.join_call(
                call_type="default",
                call_id=self.call_id,
                create=True,
            )
            print(f"[{self.__class__.__name__}] Joined call: {self.call_id}")
        except Exception as e:
            print(f"[{self.__class__.__name__}] Connect error: {e}")
            raise

    async def disconnect(self):
        """Leave the Stream call gracefully."""
        try:
            if self._call:
                await self._call.leave()
            if self._client:
                await self._client.close()
        except Exception as e:
            print(f"[{self.__class__.__name__}] Disconnect error: {e}")

    @abstractmethod
    async def run(self, stop_event: asyncio.Event):
        """Main agent loop — implement in each subclass."""
        ...

    def _get_gemini_key(self) -> str:
        key = os.getenv("GEMINI_API_KEY", "")
        if not key:
            raise ValueError("GEMINI_API_KEY not set in .env")
        return key

    def _get_elevenlabs_key(self) -> str:
        return os.getenv("ELEVENLABS_API_KEY", "")

    def _get_voice_id(self) -> str:
        return os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
