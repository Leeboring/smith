"""REST API routes for the SMITH safety agent."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, UploadFile
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from smith.agents.state import (
    DutyContext,
    MediaInput,
    SmithAgentState,
    UserProfile,
    UserRole,
)

router = APIRouter(prefix="/api/v1", tags=["agent"])


# ── Request / Response models ────────────────────────────────────────────────


class ChatRequest(BaseModel):
    session_id: str = ""
    user_id: str = "anonymous"
    user_name: str = "操作员"
    user_role: str = "operator"
    department: str = ""
    location: str = ""
    message: str
    image_urls: list[str] = []  # base64 data URLs


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    context: str
    tool_calls: list[dict[str, Any]] = []


# ── Agent dependency ─────────────────────────────────────────────────────────


_agent_graph: Any = None  # set by main.py on startup


def get_agent():
    if _agent_graph is None:
        raise RuntimeError("Agent graph not initialized")
    return _agent_graph


def set_agent_graph(graph: Any) -> None:
    global _agent_graph
    _agent_graph = graph


# ── Routes ───────────────────────────────────────────────────────────────────


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, graph=Depends(get_agent)):
    """Main chat endpoint: send a message and get the agent's reply."""
    session_id = req.session_id or uuid.uuid4().hex[:8]

    user = UserProfile(
        user_id=req.user_id,
        name=req.user_name,
        role=UserRole(req.user_role) if req.user_role in UserRole._value2member_map_ else UserRole.OPERATOR,
        department=req.department,
        location=req.location,
    )

    human_msg = HumanMessage(content=req.message)
    multi_modal: list[MediaInput] = [
        MediaInput(type="image", data_url=url) for url in req.image_urls
    ]

    initial_state: SmithAgentState = {
        "messages": [human_msg],
        "session_id": session_id,
        "user": user,
        "context": DutyContext.GENERAL,
        "multi_modal": multi_modal,
        "alerts": [],
        "agent_outputs": {},
        "next_agent": "",
        "error": "",
    }

    result = await graph.ainvoke(initial_state)

    reply = ""
    tool_calls: list[dict] = []
    for msg in result.get("messages", []):
        if hasattr(msg, "content") and msg.content:  # type: ignore[union-attr]
            if msg.type == "ai":  # type: ignore[union-attr]
                reply = str(msg.content)  # type: ignore[union-attr]
        if hasattr(msg, "tool_calls") and msg.tool_calls:  # type: ignore[union-attr]
            for tc in msg.tool_calls:  # type: ignore[union-attr]
                tool_calls.append({
                    "name": tc.get("name", ""),
                    "args": tc.get("args", {}),
                })

    return ChatResponse(
        session_id=session_id,
        reply=reply,
        context=result.get("context", "general"),
        tool_calls=tool_calls,
    )


@router.get("/session/{session_id}")
async def get_session(session_id: str) -> dict:
    """Placeholder for session retrieval."""
    return {"session_id": session_id, "message_count": 0}
