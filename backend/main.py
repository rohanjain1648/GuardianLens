"""
GuardianLens — FastAPI Backend Entry Point
Provides /join, /leave, and /events endpoints to spawn Vision AI agents.
"""
import asyncio
import os
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from typing import Dict, List, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent_runner import AgentRunner

# ── In-memory event bus ───────────────────────────────────────────────────────
# Maps call_id → list of pending events waiting to be consumed by the frontend
_event_bus: Dict[str, List[dict]] = defaultdict(list)


def push_event(call_id: str, event: dict):
    """Called by agents to push events into the bus."""
    _event_bus[call_id].append(event)
    # Cap at 100 queued events per call
    if len(_event_bus[call_id]) > 100:
        _event_bus[call_id] = _event_bus[call_id][-100:]

load_dotenv()

# ── Active agent tasks keyed by call_id ──────────────────────────────────────
active_agents: Dict[str, asyncio.Task] = {}
runner_instances: Dict[str, AgentRunner] = {}

AgentMode = Literal["coach", "sentinel", "companion", "body_language"]


class JoinRequest(BaseModel):
    mode: AgentMode
    call_id: str | None = None
    user_id: str | None = None


class JoinResponse(BaseModel):
    call_id: str
    user_id: str
    status: str


class LeaveRequest(BaseModel):
    call_id: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # Graceful shutdown — cancel all active agents
    for task in active_agents.values():
        task.cancel()
    await asyncio.gather(*active_agents.values(), return_exceptions=True)


app = FastAPI(
    title="GuardianLens Vision Agent API",
    description="Real-time multi-modal AI agents that watch, listen, and understand video.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "active_agents": len(active_agents)}


@app.post("/join", response_model=JoinResponse)
async def join(req: JoinRequest):
    call_id = req.call_id or f"guardian-{uuid.uuid4().hex[:8]}"
    user_id = req.user_id or f"agent-{req.mode}-{uuid.uuid4().hex[:6]}"

    if call_id in active_agents:
        raise HTTPException(status_code=409, detail="Agent already active for this call.")

    runner = AgentRunner(
        mode=req.mode,
        call_id=call_id,
        user_id=user_id,
        stream_api_key=os.environ["STREAM_API_KEY"],
        stream_api_secret=os.environ["STREAM_API_SECRET"],
    )
    runner_instances[call_id] = runner

    task = asyncio.create_task(runner.run())
    active_agents[call_id] = task

    # Cleanup when task finishes
    def _on_done(t: asyncio.Task):
        active_agents.pop(call_id, None)
        runner_instances.pop(call_id, None)

    task.add_done_callback(_on_done)

    return JoinResponse(call_id=call_id, user_id=user_id, status="joining")


@app.post("/leave")
async def leave(req: LeaveRequest):
    task = active_agents.get(req.call_id)
    runner = runner_instances.get(req.call_id)
    if not task:
        raise HTTPException(status_code=404, detail="No active agent for this call_id.")

    if runner:
        await runner.stop()
    task.cancel()
    _event_bus.pop(req.call_id, None)
    return {"status": "left", "call_id": req.call_id}


@app.get("/events/{call_id}")
async def get_events(call_id: str):
    """Drain and return all queued events for a call (polling endpoint)."""
    events = _event_bus.pop(call_id, [])
    _event_bus[call_id]  # re-create empty list via defaultdict
    return {"events": events, "count": len(events)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8000)),
        reload=True,
    )
