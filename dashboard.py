"""Live web dashboard for watching the iPhone AI agent."""

import asyncio
import json
import os
import threading
from dataclasses import dataclass, field
from typing import Callable, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="iPhone AI Agent Dashboard")


class GoalRequest(BaseModel):
    goal: str


@dataclass
class AgentState:
    goal: str = ""
    step: int = 0
    max_steps: int = 50
    status: str = "idle"
    screenshot_base64: Optional[str] = None
    thinking: str = ""
    action: dict = field(default_factory=dict)
    history: list = field(default_factory=list)


state = AgentState()
connected_clients: list[WebSocket] = []
_agent_ref: list = []
_event_loop: Optional[asyncio.AbstractEventLoop] = None


def set_agent(agent):
    _agent_ref.clear()
    _agent_ref.append(agent)
    _start_mirror_thread()


async def broadcast(data: dict):
    message = json.dumps(data)
    disconnected = []
    for ws in connected_clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        if ws in connected_clients:
            connected_clients.remove(ws)


def _build_state_payload() -> dict:
    return {
        "goal": state.goal,
        "step": state.step,
        "max_steps": state.max_steps,
        "status": state.status,
        "screenshot": state.screenshot_base64,
        "thinking": state.thinking,
        "action": state.action,
        "history_len": len(state.history),
        "last_actions": state.history[-10:] if state.history else [],
    }


def update_state(**kwargs):
    """Update agent state — called from the agent's sync thread."""
    for key, value in kwargs.items():
        if hasattr(state, key):
            setattr(state, key, value)

    # Clear screenshot from broadcast payload on completion to free memory
    # (live mirror fetches its own fresh screenshots)
    if state.status in ("completed", "failed", "idle"):
        state.screenshot_base64 = None

    data = _build_state_payload()

    # Schedule broadcast on the uvicorn event loop (thread-safe)
    if _event_loop:
        try:
            asyncio.run_coroutine_threadsafe(broadcast(data), _event_loop)
        except RuntimeError:
            pass  # loop closed, ignore


@app.on_event("startup")
async def on_startup():
    global _event_loop
    _event_loop = asyncio.get_event_loop()


@app.get("/", response_class=HTMLResponse)
async def index():
    template_path = os.path.join(os.path.dirname(__file__), "templates", "dashboard.html")
    with open(template_path) as f:
        return HTMLResponse(content=f.read())


@app.get("/api/status")
async def api_status():
    return _build_state_payload()


@app.post("/api/goal")
async def submit_goal(req: GoalRequest):
    if not _agent_ref:
        return {"error": "Agent not connected"}
    if state.status == "running":
        return {"error": "Agent is already running a goal"}
    agent = _agent_ref[0]
    thread = threading.Thread(target=lambda: agent.run(req.goal), daemon=True)
    thread.start()
    return {"status": "started", "goal": req.goal}


@app.post("/api/stop")
async def stop_goal():
    if _agent_ref and state.status == "running":
        _agent_ref[0]._stop_requested = True
        return {"status": "stopping"}
    return {"status": "not_running"}


_mirror_cache = {"b64": None, "fmt": "jpeg"}
_mirror_lock = threading.Lock()


def _mirror_worker():
    """Background thread that continuously fetches + compresses screenshots."""
    import base64 as b64mod, io
    from PIL import Image
    while True:
        try:
            if not _agent_ref:
                time.sleep(0.5)
                continue
            agent = _agent_ref[0]
            wda = getattr(agent, 'wda', agent)
            raw_b64 = wda.screenshot_base64()
            img_bytes = b64mod.b64decode(raw_b64)
            img = Image.open(io.BytesIO(img_bytes))
            if img.width > 480:
                ratio = 480 / img.width
                img = img.resize((480, int(img.height * ratio)), Image.LANCZOS)
            buf = io.BytesIO()
            img.convert("RGB").save(buf, format="JPEG", quality=55)
            compressed = b64mod.b64encode(buf.getvalue()).decode()
            with _mirror_lock:
                _mirror_cache["b64"] = compressed
        except Exception:
            time.sleep(0.3)


import time
_mirror_started = False

def _start_mirror_thread():
    global _mirror_started
    if _mirror_started:
        return
    _mirror_started = True
    t = threading.Thread(target=_mirror_worker, daemon=True)
    t.start()


@app.get("/api/screenshot")
async def live_screenshot():
    """Return the latest cached compressed screenshot (near-instant response)."""
    with _mirror_lock:
        return {"screenshot": _mirror_cache["b64"], "fmt": _mirror_cache["fmt"]}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    connected_clients.append(ws)
    await ws.send_text(json.dumps(_build_state_payload()))
    try:
        while True:
            msg = await ws.receive_text()
            try:
                data = json.loads(msg)
                if data.get("type") == "goal" and data.get("goal") and _agent_ref:
                    if state.status != "running":
                        agent = _agent_ref[0]
                        thread = threading.Thread(target=lambda g=data["goal"]: agent.run(g), daemon=True)
                        thread.start()
                elif data.get("type") == "stop" and _agent_ref:
                    _agent_ref[0]._stop_requested = True
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        if ws in connected_clients:
            connected_clients.remove(ws)
