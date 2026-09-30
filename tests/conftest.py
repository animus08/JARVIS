"""
JARVIS Test Suite - Shared Fixtures & Configuration
Provides mocked instances of all JARVIS subsystems for isolated testing.
No microphone, no camera, no ADB, no internet required.
"""

import os
import sys
import sqlite3
import tempfile
import asyncio

import pytest

# Ensure the project root is on sys.path so `core.*` and `skills.*` imports resolve
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)




# ─────────────────────────────────────────────────────────────────────────────
#  Temporary SQLite DB
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def tmp_db(tmp_path):
    """Return path to a fresh, temporary SQLite database file."""
    return str(tmp_path / "test_jarvis.db")


# ─────────────────────────────────────────────────────────────────────────────
#  Mock WebSocket Manager
# ─────────────────────────────────────────────────────────────────────────────

class _FakeWSManager:
    """Records all broadcast calls instead of sending over a real WebSocket."""

    def __init__(self):
        self.messages: list[dict] = []

    async def broadcast(self, data_dict: dict):
        self.messages.append(data_dict)

    async def connect(self, websocket):
        pass

    def disconnect(self, websocket):
        pass


@pytest.fixture
def fake_ws():
    return _FakeWSManager()


# ─────────────────────────────────────────────────────────────────────────────
#  Mock Voice Engine
# ─────────────────────────────────────────────────────────────────────────────

class _FakeVoice:
    """Records spoken text without playing any audio."""

    def __init__(self):
        self.spoken: list[str] = []
        self.is_listening = False
        self.is_muted = False
        self.is_speaking = False
        self.continuous_mode = False
        self.loop = None

    def speak(self, text: str):
        self.spoken.append(text)

    def start(self):
        self.is_listening = True

    def stop(self):
        self.is_listening = False

    def toggle_mute(self, muted: bool):
        self.is_muted = muted


@pytest.fixture
def fake_voice():
    return _FakeVoice()


# ─────────────────────────────────────────────────────────────────────────────
#  Real MemoryEngine (uses temp DB)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def memory_engine(tmp_db):
    from core.memory import MemoryEngine
    return MemoryEngine(db_path=tmp_db)


# ─────────────────────────────────────────────────────────────────────────────
#  Real ReminderEngine (uses temp DB + fake voice + fake ws)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def reminder_engine(tmp_db, fake_voice, fake_ws):
    from core.reminders import ReminderEngine
    return ReminderEngine(voice_engine=fake_voice, ws_manager=fake_ws, db_path=tmp_db)


# ─────────────────────────────────────────────────────────────────────────────
#  Real UtilitiesEngine (no API key — weather returns graceful error)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def utilities_engine():
    from core.utilities import UtilitiesEngine
    return UtilitiesEngine(weather_api_key="")


# ─────────────────────────────────────────────────────────────────────────────
#  Mock Device Registry (no ADB, JSON config not on disk)
# ─────────────────────────────────────────────────────────────────────────────

class _FakeDeviceRegistry:
    """Provides a canned device list without touching ADB."""

    def __init__(self):
        self.devices = {
            "laptop": {"id": "laptop", "type": "pc", "connected": True,
                       "display_label": "My Laptop", "icon": "💻",
                       "name": "My Laptop"},
            "phone_1": {"id": "phone_1", "type": "android", "connected": False,
                        "adb_serial": "127.0.0.1:5555",
                        "display_label": "Phone 1", "icon": "📱",
                        "name": "Phone 1"},
        }

    def get_device(self, device_id: str):
        return self.devices.get(device_id)

    def get_connected_android_devices(self):
        return [d for d in self.devices.values() if d["type"] == "android" and d["connected"]]

    def get_all_android_serials(self):
        return [d["adb_serial"] for d in self.devices.values()
                if d["type"] == "android" and d["connected"] and d.get("adb_serial")]

    def reload_config(self):
        pass


@pytest.fixture
def fake_registry():
    return _FakeDeviceRegistry()


# ─────────────────────────────────────────────────────────────────────────────
#  PCController (mocked pyautogui + subprocess to avoid real hardware)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def pc_controller(fake_ws, monkeypatch):
    """
    Builds a real PCController but patches pyautogui.screenshot and
    subprocess.Popen so no real hardware is touched.
    """
    import unittest.mock as mock

    # Patch pyautogui at module level before import
    fake_pyautogui = mock.MagicMock()
    monkeypatch.setitem(sys.modules, "pyautogui", fake_pyautogui)

    from core.pc_control import PCController
    import core.pc_control
    monkeypatch.setattr(core.pc_control, "pyautogui", fake_pyautogui)

    pc = PCController(ws_manager=fake_ws)
    # Ensure subprocess.Popen does nothing
    monkeypatch.setattr("subprocess.Popen", mock.MagicMock())
    return pc


# ─────────────────────────────────────────────────────────────────────────────
#  PhoneController (no ADB — always offline)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def phone_controller(fake_registry):
    from core.phone_control import PhoneController
    return PhoneController(device_registry=fake_registry)


# ─────────────────────────────────────────────────────────────────────────────
#  BriefingEngine
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def briefing_engine(reminder_engine, utilities_engine, memory_engine):
    from core.briefing import BriefingEngine
    return BriefingEngine(
        reminder_engine=reminder_engine,
        utilities_engine=utilities_engine,
        memory_engine=memory_engine,
        weather_api_key=""
    )


# ─────────────────────────────────────────────────────────────────────────────
#  DocHelper (uses a mock brain)
# ─────────────────────────────────────────────────────────────────────────────

class _FakeBrainForDoc:
    """Minimal brain stub for DocHelper tests."""
    client = None
    model = "test-model"

@pytest.fixture
def doc_helper():
    from core.doc_helper import DocHelper
    return DocHelper(brain=_FakeBrainForDoc())
