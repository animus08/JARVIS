"""
JARVIS AI System - Master Entry Point
Integrates all core modules (Brain, Voice, Gesture, Device Registry, Phone & PC Control)
and starts the FastAPI web server with 3D Holographic UI.
"""

import os
import sys
import time
import asyncio
import threading
import webbrowser   # open web browser automatically
import uvicorn
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BANNER = r"""
      ██╗  █████╗  ██████╗  ██╗   ██╗ ██╗ ███████╗
      ██║ ██╔══██╗ ██╔══██╗ ██║   ██║ ██║ ██╔════╝
      ██║ ███████║ ██████╔╝ ██║   ██║ ██║ ███████╗
 ██   ██║ ██╔══██║ ██╔══██╗ ╚██╗ ██╔╝ ██║ ╚════██║
 ╚█████╔╝ ██║  ██║ ██║  ██║  ╚████╔╝  ██║ ███████║
  ╚════╝  ╚═╝  ╚═╝ ╚═╝  ╚═╝   ╚═══╝   ╚═╝ ╚══════╝

   ==========================================================
          J.A.R.V.I.S. -- A.I. SYSTEM v2.0
          Just A Rather Very Intelligent System
   ==========================================================
"""

from server.websocket_manager import WebSocketManager
from core.device_registry import DeviceRegistry
from core.brain import JarvisBrain
from core.phone_control import PhoneController
from core.pc_control import PCController
from core.router import CommandRouter
from core.voice import VoiceEngine
from core.gesture import GestureEngine
from core.memory import MemoryEngine
from core.reminders import ReminderEngine
from core.utilities import UtilitiesEngine
from core.doc_helper import DocHelper
from core.briefing import BriefingEngine
from server.app import app, set_subsystems, handle_command

# Agent executor import (optional — JARVIS works without it)
try:
    from core.agent_executor import JarvisAgentExecutor
    AGENT_AVAILABLE = True
except ImportError:
    AGENT_AVAILABLE = False
    JarvisAgentExecutor = None

# Browser controller import (optional — JARVIS works without it)
try:
    from core.browser_controller import BrowserController
    BROWSER_AVAILABLE = True
except ImportError:
    BROWSER_AVAILABLE = False
    BrowserController = None

# Windows UI Automation controller import (optional — Windows only)
try:
    from core.uia_controller import UIAController
    UIA_AVAILABLE = True
except ImportError:
    UIA_AVAILABLE = False
    UIAController = None


def open_browser():
    """Opens browser after short startup delay."""
    time.sleep(2.0)
    webbrowser.open("http://localhost:8000")
    print("\n   [OK] Browser launched -- JARVIS UI loading...\n")


def print_health_report(modules: dict):
    print("\n" + "=" * 60)
    print("  JARVIS SYSTEM HEALTH REPORT")
    print("=" * 60)
    for name, status in modules.items():
        try:
            icon = "✅" if status else "❌"
            print(f"  {icon}  {name}")
        except Exception:
            icon = "[OK]" if status else "[FAIL]"
            print(f"  {icon}  {name}")
    print("=" * 60 + "\n")


async def main():
    startup_start = time.time()
    try:
        print(BANNER)
    except Exception:
        print("\n==========================================================\n       J.A.R.V.I.S. -- A.I. SYSTEM v2.0\n==========================================================\n")
    print("   [*] Initializing JARVIS Core Subsystems...\n")

    # a. WebSocketManager
    ws_manager = WebSocketManager()

    # b. DeviceRegistry (loads config/devices.json)
    registry = DeviceRegistry(ws_manager=ws_manager, config_path="config/devices.json")

    # c. JarvisBrain (connects to Groq)
    brain = JarvisBrain()

    # d. PhoneController (uses registry)
    phone = PhoneController(device_registry=registry)

    # e. PCController
    pc = PCController(ws_manager=ws_manager)
    pc.start_usage_tracking()

    # e2. BrowserController (Playwright — optional, lazy-init)
    browser_controller = None
    if BROWSER_AVAILABLE:
        try:
            browser_controller = BrowserController(ws_manager=ws_manager, headless=True)
            pc.browser = browser_controller
            print("   [OK] Browser Controller created (lazy init — launches on first use)")
        except Exception as e:
            print(f"   [!!] Browser Controller not available: {e}")
    else:
        print("   [!!] Browser Controller disabled (playwright not installed)")

    # e3. UIAController (Windows UI Automation — optional)
    uia_controller = None
    if UIA_AVAILABLE:
        try:
            uia_controller = UIAController(ws_manager=ws_manager)
            pc.uia = uia_controller
            print("   [OK] Windows UI Automation Controller initialized")
        except Exception as e:
            print(f"   [!!] UIA Controller not available: {e}")
    else:
        print("   [!!] UIA Controller disabled (uiautomation not installed or not on Windows)")

    # i. MemoryEngine (SQLite persistent memory)
    memory = MemoryEngine(db_path="jarvis_memory.db")

    # g. VoiceEngine (uses brain + router + memory)
    voice = VoiceEngine(on_command_callback=handle_command, ws_manager=ws_manager, memory=memory)

    # h. GestureEngine (uses ws_manager)
    gesture = GestureEngine(ws_manager=ws_manager)

    # j. ReminderEngine (reminders, timers, notes — shares jarvis_memory.db)
    reminder_engine = ReminderEngine(
        voice_engine=voice,
        ws_manager=ws_manager,
        db_path="jarvis_memory.db"
    )

    # k. UtilitiesEngine (weather, calculator, dictionary, translation, news)
    weather_api_key = os.getenv("WEATHER_API_KEY", "")
    utilities = UtilitiesEngine(weather_api_key=weather_api_key)

    # l. DocHelper (document summary and code helper)
    doc_helper = DocHelper(brain=brain, max_chars=8000)

    # m. BriefingEngine (daily briefing & proactive suggestions)
    briefing_engine = BriefingEngine(
        reminder_engine=reminder_engine,
        utilities_engine=utilities,
        memory_engine=memory,
        weather_api_key=weather_api_key
    )

    # n. Agent Executor (LangGraph-based multi-step reasoning)
    agent_executor = None
    if AGENT_AVAILABLE:
        try:
            agent_executor = JarvisAgentExecutor(
                pc=pc,
                phone=phone,
                voice=voice,
                brain=brain,
                ws_manager=ws_manager,
                memory=memory
            )
        except Exception as e:
            print(f"[AGENT] Agent Executor not available: {e}")

    # f. CommandRouter (uses phone + pc + reminders + utilities + doc_helper + brain + agent + memory)
    router = CommandRouter(
        phone_controller=phone,
        pc_controller=pc,
        ws_manager=ws_manager,
        reminder_engine=reminder_engine,
        utilities_engine=utilities,
        doc_helper=doc_helper,
        brain=brain,
        agent_executor=agent_executor,
        memory_engine=memory
    )

    # Check for missed reminders from previous sessions
    missed = reminder_engine.check_missed_on_startup()
    if missed:
        print(f"   [!] Missed reminders from last session: {missed}")

    # Register subsystems with FastAPI app
    set_subsystems(ws_manager, brain, voice, gesture, registry, phone, pc, router, memory, reminder_engine, utilities, doc_helper, briefing_engine)

    # 5. Runs ADB device discovery
    await registry.discover()

    # 6. Start background loops
    voice.start()
    gesture.start()
    asyncio.create_task(registry.start_ping_loop())

    # Start reminder background checker
    try:
        reminder_engine.start(asyncio.get_event_loop())
    except RuntimeError:
        reminder_engine.start(asyncio.get_running_loop())

    health = {
        "WebSocket Manager": ws_manager is not None,
        "Device Registry": registry is not None,
        "AI Brain (OpenRouter / Groq)": (brain.openrouter_key is not None or brain.groq_client is not None),
        "PC Controller": pc is not None,
        "Phone Controller": phone is not None,
        "Command Router": router is not None,
        "Voice Engine": voice is not None,
        "Gesture Engine": gesture is not None,
        "Memory Engine": memory.conn is not None,
        "Reminder Engine": reminder_engine is not None,
        "Utilities Engine": utilities.session is not None,
        "Briefing Engine": briefing_engine is not None,
        "Agent Executor (LangGraph)": agent_executor is not None,
        "Browser Controller (Playwright)": browser_controller is not None,
        "UI Automation (uiautomation)": uia_controller is not None and getattr(uia_controller, '_uia_available', False),
    }
    print_health_report(health)

    startup_time = round(time.time() - startup_start, 2)
    print(f"   [*] JARVIS started in {startup_time}s\n")

    print("\n   [*] Starting FastAPI server on port 8000...")
    print("   [*] Opening browser to http://localhost:8000")
    print("   [*] Press Ctrl+C to shut down JARVIS\n")

    # 7. Opens browser to http://localhost:8000
    threading.Thread(target=open_browser, daemon=True).start()

    # 8. Starts FastAPI server on port 8000
    config = uvicorn.Config(app=app, host="0.0.0.0", port=8000, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[APP] JARVIS Shutdown complete")
