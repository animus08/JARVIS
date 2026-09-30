"""
JARVIS AI System - Server & WebSocket Test Suite
=================================================
Tests the FastAPI HTTP server and real-time WebSocket communication layer.
Uses FastAPI TestClient for HTTP endpoints and `websockets` for async WebSocket testing.
All hardware (voice, camera, ADB, hardware metrics) is fully mocked out.
"""

import os
import sys
import json
import time
import socket
import asyncio
import threading
from typing import List, Dict, Any
from unittest.mock import MagicMock, AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

# Ensure project root is importable
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# ─────────────────────────────────────────────────────────────────────────────
#  Pre-mock Hardware and Native Subsystems before server.app Import
# ─────────────────────────────────────────────────────────────────────────────

# Pre-populate sys.modules to prevent loading OpenCV / Mediapipe / TensorFlow
mock_cv2 = MagicMock()
mock_cv2.__version__ = "4.9.0"
sys.modules["cv2"] = mock_cv2
sys.modules["mediapipe"] = MagicMock()
sys.modules["core.gesture"] = MagicMock()

import uvicorn
import websockets
import server.app as server_module
from server.app import app, set_subsystems, manager as global_manager
from server.websocket_manager import WebSocketManager
from core.device_registry import DeviceRegistry


def get_free_port() -> int:
    """Finds an available TCP port on localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def is_ws_connected(ws) -> bool:
    """Returns True if the WebSocket connection is active across all websockets library versions."""
    if ws is None:
        return False
    if hasattr(ws, "state"):
        return ws.state.name in ("OPEN", "CONNECTING")
    if hasattr(ws, "open"):
        return bool(ws.open)
    if hasattr(ws, "closed"):
        return not bool(ws.closed)
    return True


# ─────────────────────────────────────────────────────────────────────────────
#  Test Server Fixture
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def fresh_server():
    """
    Spins up a fresh, isolated background uvicorn server instance
    with isolated WebSocketManager and mocked subsystems.
    """
    port = get_free_port()

    # Create fresh manager & device registry
    test_manager = WebSocketManager()
    test_registry = DeviceRegistry(ws_manager=test_manager)

    # Mock voice engine
    mock_voice = MagicMock()
    mock_voice.is_muted = False
    mock_voice.wake_word = "jarvis"

    # Mock gesture engine
    mock_gesture = MagicMock()
    mock_gesture.is_running = True
    def stop_gesture():
        mock_gesture.is_running = False
    def start_gesture():
        mock_gesture.is_running = True
    mock_gesture.stop.side_effect = stop_gesture
    mock_gesture.start.side_effect = start_gesture

    # Mock memory engine
    mock_memory = MagicMock()
    mock_memory.get_recent_conversations.return_value = [
        {"role": "user", "message": "hello", "timestamp": "2026-09-30T00:00:00"},
        {"role": "jarvis", "message": "Hi there!", "timestamp": "2026-09-30T00:00:01"}
    ]
    mock_memory.get_all_memories.return_value = {"user_name": "Anuj"}

    # Mock router & pc
    mock_router = MagicMock()
    mock_router.route = AsyncMock(return_value={"success": True, "message": "Routed"})

    # Bind mocked subsystems to server.app
    set_subsystems(
        mgr=test_manager,
        brn=MagicMock(),
        vc=mock_voice,
        gst=mock_gesture,
        reg=test_registry,
        ph=MagicMock(),
        pcc=MagicMock(),
        rtr=mock_router,
        mem=mock_memory,
        rem=MagicMock(),
        util=MagicMock(),
        doc=MagicMock(),
        brf=MagicMock()
    )
    server_module.first_connection = True

    # Start uvicorn server in a background daemon thread
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    srv = uvicorn.Server(config)
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()

    # Wait until server is listening
    start_time = time.time()
    while not srv.started:
        time.sleep(0.02)
        if time.time() - start_time > 5.0:
            raise RuntimeError("Uvicorn test server failed to start within 5s")

    ws_url = f"ws://127.0.0.1:{port}/ws"
    http_url = f"http://127.0.0.1:{port}"

    server_info = {
        "port": port,
        "ws_url": ws_url,
        "http_url": http_url,
        "manager": test_manager,
        "registry": test_registry,
        "voice": mock_voice,
        "gesture": mock_gesture,
        "memory": mock_memory,
        "router": mock_router,
    }

    yield server_info

    # Graceful shutdown
    srv.should_exit = True
    thread.join(timeout=2.0)


# ═══════════════════════════════════════════════════════════════════════════════
#  1. TestHTTPEndpoints — Static UI & REST Endpoints
# ═══════════════════════════════════════════════════════════════════════════════

class TestHTTPEndpoints:
    """Tests FastAPI HTTP routes and UI static file serving."""

    @pytest.fixture(autouse=True)
    def setup_client(self):
        self.client = TestClient(app)

    def test_root_returns_200(self):
        resp = self.client.get("/")
        assert resp.status_code == 200

    def test_root_returns_html(self):
        resp = self.client.get("/")
        assert resp.status_code == 200
        content_type = resp.headers.get("content-type", "")
        assert "text/html" in content_type
        assert "JARVIS" in resp.text or "jarvis" in resp.text.lower()

    def test_static_css_accessible(self):
        resp = self.client.get("/static/style.css")
        assert resp.status_code == 200
        content_type = resp.headers.get("content-type", "")
        assert "text/css" in content_type

    def test_invalid_route_returns_404(self):
        resp = self.client.get("/nonexistent_endpoint_xyz")
        assert resp.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════════
#  2. TestWebSocketConnection — Connection Lifecycle
# ═══════════════════════════════════════════════════════════════════════════════

class TestWebSocketConnection:
    """Tests real-time WebSocket connection establishment and initial sync handshake."""

    @pytest.mark.asyncio
    async def test_websocket_connects_successfully(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            assert is_ws_connected(ws)

    @pytest.mark.asyncio
    async def test_websocket_receives_system_status_on_connect(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
            data = json.loads(raw)
            assert isinstance(data, dict)
            assert data.get("type") == "system_status"
            assert "JARVIS ONLINE" in data.get("status", "")

    @pytest.mark.asyncio
    async def test_websocket_receives_device_status_after_connect(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            found_device_status = False
            # Read messages for up to 3 seconds
            end_time = time.time() + 3.0
            while time.time() < end_time:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
                    msg = json.loads(raw)
                    if msg.get("type") == "device_status":
                        found_device_status = True
                        break
                except asyncio.TimeoutError:
                    break

            assert found_device_status, "Did not receive 'device_status' message after connect"

    @pytest.mark.asyncio
    async def test_websocket_receives_history_sync(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            found_history = False
            end_time = time.time() + 3.0
            while time.time() < end_time:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
                    msg = json.loads(raw)
                    if msg.get("type") == "history_sync":
                        found_history = True
                        assert "history" in msg
                        assert len(msg["history"]) > 0
                        break
                except asyncio.TimeoutError:
                    break

            assert found_history, "Did not receive 'history_sync' message after connect"

    @pytest.mark.asyncio
    async def test_multiple_clients_connect_simultaneously(self, fresh_server):
        manager = fresh_server["manager"]
        ws_url = fresh_server["ws_url"]

        async with websockets.connect(ws_url) as ws1, \
                   websockets.connect(ws_url) as ws2, \
                   websockets.connect(ws_url) as ws3:

            # All 3 receive system_status message
            m1 = json.loads(await asyncio.wait_for(ws1.recv(), timeout=5.0))
            m2 = json.loads(await asyncio.wait_for(ws2.recv(), timeout=5.0))
            m3 = json.loads(await asyncio.wait_for(ws3.recv(), timeout=5.0))

            assert m1.get("type") == "system_status"
            assert m2.get("type") == "system_status"
            assert m3.get("type") == "system_status"

            # Assert manager.connections has length 3
            assert len(manager.connections) == 3

    @pytest.mark.asyncio
    async def test_client_disconnect_handled_gracefully(self, fresh_server):
        manager = fresh_server["manager"]
        ws_url = fresh_server["ws_url"]

        # Connect one persistent client
        async with websockets.connect(ws_url) as ws_persistent:
            initial_count = len(manager.connections)
            assert initial_count == 1

            # Connect and immediately close second client
            ws_temp = await websockets.connect(ws_url)
            assert len(manager.connections) == 2
            await ws_temp.close()

            # Small pause for disconnect loop to update manager
            await asyncio.sleep(0.1)

            # Assert manager.connections returns to 1
            assert len(manager.connections) == 1


# ═══════════════════════════════════════════════════════════════════════════════
#  3. TestWebSocketEvents — Event Processing & Routing
# ═══════════════════════════════════════════════════════════════════════════════

class TestWebSocketEvents:
    """Tests client-to-server WebSocket events and reactive broadcasts."""

    @pytest.mark.asyncio
    async def test_toggle_voice_event(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            # Drain initial handshake messages
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            # Send toggle_voice -> False
            await ws.send(json.dumps({"type": "toggle_voice", "enabled": False}))

            # Expect broadcast voice_status with active: False
            raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
            msg = json.loads(raw)
            assert msg.get("type") == "voice_status"
            assert msg.get("active") is False

    @pytest.mark.asyncio
    async def test_toggle_voice_enable(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            # Drain initial messages
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            # Send toggle_voice -> True
            await ws.send(json.dumps({"type": "toggle_voice", "enabled": True}))

            raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
            msg = json.loads(raw)
            assert msg.get("type") == "voice_status"
            assert msg.get("active") is True

    @pytest.mark.asyncio
    async def test_device_clicked_event(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            await ws.send(json.dumps({"type": "device_clicked", "device_id": "laptop"}))

            raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
            msg = json.loads(raw)
            assert msg.get("type") == "device_clicked_ack"
            assert msg.get("device_id") == "laptop"

    @pytest.mark.asyncio
    async def test_device_clicked_unknown_device(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            # Unknown device should not crash server
            await ws.send(json.dumps({"type": "device_clicked", "device_id": "nonexistent_device"}))
            await asyncio.sleep(0.2)
            assert is_ws_connected(ws)

    @pytest.mark.asyncio
    async def test_toggle_camera_close(self, fresh_server):
        fresh_server["gesture"].is_running = True

        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            await ws.send(json.dumps({"type": "toggle_camera", "action": "close"}))

            raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
            msg = json.loads(raw)
            assert msg.get("type") == "camera_status"
            assert msg.get("status") == "closed"

    @pytest.mark.asyncio
    async def test_toggle_camera_open(self, fresh_server):
        fresh_server["gesture"].is_running = False

        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            await ws.send(json.dumps({"type": "toggle_camera", "action": "open"}))

            raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
            msg = json.loads(raw)
            assert msg.get("type") == "camera_status"
            assert msg.get("status") == "open"

    @pytest.mark.asyncio
    async def test_refresh_adb_event(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            await ws.send(json.dumps({"type": "refresh_adb"}))
            await asyncio.sleep(0.2)
            assert is_ws_connected(ws)

    @pytest.mark.asyncio
    async def test_test_voice_event(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            await ws.send(json.dumps({"type": "test_voice"}))
            await asyncio.sleep(0.2)
            assert fresh_server["voice"].speak.called or is_ws_connected(ws)

    @pytest.mark.asyncio
    async def test_update_wake_word_event(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            await ws.send(json.dumps({"type": "update_wake_word", "wake_word": "computer"}))
            await asyncio.sleep(0.2)
            assert fresh_server["voice"].wake_word == "computer"

    @pytest.mark.asyncio
    async def test_invalid_json_handled(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            # Send non-JSON payload string
            await ws.send("not json at all")
            await asyncio.sleep(0.1)

            # Server must not crash and connection remains open
            assert is_ws_connected(ws)

    @pytest.mark.asyncio
    async def test_unknown_event_type_handled(self, fresh_server):
        async with websockets.connect(fresh_server["ws_url"]) as ws:
            await asyncio.sleep(0.1)
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

            await ws.send(json.dumps({"type": "completely_unknown_event"}))
            await asyncio.sleep(0.1)
            assert is_ws_connected(ws)


# ═══════════════════════════════════════════════════════════════════════════════
#  4. TestWebSocketBroadcast — Multi-Client Broadcast
# ═══════════════════════════════════════════════════════════════════════════════

class TestWebSocketBroadcast:
    """Tests server-initiated broadcasts across multiple connected clients."""

    @pytest.mark.asyncio
    async def test_broadcast_reaches_all_clients(self, fresh_server):
        manager = fresh_server["manager"]
        ws_url = fresh_server["ws_url"]

        async with websockets.connect(ws_url) as ws1, \
                   websockets.connect(ws_url) as ws2, \
                   websockets.connect(ws_url) as ws3:

            # Drain handshake
            await asyncio.sleep(0.1)
            for ws in (ws1, ws2, ws3):
                while True:
                    try:
                        await asyncio.wait_for(ws.recv(), timeout=0.05)
                    except asyncio.TimeoutError:
                        break

            # Trigger server broadcast
            broadcast_payload = {"type": "agent_status", "status": "all_green", "data": "test_data"}
            await manager.broadcast(broadcast_payload)

            # Assert all 3 receive message
            m1 = json.loads(await asyncio.wait_for(ws1.recv(), timeout=5.0))
            m2 = json.loads(await asyncio.wait_for(ws2.recv(), timeout=5.0))
            m3 = json.loads(await asyncio.wait_for(ws3.recv(), timeout=5.0))

            assert m1.get("type") == "agent_status"
            assert m2.get("type") == "agent_status"
            assert m3.get("type") == "agent_status"

    @pytest.mark.asyncio
    async def test_broadcast_skips_disconnected_client(self, fresh_server):
        manager = fresh_server["manager"]
        ws_url = fresh_server["ws_url"]

        ws1 = await websockets.connect(ws_url)
        ws2 = await websockets.connect(ws_url)

        # Drain handshake
        await asyncio.sleep(0.1)
        for ws in (ws1, ws2):
            while True:
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    break

        # Disconnect client 2
        await ws2.close()
        await asyncio.sleep(0.05)

        # Trigger broadcast
        payload = {"type": "system_status", "status": "UPDATE"}
        await manager.broadcast(payload)

        # Client 1 receives cleanly
        m1 = json.loads(await asyncio.wait_for(ws1.recv(), timeout=5.0))
        assert m1.get("type") == "system_status"
        assert m1.get("status") == "UPDATE"

        await ws1.close()

    @pytest.mark.asyncio
    async def test_broadcast_empty_connections_no_crash(self, fresh_server):
        manager = fresh_server["manager"]
        # Clear connections
        manager.connections.clear()
        assert len(manager.connections) == 0

        # Broadcast with zero connections must not crash
        await manager.broadcast({"type": "system_status", "status": "IDLE"})


# ═══════════════════════════════════════════════════════════════════════════════
#  5. TestWebSocketMessageFormat — Validation of Message Schema
# ═══════════════════════════════════════════════════════════════════════════════

class TestWebSocketMessageFormat:
    """Validates structural schema and JSON compliance for all WebSocket payloads."""

    VALID_MESSAGE_TYPES = {
        "system_status",
        "device_status",
        "history_sync",
        "jarvis_speak",
        "voice_status",
        "camera_status",
        "agent_status",
        "device_clicked_ack",
        "action_result",
        "command_result"
    }

    @pytest.mark.asyncio
    async def test_message_format_compliance(self, fresh_server):
        messages = []

        async with websockets.connect(fresh_server["ws_url"]) as ws:
            # Collect all messages received within 3 seconds
            end_time = time.time() + 3.0
            while time.time() < end_time:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=0.8)
                    messages.append(raw)
                except asyncio.TimeoutError:
                    break

        assert len(messages) >= 2, f"Expected at least 2 handshake messages, got {len(messages)}"

        for raw_msg in messages:
            # 1. Assert valid JSON
            try:
                parsed = json.loads(raw_msg)
            except Exception as e:
                pytest.fail(f"WebSocket message was not valid JSON: '{raw_msg}' ({e})")

            # 2. Assert type key exists
            assert "type" in parsed, f"Message missing 'type' key: {parsed}"

            # 3. Assert type value is one of the known valid types
            msg_type = parsed["type"]
            assert msg_type in self.VALID_MESSAGE_TYPES, \
                f"Unknown WebSocket message type: '{msg_type}'. Known: {self.VALID_MESSAGE_TYPES}"

            # 4. Assert message can be parsed and is a dictionary
            assert isinstance(parsed, dict)
