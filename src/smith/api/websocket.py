"""WebSocket endpoint for real-time agent interaction."""

from __future__ import annotations

import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    await ws.send_json({"type": "connected", "message": "SMITH agent ready"})
    try:
        while True:
            data = await ws.receive_text()
            payload = json.loads(data)
            await ws.send_json({
                "type": "ack",
                "received": payload,
            })
    except WebSocketDisconnect:
        pass
