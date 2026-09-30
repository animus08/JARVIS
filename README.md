# JARVIS AI System

**Just A Rather Very Intelligent System** — Iron Man-style multimodal AI assistant featuring a real-time 3D holographic HUD, precision hand gesture tracking, dual STT/TTS voice integration, high-speed LLM reasoning (Groq & OpenRouter), multi-step LangGraph agentic planning, Playwright browser research, Windows UI Automation, Android ADB control, and a modular plugin architecture.

---

## Key Features

- **3D Holographic UI**: Built with Three.js and WebGL, featuring animated reactor rings, dynamic node telemetry, audio visualizer reactivity, and holographic camera rotation.
- **Precision Gesture Tracking**: Powered by MediaPipe Tasks API (`HandLandmarker`) with adaptive 1-Euro filtering for smooth virtual mouse navigation, air-clicks, and 3D camera dragging.
- **Multimodal AI Brain**: Dual-fallback LLM routing (OpenRouter Gemini/LLaMA primary $\rightarrow$ Groq high-speed LLaMA/Qwen fallback $\rightarrow$ local keyword fallback safety net).
- **LangGraph Agentic Execution**: Autonomous multi-step goal decomposition, dynamic tool invocation, safety confirmation gates for irreversible actions, and missing parameter clarification.
- **Automated Web Research**: Headless browser automation via Playwright for deep Google search, web scraping, and content extraction.
- **Windows UI Automation (UIA)**: Direct window inspection, button clicking by accessibility name, and field typing without relying on screen coordinates.
- **Cross-Session Memory & Agenda**: SQLite-backed conversational context, automatic fact extraction, natural language reminders, countdown timers, and notes.
- **Native Chrome Gmail Multi-Profile Automation**: Zero-setup email drafting and dispatch operating directly through authenticated Google Chrome profiles (Personal, College `@jecrcu.edu.in`, Hackathon). Supports Gmail contact autocomplete and hands-free voice confirmation sending.
- **Multi-Device ADB Ecosystem**: Wireless and USB Android phone management (screen unlock, app launch, battery monitoring, notifications).
- **Comprehensive Test Suite**: 271+ automated tests with 100% pass rate covering unit discovery, dynamic skills, full pipeline integration across 20 voice commands, and real-time WebSocket communication.

---

## Quick Start

### 1. Clone & Setup Repository
```powershell
git clone https://github.com/animus08/JARVIS.git
cd JARVIS
```

### 2. Install Master Dependencies
```powershell
pip install -r requirements.txt
playwright install chromium
```

### 3. Configure Environment Variables
Copy the template file to `.env`:
```powershell
cp .env.example .env
```
Fill in your API keys in `.env`:
- `GROQ_API_KEY`: Get a free key at [console.groq.com](https://console.groq.com)
- `OPENROUTER_API_KEY`: (Optional) Fallback LLM provider at [openrouter.ai](https://openrouter.ai)
- `WEATHER_API_KEY`: (Optional) Free weather API key at [openweathermap.org](https://openweathermap.org)

### 4. (Optional) Connect Android Phones via Wireless ADB
```powershell
adb connect <phone-ip>:<port>
```
Update `config/devices.json` with your phone's `IP:PORT` as `adb_serial`.

### 5. Launch JARVIS
```powershell
python jarvis.py
```
Open your browser at `http://127.0.0.1:8000` to interact with the 3D Holographic HUD.

---

## Voice Commands

Speak naturally using the wake word **"Jarvis"**:

### Device & PC Control
- *"Jarvis, unlock phone 1"*
- *"Jarvis, unlock all phones"*
- *"Jarvis, open YouTube on phone 2"*
- *"Jarvis, open Chrome on my laptop"*
- *"Jarvis, check phone battery"*
- *"Jarvis, take a screenshot"*
- *"Jarvis, increase the volume"*
- *"Jarvis, open my downloads folder"*
- *"Jarvis, what is in my clipboard?"*

### Information & Search
- *"Jarvis, search for lo-fi music on YouTube"*
- *"Jarvis, what is the weather in Delhi?"*
- *"Jarvis, what is my CPU usage?"*
- *"Jarvis, what is 15 percent of 4500?"*
- *"Jarvis, define serendipity"*
- *"Jarvis, translate hello to Hindi"*
- *"Jarvis, what is the latest news?"*

### Memory, Reminders & Notes
- *"Jarvis, my name is Anuj"*
- *"Jarvis, remind me in 5 minutes to drink water"*
- *"Jarvis, set a 10 minute timer"*
- *"Jarvis, note buy groceries tomorrow"*
- *"Jarvis, good morning"* *(Triggers personalized daily briefing)*

### Email & Gmail Automation
- *"Jarvis, send an email to Poorvi regarding the presentation"*
- *"Jarvis, from my college account, send an email to Poorvi about the report"*
- *"Jarvis, send it"* *(Visual review & hands-free send confirmation)*

### Multi-Step Agentic Goals
- *"Jarvis, research the latest breakthroughs in quantum computing and summarize them"*
- *"Jarvis, write an email to the team regarding project status and prepare to send"*

---

## Hand Gestures (Virtual Mouse & UI Controls)

The gesture engine uses your webcam to recognize hand landmarks in real time:

- **Open Palm (Center tracked)**: Move cursor smoothly across the desktop with 1-Euro adaptive jitter reduction.
- **Fist**: Instant left-click (hold for 300ms to engage drag mode).
- **V-Sign (Index + Middle extended)**: Right-click context menu.
- **Pointing Index Finger**: Air-scroll up/down or air-drag the 3D holographic camera rotation.
- **Pinch**: Select holographic node on the HUD.

---

## Wireless ADB Setup

1. Enable **Developer Options** on your Android phone (Settings $\rightarrow$ About Phone $\rightarrow$ tap Build Number 7 times).
2. Enable **USB Debugging** and **Wireless Debugging**.
3. Pair/connect via command line:
   ```powershell
   adb connect <phone-ip>:<port>
   ```
4. Verify connection:
   ```powershell
   adb devices
   ```
5. Update `config/devices.json` with the connected serial or network identifier.

---

## Automated Test Suite

JARVIS includes an enterprise-grade automated test suite with **265 tests (100% passing)** that mock all hardware boundaries (microphone, camera, ADB, external APIs):

```powershell
# Run the complete test suite
pytest tests/ -v

# Run with test coverage analysis
pytest tests/ -v --cov=core --cov=server --cov=skills --cov-report=term-missing

# Run end-to-end integration tests (20 voice commands, memory, and error recovery)
pytest tests/test_integration.py -v

# Run FastAPI & WebSocket server tests
pytest tests/test_server.py -v

# Run automated suite runner with HTML report generation
python tests/run_tests.py
```

### Test Coverage Highlights:
- **`tests/test_jarvis.py` (163 tests)**: Dynamic module inspection and auto-discovery across all `core/` functions.
- **`tests/test_skills.py` (43 tests)**: Dynamic plugin discovery, intent mapping, and execution contract verification.
- **`tests/test_integration.py` (34 tests)**: End-to-end pipeline chain (`raw voice` $\rightarrow$ `brain` $\rightarrow$ `router` $\rightarrow$ `skill` $\rightarrow$ `result`), memory persistence, LangGraph agent gates, and fault recovery.
- **`tests/test_server.py` (25 tests)**: FastAPI HTTP endpoints, async WebSocket lifecycle, multi-client broadcasting, and event schema compliance.

---

## Project Structure

```
JARVIS/
├── jarvis.py                           # Main application bootstrapper & subsystem coordinator
├── requirements.txt                    # Master unified dependency manifest
├── README.md                           # Project documentation & usage guide
├── JARVIS_Master_Knowledge_Document.md # Deep architectural & technical knowledge document
├── .env.example                        # Template for API keys and environment variables
├── .gitignore                          # Excludes secrets (.env), caches, databases, and logs
│
├── config/
│   └── devices.json                    # Device registry configuration for Android ADB targets
│
├── core/                               # Core intelligence & platform automation engines
│   ├── brain.py                        # Dual-model AI brain with Groq & OpenRouter
│   ├── router.py                       # Intelligent command routing & intent dispatcher
│   ├── agent_executor.py               # LangGraph multi-step autonomous agent
│   ├── browser_controller.py           # Playwright headless browser research engine
│   ├── uia_controller.py               # Windows UI Automation controller
│   ├── voice.py                        # Faster-Whisper STT & Edge-TTS voice engine
│   ├── gesture.py                      # MediaPipe hand tracking & 1-Euro virtual mouse
│   ├── memory.py                       # SQLite persistent facts & conversational history
│   ├── reminders.py                    # Background timer & reminder alert engine
│   ├── utilities.py                    # Weather, calculation, dictionary, and news engine
│   ├── briefing.py                     # Daily personalized intelligence briefings
│   ├── device_registry.py              # Dynamic device discovery and ADB state manager
│   ├── pc_control.py                   # Desktop automation (apps, volume, screenshots)
│   ├── phone_control.py                # Android phone controller via ADB
│   ├── doc_helper.py                   # File parsing and summarization assistant
│   └── base_skill.py                   # Abstract base class for the plugin architecture
│
├── skills/                             # Modular plugin skills
│   ├── skill_pc_control.py             # PC automation skill
│   ├── skill_phone_control.py          # Android ADB phone control skill
│   ├── skill_reminders.py              # Reminder, timer, and notes skill
│   ├── skill_utilities.py              # Math, weather, dictionary, and news skill
│   ├── skill_vision_reader.py          # Gemini Vision screen reading skill
│   ├── skill_pdf_summarizer.py         # PDF extraction and summarization skill
│   └── skill_wiz_light.py              # WiZ IoT smart lighting skill
│
├── server/                             # FastAPI backend & real-time messaging
│   ├── app.py                          # FastAPI server & route handlers
│   └── websocket_manager.py            # Real-time WebSocket connection manager & broadcaster
│
├── ui/                                 # 3D Holographic Frontend
│   ├── index.html                      # Three.js 3D HUD & DOM layout
│   └── style.css                       # Holographic cybernetic styles & animations
│
└── tests/                              # Automated Test Framework (265/265 Tests Passing)
    ├── conftest.py                     # Shared pytest fixtures & isolated hardware mocks
    ├── run_tests.py                    # Test runner with HTML report generation
    ├── test_jarvis.py                  # Unit auto-discovery test suite (163 tests)
    ├── test_skills.py                  # Dynamic skill discovery & execution tests (43 tests)
    ├── test_integration.py             # End-to-end pipeline integration tests (34 tests)
    └── test_server.py                  # FastAPI HTTP & WebSocket tests (25 tests)
```
