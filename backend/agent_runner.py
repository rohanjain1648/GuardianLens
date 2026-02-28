"""
AgentRunner — Dispatches the correct Vision Agent based on mode.
"""
import asyncio
from typing import Literal

AgentMode = Literal["coach", "sentinel", "companion", "body_language"]


class AgentRunner:
    def __init__(
        self,
        mode: AgentMode,
        call_id: str,
        user_id: str,
        stream_api_key: str,
        stream_api_secret: str,
    ):
        self.mode = mode
        self.call_id = call_id
        self.user_id = user_id
        self.stream_api_key = stream_api_key
        self.stream_api_secret = stream_api_secret
        self._agent = None
        self._stop_event = asyncio.Event()

    def _build_agent(self):
        """Instantiate the correct agent class based on mode."""
        from agents.coach_agent import CoachAgent
        from agents.sentinel_agent import SentinelAgent
        from agents.companion_agent import CompanionAgent
        from agents.body_language_agent import BodyLanguageAgent

        kwargs = dict(
            call_id=self.call_id,
            user_id=self.user_id,
            api_key=self.stream_api_key,
            api_secret=self.stream_api_secret,
        )

        mapping = {
            "coach": CoachAgent,
            "sentinel": SentinelAgent,
            "companion": CompanionAgent,
            "body_language": BodyLanguageAgent,
        }
        cls = mapping[self.mode]
        return cls(**kwargs)

    async def run(self):
        """Connect to the Stream call and run the agent event loop."""
        self._agent = self._build_agent()
        try:
            await self._agent.connect()
            await self._agent.run(stop_event=self._stop_event)
        except asyncio.CancelledError:
            pass
        finally:
            await self._agent.disconnect()

    async def stop(self):
        """Signal the agent to stop gracefully."""
        self._stop_event.set()
        if self._agent:
            await self._agent.disconnect()
