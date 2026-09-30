"""
JARVIS AI System - WebSocket Connection Manager
Manages all active WebSocket connections and broadcasts messages to all clients.
"""

import json
from fastapi import WebSocket
from starlette.websockets import WebSocketState


class WebSocketManager:
    """Manages WebSocket connections and provides broadcast functionality."""

    def __init__(self):
        self.connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        if websocket not in self.connections:
            self.connections.append(websocket)
        print(f"[WS Manager] Client connected -- {len(self.connections)} active")

    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection from the active list."""
        if websocket in self.connections:
            self.connections.remove(websocket)
            print(f"[WS Manager] Client disconnected -- {len(self.connections)} active")

    async def broadcast(self, data_dict: dict):
        """Broadcast a JSON message to all connected clients."""
        disconnected = []
        is_high_freq = data_dict.get("type") in ["camera_frame", "gesture_skeleton"]

        for ws in list(self.connections):
            try:
                if ws.client_state == WebSocketState.CONNECTED:
                    await ws.send_json(data_dict)
                else:
                    disconnected.append(ws)
            except Exception:
                # If high-frequency frame payload failed due to transient buffer lag, drop frame without dropping connection
                if is_high_freq and getattr(ws, 'client_state', None) == WebSocketState.CONNECTED:
                    pass
                else:
                    disconnected.append(ws)

        for ws in disconnected:
            self.disconnect(ws)

