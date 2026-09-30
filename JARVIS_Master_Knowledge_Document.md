# JARVIS AI System — Complete Master Knowledge Document

> **Purpose**: This document gives you complete, deep understanding of every technology, every design decision, every flow, and every sequence in the JARVIS system. After reading this, you can explain any part of the project to anyone — developer, non-developer, interviewer, or teammate.

---

# TABLE OF CONTENTS

1. [Project Overview — What JARVIS Actually Is](#1-project-overview)
2. [Technology Choices — Why These, Not Others](#2-technology-choices)
3. [Free vs Paid Alternatives — Complete Comparison](#3-alternatives-comparison)
4. [How Everything Connects — Big Picture](#4-how-everything-connects)
5. [Sequence Diagrams — Every Flow Explained](#5-sequence-diagrams)
6. [Deep Dive — Each Module Explained Simply](#6-deep-dive-each-module)
7. [What Happens When You Speak a Command — Full Journey](#7-full-command-journey)
8. [Common Interview/Explanation Questions & Answers](#8-qa-section)
9. [Error Scenarios & How JARVIS Handles Them](#9-error-scenarios)
10. [Performance & Optimization Guide](#10-performance-optimization)
11. [Security Considerations](#11-security-considerations)
12. [How to Extend JARVIS — Adding New Features](#12-how-to-extend-jarvis)
13. [Glossary — Every Technical Term Explained](#13-glossary)
14. [JARVIS vs Real Assistants — How We Compare](#14-jarvis-vs-real-assistants)
15. [Final Project Summary Card](#15-final-project-summary-card)
16. [Code Patterns — Understanding the Core Patterns](#16-code-patterns)
17. [The JavaScript Side — Three.js Concepts](#17-the-javascript-side)
18. [Understanding the Groq System Prompt — Deep Dive](#18-groq-system-prompt-deep-dive)
19. [MediaPipe Hand Detection — Technical Depth](#19-mediapipe-hand-detection)
20. [What You Should Be Able to Explain to Anyone](#20-what-you-should-explain)
21. [Skills Architecture — The Plugin System](#21-skills-architecture)
22. [Virtual Mouse Control System — Complete Deep Dive](#22-virtual-mouse-control)
23. [Memory, Reminders, Timers & Notes Engine](#23-memory-reminders-timers-notes)
24. [Utilities, Briefing & Daily Intelligence](#24-utilities-briefing)
25. [Current Project State — Full Status (September 2026)](#25-current-project-state)
26. [LangGraph Agentic Planning Engine — Autonomous Multi-Step Reasoning](#26-langgraph-agentic-planning)
27. [Playwright Browser Automation & Web Research Engine](#27-playwright-browser-research)
28. [Windows UI Automation (UIA) — Resolution-Independent Control](#28-windows-ui-automation)
29. [Complete Automated Test Suite Architecture — 265 Tests](#29-automated-test-suite)
30. [Production Readiness, Security & Git Repository Structure](#30-production-readiness-git)
31. [Native Chrome Gmail Multi-Profile Email Automation](#31-native-chrome-gmail-email-automation)

---

# 1. PROJECT OVERVIEW

## What Is JARVIS? (Project Codename: Leo)

JARVIS (internally codenamed **"Leo"**) is a **multi-modal AI assistant** — meaning it accepts input from multiple sources simultaneously (voice + hand gestures) and controls multiple output targets simultaneously (Android phones + PC + web browser + smart home devices).

Think of it as **10 systems working together**:

```
INPUT SYSTEMS          BRAIN                    OUTPUT SYSTEMS
─────────────          ─────                    ──────────────
Voice (microphone) ──► OpenRouter (Primary)  ──► Android Phones (ADB)
                   ──► Groq (Fallback)       ──► Your PC/Laptop
Hand Gestures      ──► Keyword (Safety net)  ──► Web Browser
(webcam)                                     ──► WiZ Smart Lights
                                             ──► Screen Vision AI
                   ──► 3D UI (shows everything in real-time)

INTERNAL ENGINES:
  Memory Engine     → Remembers you across sessions (SQLite)
  Reminder Engine   → Manages timers, reminders, notes
  Utilities Engine  → Weather, calculator, dictionary, news
  Briefing Engine   → Daily briefings and proactive suggestions
  Skill Manager     → Plugin system for capabilities
```

## The Iron Man Analogy

In Iron Man, JARVIS:
- Listens to Tony's voice
- Shows a 3D holographic interface
- Controls Iron Man's suit, missiles, lab equipment
- Responds with voice
- Remembers context and history

Our JARVIS does the same — except:
- Voice → real microphone + local Whisper AI (attempts GPU, falls back to Google STT)
- 3D UI → Three.js rendered in your browser (on your monitor)
- Controls → Android phones via ADB + PC via Python + smart lights via WiZ API
- AI Brain → OpenRouter (Gemini 2.0/LLaMA 3.3) primary, Groq (Qwen 27B/LLaMA 3.3) fallback
- Memory → SQLite database that remembers your name, city, preferences, and last 25 conversations

## Complete Feature List (Current State)

| Feature | Description | Status |
|---|---|---|
| 3D Holographic HUD | Three.js Iron Man-style interface | ✅ Working |
| Voice Commands (Wake Word) | Say "Jarvis" + command | ✅ Working |
| AI Brain (Dual Fallback) | OpenRouter → Groq → Keyword | ✅ Working |
| Virtual Mouse (Gesture) | Control PC cursor with hand gestures | ✅ Working |
| Persistent Memory | Remembers facts across sessions | ✅ Working |
| Reminders & Timers | Set/alert reminders and countdown timers | ✅ Working |
| Notes | Save, read, list, delete notes | ✅ Working |
| PC & App Control | Open apps, control volume, screenshots | ✅ Working |
| File & Folder Search | Find files and folders on entire PC | ✅ Working |
| Web Search | Google/YouTube search via voice | ✅ Working |
| Screen Reading / Vision | Capture screen + Gemini Vision AI reads it | ✅ Working |
| Weather | Real-time weather (OpenWeatherMap) | ✅ Working |
| Calculator & Math | Natural language math / unit conversion | ✅ Working |
| Dictionary & Definitions | Word definitions via DictionaryAPI | ✅ Working |
| News Headlines | Latest news via GNews | ✅ Working |
| Daily Briefing | Personalized morning briefing | ✅ Working |
| Android Phone Control | Unlock, open apps, screenshot via ADB | ✅ Working (needs ADB) |
| WhatsApp Control | Open/send WhatsApp via voice | ✅ Working |
| WiZ Smart Light Control | Control smart bulbs | ✅ Working (needs bulbs) |
| PDF Summarizer | Summarize PDF documents | ✅ Working |
| Local Whisper AI STT | Offline speech recognition | ⚠️ Fallback to Google (CUDA not detected) |
| Clipboard Control | Read/write clipboard content | ✅ Working |

---

# 2. TECHNOLOGY CHOICES — WHY THESE, NOT OTHERS

## 2.1 Three.js (3D UI)

### What is it?
Three.js is a JavaScript library that lets you create 3D graphics inside a web browser using WebGL. WebGL is a low-level graphics API built into every modern browser.

### Why we chose it:
- Runs directly in browser — no installation needed for the UI
- Free and open source
- Works offline after first load
- Can render rotating rings, glowing spheres, 3D text — exactly what an Iron Man HUD needs
- Huge community, tons of examples

### How it works in JARVIS:
```
Browser opens index.html
  → Three.js library loads (from CDN)
  → Creates a WebGL canvas (like a 3D painting canvas)
  → We add objects: torus rings, sphere nodes, lights
  → requestAnimationFrame() runs ~60 times/second
  → Each frame: rotate the rings slightly, re-render scene
  → Result: smooth animation that looks like a hologram
```

### The WebGL pipeline (simplified):
```
Your JavaScript code
    ↓
Three.js (translates to WebGL commands)
    ↓
WebGL (sends to GPU)
    ↓
GPU renders pixels
    ↓
You see 3D graphics on screen
```

---

## 2.2 FastAPI (Backend Server)

### What is it?
FastAPI is a modern Python web framework for building APIs. It is built on top of Starlette (for HTTP) and Pydantic (for data validation).

### Why we chose it:
- Supports **async/await** natively — critical because JARVIS needs to handle voice input, gesture data, and WebSocket connections all at the same time without blocking
- Built-in WebSocket support — needed for real-time communication with the 3D UI
- Can serve static files (our index.html)
- Very fast — one of the fastest Python frameworks
- Easy to understand and write

### What async means in simple terms:
Imagine a waiter at a restaurant. A blocking (synchronous) waiter takes order from Table 1, goes to kitchen, WAITS there doing nothing until food is ready, brings food back, THEN goes to Table 2. An async waiter takes order from Table 1, goes to kitchen, IMMEDIATELY comes back to take Table 2's order while Table 1's food is being prepared. FastAPI is the async waiter — it handles many tasks without waiting.

### In JARVIS specifically:
While Groq API is processing a voice command (which takes ~200ms), FastAPI is simultaneously:
- Receiving gesture skeleton data from the gesture engine
- Sending camera frames to the UI via WebSocket
- Pinging ADB devices for status

---

## 2.3 WebSockets

### What is it?
WebSocket is a communication protocol that creates a **persistent, two-way connection** between a browser and a server.

### Why not regular HTTP?
Regular HTTP works like this:
```
Browser: "Hey server, give me data"
Server:  "Here is the data"
[Connection closes]
[5 seconds later]
Browser: "Hey server, any new data?"
Server:  "Here is new data"
[Connection closes again]
```
This is called **polling** — the browser keeps asking. Wasteful, slow, not real-time.

WebSocket works like this:
```
Browser: "Let's open a connection"
Server:  "Connection open!"
[Connection stays open forever]
Server: "Gesture detected: open_palm" → Browser receives instantly
Server: "Device connected: phone_1" → Browser receives instantly
Browser: "Node clicked: phone_2" → Server receives instantly
```
This is why the 3D UI updates in real-time when you speak or gesture — WebSocket pushes data instantly without asking.

### In JARVIS:
```
Python Backend ←──── WebSocket ────► Browser (Three.js UI)

Backend sends:                    Browser receives:
- camera frames (30fps)           - Updates cam feed canvas
- gesture events                  - Animates 3D nodes
- device status updates           - Changes node colors
- command results                 - Shows toast notifications
- JARVIS speech text              - Displays response text

Browser sends:                    Backend receives:
- node click events               - Triggers device action
- gesture confirmations           - Logs interaction
```

---

## 2.4 SpeechRecognition + Whisper AI (Voice Input — Dual STT)

### What is it?
A two-tier STT system. We attempt to use **faster-whisper** (OpenAI Whisper running locally) first, and fall back to **SpeechRecognition + Google STT** if Whisper cannot load (e.g., no CUDA GPU available).

### Tier 1 — Local Whisper AI (faster-whisper):
- Completely offline once model is downloaded
- Uses `base.en` model (~145MB, English-optimized)
- Attempts to run on GPU (`device="cuda"`) for speed
- If no CUDA GPU → fails gracefully → falls back to Tier 2
- **On user's machine (RTX 2050):** CUDA not yet properly configured → currently running on Tier 2

### Tier 2 — Google STT (SpeechRecognition fallback):
- Simple API — just 5 lines to capture and transcribe
- Sends audio to Google's servers → gets transcription back
- Very high accuracy, works immediately, no setup
- Requires internet connection

### How the full STT pipeline works:
```
Microphone captures sound waves
    ↓
PyAudio converts to digital audio data (WAV format)
    ↓
[Try Whisper first]
    ↓
Whisper loaded? → Convert AudioData to float32 numpy array
                → whisper_model.transcribe(audio_array)
                → Returns text locally (no internet needed)
    ↓
Whisper failed? → SpeechRecognition sends to Google servers
                → Google's speech model processes
                → Returns transcribed text string
    ↓
Our code receives: "jarvis unlock phone one"
```

### Smart wake word variants (typo/accent tolerance):
```python
WAKE_WORD_VARIANTS = [
    "jarvis", "javis", "jarvi",
    "jarbis", "jarves", "jahvis"
]
```
This handles cases where Google STT mishears the wake word slightly — common with different accents. Any of these variants will activate JARVIS.

### Advanced voice features in voice.py:
- **`is_muted`**: Software mute toggle — audio is discarded locally without closing the mic handle. Instant mute/unmute.
- **`is_speaking`**: When JARVIS is speaking TTS output, mic input is discarded to prevent feedback loops.
- **`continuous_mode`**: Can be enabled to skip wake word requirement for a session.
- **Dedicated TTS event loop**: A separate `asyncio` event loop runs in its own thread just for TTS — ensures voice output never blocks the main server loop.
- **Ambient noise calibration**: On startup, the mic adjusts to ambient noise for 1 second for better accuracy.
- **`pause_threshold = 1.5s`**: Waits 1.5 seconds of silence before treating a phrase as complete — prevents cutting off mid-sentence.

---

## 2.5 pyttsx3 (Voice Output / Text-to-Speech)

### What is it?
A Python library that converts text to speech using your operating system's built-in TTS engine.

### Why we chose it:
- **Completely offline** — no API needed, no cost, no limit
- Uses Windows' built-in SAPI voices (sounds decent)
- Simple API: engine.say("Hello") → speaks
- No latency from network calls

### How it works:
```
Python code: engine.say("Unlocking all devices")
    ↓
pyttsx3 sends text to Windows SAPI (Speech API)
    ↓
SAPI converts text to audio waveform
    ↓
Audio plays through your speakers
    ↓
You hear JARVIS's voice
```

---

## 2.6 Dual AI Brain — OpenRouter (Primary) + Groq (Fallback)

### The Dual Fallback Chain:
```
User command
    ↓
[1] OpenRouter API (Primary)
    → Models: Gemini 2.0 Flash, LLaMA 3.3 70B, others
    → Key: OPENROUTER_API_KEY in .env
    → If unavailable / key missing → fall to next
    ↓
[2] Groq API (Fallback 1)
    → Models: Qwen 32B, LLaMA 3.3 70B
    → Key: GROQ_API_KEY in .env
    → If unavailable / API error → fall to next
    ↓
[3] Keyword Fallback (Safety Net — always works offline)
    → Rule-based intent matching
    → No API, no internet required
    → Basic commands (unlock, open, volume) still work
```

### Why OpenRouter as Primary?
- Single API endpoint that routes to **many AI models** (Gemini, LLaMA, Mistral, Qwen, etc.)
- You can switch models by just changing a string — no code changes
- Free tier available; premium models available for small cost
- Better model selection than Groq alone

### Why Groq as Fallback?
- **Fastest inference** (~200ms response time) — LPU hardware
- **Free tier** — 30 requests/minute, 14,400/day
- No credit card needed
- Reliable, always-on safety net

### JARVIS Brain Personality (built into system prompt):
The brain is not robotic. The system prompt gives JARVIS a personality:
- **Casual and friendly**: Says "Sure!", "On it!", "Got it!", "Done!"
- **Never robotic**: Does NOT say "Certainly!", "Absolutely!", "Of course!"
- **Hinglish aware**: If user speaks Hindi-English mix, matches their energy
- **Concise**: Response text under 15 words ideally
- **Helpful first**: Personality is secondary to actually doing the task

### The FULL Intent List (as of September 2026):
| Intent | Example Command | What Happens |
|---|---|---|
| `unlock_phone` | "Unlock phone 1" | ADB screen wake + swipe |
| `open_app` | "Open YouTube on phone 2" | ADB monkey launch |
| `web_search` | "Search lo-fi music" | Browser opens Google/YouTube |
| `pc_control` | "Open Chrome" | subprocess/os.startfile |
| `volume_control` | "Increase volume" | pyautogui volume key |
| `screenshot` | "Take a screenshot" | pyautogui.screenshot() |
| `camera_control` | "Turn on camera" | Toggle camera/gesture engine |
| `reminder` | "Remind me at 6 PM to call mom" | SQLite reminder saved |
| `timer` | "Set a 10-minute timer" | Countdown timer started |
| `note` | "Note: buy milk tomorrow" | SQLite note saved |
| `weather` | "What's the weather in Delhi?" | OpenWeatherMap API call |
| `calculate` | "What is 15% of 4500?" | Math engine evaluates |
| `define` | "Define serendipity" | DictionaryAPI lookup |
| `translate` | "Translate hello to Hindi" | Translation service |
| `news` | "What's the latest news?" | GNews API headlines |
| `file_search` | "Find my resume" | Drive-wide file + folder search |
| `system_info` | "What's my CPU usage?" | psutil system stats |
| `clipboard` | "What's in my clipboard?" | pyperclip read/write |
| `read_screen` | "Read my screen" | Screen capture + Vision AI |
| `screen_analysis` | "What's on my screen?" | Gemini Vision analyzes screenshot |
| `whatsapp` | "Open WhatsApp" | ADB launch WhatsApp |
| `battery` | "Check phone battery" | ADB battery query |
| `music_control` | "Play next song" | Media key simulation |
| `general` | "What time is it?" | LLM responds directly |

### What the AI Brain output JSON looks like (full schema):
```json
{
  "intent": "reminder",
  "target": "laptop",
  "action": "in 10 minutes",
  "app_name": null,
  "query": "drink water",
  "response_text": "Got it! Reminder set.",
  "needs_followup": false,
  "followup_question": null
}
```

The `needs_followup` field allows JARVIS to ask clarifying questions when the command is ambiguous. `followup_question` contains what to ask the user.

---

## 2.7 MediaPipe Tasks API (Hand Gesture Detection — Latest Version)

### What is it?
MediaPipe is Google's open-source framework for building perception pipelines. We use the **new Tasks API version** (not the old `solutions.hands` legacy API) which is more stable, compatible with Python 3.13, and uses a downloadable `.task` model file.

### Tasks API vs Legacy API:
```
LEGACY (old way — we do NOT use this):
  import mediapipe as mp
  hands = mp.solutions.hands.Hands()
  → Deprecated, breaks on Python 3.12+

TASKS API (our way):
  from mediapipe.tasks.python import vision
  detector = vision.HandLandmarker.create_from_options(options)
  → Stable, future-proof, Python 3.13 compatible
  → Uses hand_landmarker.task model file (~7.4MB)
  → Auto-downloaded on first run if not present
```

### Why we chose it:
- Pre-trained hand detection model — we don't need to train anything
- Returns 21 precise landmark points per hand
- Runs in real-time at ~15fps in our implementation (throttled to prevent WebSocket buffer saturation)
- Free, open source, Python 3.13 compatible
- Works with any webcam
- Tasks API is stable and maintained by Google

### The 21 Hand Landmarks:
```
        8   12  16  20
        |   |   |   |
    4   7   11  15  19
    |   |   |   |   |
    3   6   10  14  18
    |   |   |   |   |
    2   5   9   13  17
     \  |   |   |   /
      \ |   |   |  /
       \|   |   | /
        0 (WRIST)
```
- 0 = Wrist
- 4 = Thumb tip
- 8 = Index finger tip
- 12 = Middle finger tip
- 16 = Ring finger tip
- 20 = Pinky tip

### How gesture detection works:
```
Webcam frame → MediaPipe processes → Returns 21 points (x, y, z each)
    ↓
Our code checks: is finger extended?
    ↓
A finger is "extended" if its TIP is ABOVE its MIDDLE JOINT
(tip.y < pip.y in screen coordinates where y increases downward)
    ↓
Count extended fingers:
  5 fingers up = open_palm → expand UI
  0 fingers up = fist → collapse UI
  thumb + index only = pinch → select
```

---

## 2.8 OpenCV (Camera Processing)

### What is it?
OpenCV (Open Computer Vision) is the world's most popular computer vision library. It handles camera input, image processing, and display.

### Why we chose it:
- Captures webcam frames — VideoCapture(0)
- Converts color formats (BGR → RGB for MediaPipe)
- Encodes frames as JPEG for WebSocket transmission
- Free, open source, extremely well-documented

### In JARVIS's pipeline:
```
OpenCV captures raw frame from webcam (BGR format)
    ↓
Convert BGR → RGB (MediaPipe needs RGB)
    ↓
MediaPipe processes RGB frame → returns landmarks
    ↓
OpenCV encodes frame as JPEG bytes (for compression)
    ↓
Convert JPEG bytes → Base64 string (for WebSocket JSON)
    ↓
Send to browser → draw on canvas
```

---

## 2.9 ADB — Android Debug Bridge (Phone Control)

### What is it?
ADB is a command-line tool from Google that lets you communicate with Android devices from a PC. It is part of Android SDK Platform Tools.

### Why we chose it:
- Official Google tool — works on ALL Android devices
- Can unlock screen, launch apps, simulate touches, take screenshots
- Supports wireless connection over Wi-Fi (no USB cable needed)
- Free, no Android modifications needed (just Developer Mode)

### How wireless ADB works:
```
Your Phone (Wi-Fi: 192.168.1.101)
    ↓
Developer Options → Wireless Debugging → Enable → Note IP:PORT
    ↓
PC runs: adb connect 192.168.1.101:5555
    ↓
ADB daemon on phone accepts connection
    ↓
PC and phone now communicate over TCP/IP
    ↓
PC runs: adb -s 192.168.1.101:5555 shell input keyevent 26
    ↓
Phone's power button is simulated → screen turns on
```

### What "shell" commands mean:
When we run `adb shell input keyevent 26`, we are:
1. Connecting to ADB daemon on the phone
2. Opening a shell (like command prompt) on the phone
3. Running `input keyevent 26` — which simulates pressing key #26 (power button)

The phone has no idea this came from a PC — it thinks it's a real button press.

---

## 2.10 pyautogui (PC Automation)

### What is it?
A Python library that programmatically controls the mouse, keyboard, and takes screenshots on your PC.

### Why we chose it:
- Works on Windows, Mac, Linux
- Can press any key, click anywhere, type text
- Takes screenshots with one function call
- Free, pure Python

### In JARVIS:
```python
pyautogui.press("volumeup")    # Volume up key pressed
pyautogui.hotkey("ctrl", "c") # Ctrl+C pressed
pyautogui.screenshot()         # Full screen captured
```

---

# 3. ALTERNATIVES COMPARISON

## 3.1 3D UI Library Alternatives

| Technology | Cost | Pros | Cons | Why We Didn't Use |
|---|---|---|---|---|
| **Three.js** ✅ | Free | Browser-based, no install, huge community, perfect for HUD | Requires WebGL knowledge | — WE USE THIS |
| Babylon.js | Free | More features than Three.js, better physics | Heavier, overkill for our use case | Too heavy |
| Unity | Free/Paid | Best 3D quality, professional | Needs installation, complex build process, overkill | Too complex to setup |
| Unreal Engine | Free | Photorealistic 3D | Massive install (100GB+), extreme overkill | Way too heavy |
| Pygame (Python) | Free | Pure Python, no browser needed | 2D focused, 3D is very limited | Poor 3D support |
| PyOpenGL | Free | Direct OpenGL in Python | Very low level, need to write everything from scratch | Too complex |
| Tkinter | Free | Built into Python | No 3D capability at all | No 3D |

**Winner: Three.js** — best balance of capability, ease of use, and zero installation.

---

## 3.2 Backend Server Alternatives

| Technology | Cost | Pros | Cons | Why We Didn't Use |
|---|---|---|---|---|
| **FastAPI** ✅ | Free | Async, WebSocket built-in, fast, simple | Newer framework | — WE USE THIS |
| Flask | Free | Very simple, huge community | No native async, WebSocket needs extra library | No native async |
| Django | Free | Full-featured, batteries included | Too heavy for this project, complex setup | Overkill |
| Node.js + Express | Free | JavaScript, great WebSocket support | Different language from our Python modules | Language mismatch |
| Tornado | Free | Async Python, WebSocket support | Older, less intuitive than FastAPI | Less modern |
| Bottle | Free | Minimal, lightweight | No WebSocket, no async | Missing features |

**Winner: FastAPI** — native async + WebSocket + Python = perfect fit.

---

## 3.3 AI Brain / LLM Alternatives

| Technology | Cost | Speed | Pros | Cons | Why We Didn't Use |
|---|---|---|---|---|---|
| **Groq + LLaMA 3** ✅ | Free | ~200ms | Fastest, free, generous limits | Requires internet | — WE USE THIS |
| OpenAI GPT-4o | Paid ($) | ~1-3s | Best quality | Costs money per call | Paid |
| OpenAI GPT-3.5 | Paid ($) | ~1s | Cheaper than GPT-4 | Still costs money | Paid |
| Google Gemini Flash | Free | ~500ms | Free tier available | 15 req/min (very limited) | Too limited |
| Ollama (local) | Free | ~2-10s | Completely offline | Needs 8GB+ RAM, slow on CPU | Slow on normal PC |
| Anthropic Claude | Paid ($) | ~1-2s | Very high quality | Costs money | Paid |
| Simple keyword matching | Free | Instant | No API needed | Very limited, can't understand context | Too dumb |
| Hugging Face Inference | Free | ~2-5s | Free tier | Very slow, rate limited | Too slow |

**Winner: Groq** — only option that is simultaneously free, fast, and intelligent.

---

## 3.4 Voice Input (Speech-to-Text) Alternatives

| Technology | Cost | Accuracy | Pros | Cons | Why We Didn't Use |
|---|---|---|---|---|---|
| **SpeechRecognition + Google STT** ✅ | Free | Very High | Simple, accurate, works immediately | Needs internet | — WE USE THIS |
| OpenAI Whisper (cloud) | Paid ($) | Highest | Best accuracy | Costs money per minute | Paid |
| OpenAI Whisper (local) | Free | Highest | Offline, no cost | Heavy model, needs good GPU | Needs GPU |
| CMU Sphinx (pocketsphinx) | Free | Low | Completely offline | Very inaccurate for natural speech | Too inaccurate |
| Azure Speech | Paid ($) | Very High | Microsoft quality | Costs money | Paid |
| AssemblyAI | Free tier | High | Free tier available | Limited minutes/month | Limited |
| Vosk | Free | Medium | Offline, lightweight | Moderate accuracy | Less accurate than Google |

**Winner: SpeechRecognition + Google STT** — best accuracy for free, easiest setup.

---

## 3.5 Text-to-Speech (Voice Output) Alternatives

| Technology | Cost | Voice Quality | Pros | Cons | Why We Didn't Use |
|---|---|---|---|---|---|
| **pyttsx3** ✅ | Free | Basic | Completely offline, no API | Robotic voice | — WE USE THIS |
| ElevenLabs | Free tier/Paid | Best (Human-like) | Most realistic voice | Limited free tier, needs internet | Limited free |
| Google Cloud TTS | Paid ($) | Excellent | Multiple voices, natural | Costs money | Paid |
| OpenAI TTS | Paid ($) | Excellent | Very natural | Costs money | Paid |
| gTTS (Google TTS) | Free | Good | Better than pyttsx3 | Needs internet, creates audio file | More complex |
| Amazon Polly | Paid ($) | Very Good | Many voices | Costs money | Paid |
| Coqui TTS | Free | Good | Open source, offline | Complex setup, needs GPU for best quality | Complex setup |

**Winner: pyttsx3** — for a project, offline + free + simple wins. If you want better voice, replace with gTTS easily.

---

## 3.6 Hand Gesture Detection Alternatives

| Technology | Cost | Accuracy | Pros | Cons | Why We Didn't Use |
|---|---|---|---|---|---|
| **MediaPipe** ✅ | Free | Very High | Pre-trained, real-time, easy | Google dependency | — WE USE THIS |
| OpenPose | Free | High | Full body pose too | Complex setup, needs GPU | Complex |
| TensorFlow Hand Detection | Free | High | Customizable | Need to train/fine-tune model | Too complex |
| Leap Motion | Paid hardware | Highest | Dedicated hand tracking hardware | Costs $80+ hardware | Paid hardware |
| Custom CNN (train yourself) | Free | Variable | Full control | Need 10,000+ images, weeks of training | Not practical |
| Hand tracking in Unity | Free | High | Integrated with Unity | Requires Unity (not Python) | Wrong ecosystem |

**Winner: MediaPipe** — pre-trained, accurate, free, Python-compatible. No competition.

---

## 3.7 Android Device Control Alternatives

| Technology | Cost | Ease | Pros | Cons | Why We Didn't Use |
|---|---|---|---|---|---|
| **ADB (Android Debug Bridge)** ✅ | Free | Medium | Official Google tool, works on all Android | Needs Developer Mode enabled | — WE USE THIS |
| Scrcpy | Free | Easy | GUI mirror of phone | Read-only mirror, limited automation | Limited control |
| Android Accessibility Service | Free | Complex | Deep system access | Requires custom app on phone | Too complex |
| Tasker + HTTP | Paid ($3.5) | Medium | Very powerful automation | Costs money, complex setup | Paid |
| AutoInput | Paid | Medium | Good automation | Paid | Paid |
| Custom Android App | Free | Very Complex | Full control | Need to build + install APK | Too much work |
| iPhone (iOS) | N/A | — | — | iOS has no equivalent of ADB | iOS not supported |

**Winner: ADB** — only free option that gives real device control without installing anything on the phone (just enabling a setting).

---

## 3.8 Real-time Communication Alternatives

| Technology | Cost | Latency | Pros | Cons | Why We Didn't Use |
|---|---|---|---|---|---|
| **WebSockets** ✅ | Free | ~1ms | Bidirectional, persistent, built into browsers | — | — WE USE THIS |
| Server-Sent Events (SSE) | Free | ~1ms | Simple, one-way push | Only server→client, not bidirectional | One-directional |
| HTTP Polling | Free | High | Very simple | Wastes bandwidth, high latency | Too slow |
| Long Polling | Free | Medium | Better than polling | Still wasteful | Still slow |
| WebRTC | Free | ~1ms | Peer-to-peer, no server | Complex setup, overkill | Too complex |
| Socket.io | Free | ~1ms | WebSocket with fallbacks | JavaScript-focused, Python support limited | JS-focused |
| gRPC | Free | ~1ms | Very fast, typed | Complex setup, not browser-native | Complex |

**Winner: WebSockets** — only option that is bidirectional, real-time, browser-native, and simple.

---

# 4. HOW EVERYTHING CONNECTS — BIG PICTURE

## The Data Flow Map (Updated — September 2026)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         JARVIS SYSTEM (Leo)                              │
│                                                                          │
│  ┌──────────────┐    ┌───────────────────────┐    ┌──────────────────┐  │
│  │   INPUTS     │    │   DUAL AI BRAIN        │    │   OUTPUTS        │  │
│  │              │    │                        │    │                  │  │
│  │ 🎤 Mic       │───►│  1. OpenRouter (Gemini)│───►│ 📱 Phones (ADB) │  │
│  │ (Whisper/    │    │  2. Groq (Qwen/LLaMA) │    │ 💻 PC Control   │  │
│  │  Google STT) │    │  3. Keyword Fallback   │───►│ 🌐 Web Browser  │  │
│  │              │    │                        │    │ 💡 WiZ Lights   │  │
│  │ ✋ Webcam    │───►│  Skill Manager         │───►│ 📋 Clipboard    │  │
│  │ (Tasks API)  │    │  ├─ PC Control Skill   │    │ 📸 Screen Vision│  │
│  │              │    │  ├─ Phone Skill         │    └──────────────────┘  │
│  │ 🖱️ UI Click  │───►│  ├─ Reminders Skill    │                          │
│  │              │    │  ├─ Utilities Skill     │    ┌──────────────────┐  │
│  └──────────────┘    │  ├─ Vision Reader Skill │    │  INTERNAL STATE  │  │
│                      │  ├─ WiZ Light Skill     │    │                  │  │
│  ┌──────────────┐    │  └─ PDF Summarizer      │    │ 🧠 Memory DB    │  │
│  │ VIRTUAL MOUSE│    │                        │    │ ⏰ Reminders DB │  │
│  │ Open Palm=Move│   └───────────────────────┘    │ 📝 Notes DB     │  │
│  │ Fist=L-Click │                                  │ 📊 Timers DB    │  │
│  │ V-Sign=R-Click│                                 └──────────────────┘  │
│  │ Index=Scroll │                                                         │
│  └──────────────┘                                                         │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                    3D HOLOGRAPHIC UI (Browser)                    │   │
│  │  Three.js HUD + Camera Feed + Hand Skeleton + Device Nodes       │   │
│  │  Toast Notifications + Command History + Real-time Status        │   │
│  └──────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

## The Layer Architecture (Updated)

```
LAYER 5: USER INTERFACE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3D holographic UI in browser (Three.js)
Camera feed overlay + hand skeleton
Toast notifications, command history, device nodes
Virtual mouse gesture overlay

LAYER 4: COMMUNICATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WebSocket (real-time, bidirectional)
FastAPI serves HTTP + WebSocket
Backpressure control (prevents WS buffer saturation)

LAYER 3: ORCHESTRATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CommandRouter decides which action to take
SkillManager routes to appropriate skill modules
DeviceRegistry knows what is connected
BriefingEngine proactive suggestions and briefings

LAYER 2: INTELLIGENCE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
JARVISBrain (OpenRouter Primary → Groq Fallback → Keyword)
Converts natural language → structured intent JSON
MemoryEngine provides conversation context to brain

LAYER 1: I/O HARDWARE INTERFACES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
VoiceEngine (Whisper AI / Google STT + pyttsx3 TTS)
GestureEngine (MediaPipe Tasks API + Virtual Mouse)
PhoneController (ADB Android commands)
PCController (pyautogui + subprocess + file search)
UtilitiesEngine (weather, math, dictionary, news)
ReminderEngine (SQLite reminders, timers, notes)
MemoryEngine (SQLite conversation + long-term memory)
```

## Complete File Structure (Current — September 2026)

```
Jarvis/
│
├── jarvis.py                  ← Master entry point (boots everything)
├── requirements.txt           ← All dependencies
├── README.md
├── .env                       ← API keys (OPENROUTER_API_KEY, GROQ_API_KEY, etc.)
├── jarvis_memory.db           ← SQLite: conversations, long-term memory,
│                                         reminders, timers, notes
│
├── config/
│   └── devices.json           ← Device registry (phones + laptop)
│
├── core/
│   ├── brain.py               ← Dual AI brain (OpenRouter → Groq → Keyword)
│   ├── voice.py               ← STT (Whisper/Google) + TTS (pyttsx3/edge-tts)
│   ├── gesture.py             ← Hand gesture engine + Virtual Mouse system
│   ├── router.py              ← Command routing to skills/controllers
│   ├── skill_manager.py       ← Plugin manager for skill modules
│   ├── base_skill.py          ← Abstract base class for all skills
│   ├── device_registry.py     ← Device discovery + ADB status pinging
│   ├── phone_control.py       ← ADB Android device control
│   ├── pc_control.py          ← PC automation + file/folder search
│   ├── memory.py              ← SQLite persistent memory engine
│   ├── reminders.py           ← Reminders, timers, notes engine
│   ├── utilities.py           ← Weather, calculator, dictionary, news
│   ├── briefing.py            ← Daily briefing + proactive suggestions
│   ├── doc_helper.py          ← Document/PDF processing utilities
│   └── hand_landmarker.task   ← MediaPipe Tasks API model (~7.4MB)
│
├── skills/
│   ├── skill_pc_control.py    ← PC control skill module
│   ├── skill_phone_control.py ← Phone control skill module
│   ├── skill_reminders.py     ← Reminders/timers/notes skill
│   ├── skill_utilities.py     ← Weather/math/dictionary/news skill
│   ├── skill_vision_reader.py ← Screen reading via Vision AI
│   ├── skill_wiz_light.py     ← WiZ smart light control
│   └── skill_pdf_summarizer.py← PDF document summarization
│
├── server/
│   └── app.py                 ← FastAPI app + WebSocket manager
│
├── ui/
│   └── index.html             ← Full 3D Holographic UI (Three.js)
│
└── screenshots/               ← Auto-created on first screenshot
```

---

# 5. SEQUENCE DIAGRAMS — EVERY FLOW EXPLAINED

## 5.1 System Startup Flow

```
You run: python jarvis.py
           │
           ▼
Load config/devices.json ──────────────────────────────────────────►
           │
           ▼
Initialize WebSocketManager (empty connection list)
           │
           ▼
Initialize JARVISBrain (connect to Groq API)
           │
           ▼
Initialize PhoneController + PCController
           │
           ▼
Initialize CommandRouter (with phone + pc controllers)
           │
           ▼
Initialize VoiceEngine (mic + pyttsx3 ready)
           │
           ▼
Initialize GestureEngine (MediaPipe + OpenCV ready)
           │
           ▼
Start FastAPI server on port 8000
           │
           ▼
Run ADB discovery (adb devices command)
    ├── Phone 1 found? → mark ONLINE
    ├── Phone 2 found? → mark ONLINE
    └── ADB not installed? → warn, continue
           │
           ▼
webbrowser.open("http://localhost:8000") ← browser opens
           │
           ▼
Start background threads:
    ├── Thread 1: voice_engine.listen_loop() [continuous]
    ├── Thread 2: gesture_engine.capture_loop() [30fps]
    └── Async Task: registry.ping_loop() [every 30s]
           │
           ▼
Browser connects via WebSocket
           │
           ▼
Server sends: {"type": "jarvis_speak", "text": "JARVIS online. All systems operational."}
           │
           ▼
pyttsx3 speaks: "JARVIS online. All systems operational."
           │
           ▼
SYSTEM READY — awaiting commands
```

---

## 5.2 Voice Command Flow (Most Important!)

This is what happens from the moment you speak until the phone unlocks:

```
┌─────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
│  YOU    │   │  VOICE   │   │  BRAIN   │   │  ROUTER  │   │  PHONE   │
│ (speak) │   │  ENGINE  │   │ (Groq)   │   │          │   │ (ADB)    │
└────┬────┘   └────┬─────┘   └────┬─────┘   └────┬─────┘   └────┬─────┘
     │              │              │              │              │
     │ speak aloud  │              │              │              │
     │"JARVIS unlock│              │              │              │
     │ all phones"  │              │              │              │
     │─────────────►│              │              │              │
     │              │ mic captures │              │              │
     │              │ audio chunk  │              │              │
     │              │              │              │              │
     │              │ Google STT   │              │              │
     │              │ transcribes  │              │              │
     │              │              │              │              │
     │              │ detects      │              │              │
     │              │ "jarvis"     │              │              │
     │              │ wake word    │              │              │
     │              │              │              │              │
     │              │ extracts cmd:│              │              │
     │              │ "unlock all  │              │              │
     │              │  phones"     │              │              │
     │              │              │              │              │
     │              │ sends to     │              │              │
     │              │ brain.process│              │              │
     │              │─────────────►│              │              │
     │              │              │ builds       │              │
     │              │              │ prompt with  │              │
     │              │              │ system prompt│              │
     │              │              │ + command    │              │
     │              │              │              │              │
     │              │              │ Groq API     │              │
     │              │              │ call (~200ms)│              │
     │              │              │              │              │
     │              │              │ LLaMA 3      │              │
     │              │              │ returns JSON:│              │
     │              │              │ {intent:     │              │
     │              │              │  unlock_phone│              │
     │              │              │  target:     │              │
     │              │              │  all_phones} │              │
     │              │              │              │              │
     │              │  returns     │              │              │
     │              │  JSON result │              │              │
     │              │◄─────────────│              │              │
     │              │              │              │              │
     │              │ calls router │              │              │
     │              │ .route(result│              │              │
     │              │─────────────────────────────►              │
     │              │              │              │              │
     │              │              │              │ calls        │
     │              │              │              │ unlock_all() │
     │              │              │              │─────────────►│
     │              │              │              │              │
     │              │              │              │ runs ADB cmd:│
     │              │              │              │ adb -s       │
     │              │              │              │ 192.168.x.x  │
     │              │              │              │ shell input  │
     │              │              │              │ keyevent 26  │
     │              │              │              │              │
     │              │              │              │ 📱 PHONE     │
     │              │              │              │ SCREEN ON!   │
     │              │              │              │              │
     │              │              │              │ runs ADB cmd:│
     │              │              │              │ swipe up     │
     │              │              │              │              │
     │              │              │              │ 📱 PHONE     │
     │              │              │              │ UNLOCKED!    │
     │              │              │◄─────────────│              │
     │              │              │              │              │
     │  pyttsx3     │              │              │              │
     │  speaks:     │              │              │              │
     │ "Unlocking   │              │              │              │
     │  all devices"│              │              │              │
     │◄─────────────│              │              │              │
     │              │              │              │              │
     │              │ WebSocket    │              │              │
     │              │ broadcasts   │              │              │
     │              │ to 3D UI     │              │              │
     │              │              │              │              │
[ 3D UI: Phone nodes flash green, toast: "✓ Unlocked 3 devices" ]
```

---

## 5.3 Gesture Detection Flow

```
┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
│  WEBCAM  │   │  OPENCV  │   │MEDIAPIPE │   │ 3D UI    │
└────┬─────┘   └────┬─────┘   └────┬─────┘   └────┬─────┘
     │              │              │              │
     │ raw frame    │              │              │
     │ (BGR format) │              │              │
     │─────────────►│              │              │
     │              │ flip frame   │              │
     │              │ (mirror mode)│              │
     │              │              │              │
     │              │ BGR → RGB    │              │
     │              │ convert      │              │
     │              │─────────────►│              │
     │              │              │ detect hands │
     │              │              │ in frame     │
     │              │              │              │
     │              │              │ returns 21   │
     │              │              │ landmarks    │
     │              │              │ (x,y,z each) │
     │              │◄─────────────│              │
     │              │              │              │
     │              │ classify     │              │
     │              │ gesture from │              │
     │              │ landmarks    │              │
     │              │              │              │
     │              │ e.g. 5       │              │
     │              │ fingers up   │              │
     │              │ = open_palm  │              │
     │              │              │              │
     │              │ encode frame │              │
     │              │ as JPEG      │              │
     │              │ base64       │              │
     │              │              │              │
     │              │ WebSocket    │              │
     │              │ send:        │              │
     │              │ camera_frame │              │
     │              │ + landmarks  │              │
     │              │ + gesture    │              │
     │              │─────────────────────────────►
     │              │              │              │
     │              │              │   draw cam   │
     │              │              │   feed on    │
     │              │              │   canvas     │
     │              │              │              │
     │              │              │   draw hand  │
     │              │              │   skeleton   │
     │              │              │   21 dots +  │
     │              │              │   connections│
     │              │              │              │
     │              │              │   gesture =  │
     │              │              │   open_palm  │
     │              │              │   → expand   │
     │              │              │   all nodes  │
     │              │              │   (scale 2x) │
     │              │              │              │
[Every 30ms — this entire loop repeats — 30fps]
```

---

## 5.4 WebSocket Connection Flow

```
BROWSER                           FASTAPI SERVER
   │                                    │
   │  HTTP GET /                        │
   │───────────────────────────────────►│
   │                                    │ serve index.html
   │◄───────────────────────────────────│
   │                                    │
   │  [index.html loads in browser]     │
   │  [Three.js initializes 3D scene]   │
   │                                    │
   │  WebSocket connect request         │
   │  ws://localhost:8000/ws            │
   │───────────────────────────────────►│
   │                                    │ accept connection
   │  connection accepted               │ add to manager.connections
   │◄───────────────────────────────────│
   │                                    │
   │  [CONNECTION OPEN — stays open]    │
   │  ═══════════════════════════════   │
   │                                    │
   │                                    │ on startup, broadcast:
   │  {"type":"system_status",          │
   │   "status":"JARVIS ONLINE"}        │
   │◄───────────────────────────────────│
   │                                    │
   │  [3D UI shows JARVIS ONLINE]       │
   │                                    │
   │                      [user speaks] │
   │                                    │ command processed
   │  {"type":"command_result",         │
   │   "brain":{intent,target...},      │
   │   "action":{success,message}}      │
   │◄───────────────────────────────────│
   │                                    │
   │  [node flashes, toast shows]       │
   │                                    │
   │  [user clicks device node]         │
   │  {"type":"node_click",             │
   │   "device_id":"phone_1"}           │
   │───────────────────────────────────►│
   │                                    │ can trigger action
   │                      [every 30ms] │
   │  {"type":"camera_frame",           │
   │   "frame":"base64..."}             │
   │◄───────────────────────────────────│
   │                                    │
   │  [cam feed updates]                │
```

---

## 5.5 Device Discovery Flow (ADB)

```
jarvis.py starts
      │
      ▼
registry.discover() called
      │
      ▼
subprocess.run(["adb", "devices"]) executes
      │
      ├── ADB installed? 
      │         │
      │    YES ─┤
      │         ▼
      │   output looks like:
      │   "List of devices attached
      │    192.168.1.101:5555  device
      │    192.168.1.102:5555  offline
      │    emulator-5554       device"
      │         │
      │         ▼
      │   Parse each line after header
      │   Extract: serial + status
      │         │
      │         ▼
      │   For each device in config:
      │   ├── type == "pc"? → always ONLINE
      │   ├── serial in ADB output AND status=="device"? → ONLINE
      │   └── not in output OR status=="offline"? → OFFLINE
      │         │
      │         ▼
      │   broadcast_status() sends:
      │   {"type":"device_status",
      │    "device_id":"phone_1",
      │    "connected": true/false}
      │   [for each device]
      │         │
      │    NO ──┤
      │         ▼
      │   FileNotFoundError caught
      │   print "ADB not found — phone control disabled"
      │   All android devices → OFFLINE
      │   System continues normally
      │
      ▼
Every 30 seconds → repeat this entire flow
```

---

# 6. DEEP DIVE — EACH MODULE EXPLAINED SIMPLY

## 6.1 How the AI Brain Thinks

People think AI "understands" language. It doesn't, exactly. Here is what actually happens:

**Step 1: Tokenization**
Your sentence "unlock all phones" gets broken into tokens (roughly words/syllables):
`["unlock", "all", "phones"]`

**Step 2: Embedding**
Each token is converted to a vector (list of numbers) representing its meaning in a high-dimensional space. "unlock" is near "open" and "access" in this space.

**Step 3: Attention**
The model calculates how much each word should "pay attention" to every other word. "all" pays attention to "phones" to understand it means "all phones."

**Step 4: Prediction**
The model predicts the next token, then the next, then the next — building the JSON response token by token.

**Why JSON output works:**
We tell the model in the system prompt: "Always return JSON in this exact format." Because LLaMA 3 was trained on millions of JSON examples, it knows exactly how to format valid JSON. The temperature=0.1 setting makes it very deterministic (less random), so it follows the format consistently.

---

## 6.2 How MediaPipe Knows Your Hand Position

MediaPipe uses a two-stage pipeline:

**Stage 1: Palm Detection**
A fast, lightweight neural network scans the image to find where the palm is. It returns a bounding box.

**Stage 2: Hand Landmark Detection**
A second neural network takes the cropped palm region and predicts the exact 3D positions of all 21 joints.

**Why 21 points?**
- 1 wrist
- 4 joints per finger × 5 fingers = 20
- Total = 21

**The coordinate system:**
- x: 0.0 (left edge) to 1.0 (right edge) — normalized
- y: 0.0 (top) to 1.0 (bottom) — normalized
- z: depth (negative = closer to camera)

**Finger extension detection:**
```
For index finger:
  Tip = landmark[8]
  PIP (middle joint) = landmark[6]
  
  If tip.y < pip.y → finger is extended (tip is ABOVE middle joint)
  If tip.y > pip.y → finger is curled (tip is BELOW middle joint)
  
  Remember: y=0 is TOP of screen, y=1 is BOTTOM
  So "tip is higher" = "tip.y is smaller"
```

---

## 6.3 How ADB Actually Unlocks a Phone

When we run: `adb -s 192.168.1.101:5555 shell input keyevent 26`

Here is what happens at each layer:

```
Our Python code
    │
    │ subprocess.run(["adb", "-s", "192.168.1.101:5555",
    │                 "shell", "input", "keyevent", "26"])
    ▼
ADB client (on our PC)
    │
    │ TCP/IP connection over Wi-Fi to phone's ADB daemon
    ▼
ADB daemon (running on phone, port 5555)
    │
    │ executes: input keyevent 26
    ▼
Android's Input subsystem
    │
    │ KEYCODE_POWER = 26
    │ Simulates power button press
    ▼
Android's PowerManager
    │
    │ Screen was off → turn on
    │ Show lock screen
    ▼
Screen turns on ✅

Then we wait 500ms...

Then: adb shell input swipe 540 1600 540 800
    │
    ▼
Android's Input subsystem
    │
    │ Touch event: start at (540, 1600)
    │ Move to (540, 800) — upward swipe
    ▼
Android's LockScreen
    │
    │ Swipe gesture detected on lock screen
    │ If no PIN/pattern set → unlock!
    ▼
Phone unlocked ✅
```

**Important note:** This only works if the phone has NO PIN/password/fingerprint lock. If there's a lock, ADB can wake the screen but cannot bypass the PIN.

---

## 6.4 How WebSockets Keep the UI Live

Normal HTTP request lifecycle:
```
Client → Request → Server processes → Response → Connection CLOSED
```

WebSocket lifecycle:
```
Client → Handshake request (HTTP Upgrade) → Server accepts
[Connection is now a persistent TCP socket]
Server → Data → Client  [anytime]
Client → Data → Server  [anytime]
[Connection stays open until one side closes it]
```

In JARVIS, the browser opens ONE WebSocket connection when it loads, and that connection stays open for the entire session. The gesture engine sends 30 frames/second through it. The voice engine sends command results. The device registry sends status updates. All through the same single connection.

**Why not just refresh the page?**
If we refreshed every second to get updates, it would:
1. Destroy and recreate the Three.js scene (losing animations)
2. Create noticeable flicker
3. Be 30x slower (HTTP overhead vs raw WebSocket)
4. Not work for gesture data (30fps would mean 30 HTTP requests/second)

---

## 6.5 How Threading Makes It All Work Simultaneously

Python has a Global Interpreter Lock (GIL) — meaning true parallelism is hard. But for I/O-bound tasks (waiting for mic input, waiting for webcam frames, waiting for network), threads work perfectly.

```
Main Thread (FastAPI + asyncio)
├── Handles WebSocket connections
├── Processes HTTP requests
├── Runs CommandRouter
└── Manages async tasks

Voice Thread (daemon)
├── Continuously listens to microphone
├── When wake word detected → posts to asyncio queue
└── Runs independently — never blocks main thread

Gesture Thread (daemon)
├── Captures webcam at 30fps
├── Runs MediaPipe on each frame
├── Posts frame data + gesture events to asyncio queue
└── Runs independently — never blocks main thread

Device Ping Task (asyncio)
├── Every 30 seconds, runs ADB check
└── Posts device status to WebSocket manager
```

The `asyncio.Queue` is the shared message bus:
- Voice thread puts: `{"type": "voice_command", "text": "unlock phone 1"}`
- Gesture thread puts: `{"type": "gesture", "name": "open_palm"}`
- Main thread reads queue and processes one item at a time

This prevents two things from calling the Groq API simultaneously.

---

# 7. FULL COMMAND JOURNEY — TIMESTAMP LEVEL

"JARVIS, unlock all phones please"

```
T+0ms    : You finish speaking the sentence
T+0ms    : PyAudio stops buffering (phrase_time_limit hit)
T+0ms    : SpeechRecognition sends audio bytes to Google STT servers
T+200ms  : Google returns: "JARVIS unlock all phones please"
T+201ms  : VoiceEngine detects "jarvis" wake word
T+201ms  : Command extracted: "unlock all phones please"
T+202ms  : asyncio.Queue.put({"type":"voice", "text":"unlock all phones please"})
T+203ms  : Main thread picks up from queue
T+203ms  : brain.process("unlock all phones please") called
T+203ms  : Groq API HTTP request sent (LLaMA 3-8b-8192)
T+400ms  : Groq returns JSON:
           {"intent":"unlock_phone","target":"all_phones",
            "response_text":"Unlocking all devices now."}
T+401ms  : router.route(result) called
T+401ms  : intent == "unlock_phone", target == "all_phones"
T+401ms  : phone_controller.unlock_all_phones() called
T+402ms  : Get all connected android devices from registry
           [phone_1: 192.168.1.101:5555, phone_2: 192.168.1.102:5555]
T+402ms  : ADB command sent to phone_1:
           adb -s 192.168.1.101:5555 shell input keyevent 26
T+450ms  : Phone 1 screen turns on
T+450ms  : ADB command sent to phone_2:
           adb -s 192.168.1.102:5555 shell input keyevent 26
T+500ms  : Phone 2 screen turns on
T+950ms  : (500ms sleep) ADB swipe sent to phone_1 → UNLOCKED
T+1000ms : ADB swipe sent to phone_2 → UNLOCKED
T+1001ms : router returns {"success":true,"message":"Unlocked 2 devices"}
T+1002ms : WebSocket broadcasts to UI:
           {"type":"action_result","success":true,"message":"Unlocked 2 devices"}
T+1002ms : 3D UI: phone_1 and phone_2 nodes flash green
T+1002ms : 3D UI: toast notification "✓ Unlocked 2 devices"
T+1003ms : voice_engine.speak("Unlocking all devices now.")
T+1003ms : pyttsx3 speaks through your speakers
T+2000ms : You hear "Unlocking all devices now."

TOTAL TIME: ~2 seconds from speaking to phones unlocked
```

---

# 8. Q&A SECTION — EXPLAIN TO ANYONE

## Basic Level Questions

**Q: What is JARVIS in simple terms?**
A: It is a Python program that listens to your voice, shows a 3D Iron Man-style interface on your screen, and controls your Android phones and PC using AI to understand what you want.

**Q: Why does it need the internet?**
A: For two things — Google STT to convert your voice to text, and Groq API to understand what the text means. Everything else (the 3D UI, gesture detection, phone control) works offline.

**Q: What happens if my phone has a PIN?**
A: ADB can wake the screen but cannot bypass the PIN lock. The phone will show the lock screen but not fully unlock. For this to work, the phone's lock screen must be set to "Swipe" (no PIN).

**Q: Can it control iPhones?**
A: No. ADB is Android-only. iOS has no equivalent developer tool that allows this kind of control. JARVIS only works with Android phones.

---

## Technical Level Questions

**Q: Why use Groq instead of just keyword matching?**
A: Keyword matching would work for exact phrases like "unlock phone 1" but fail for natural variations like "can you unlock my first device", "please wake up phone number one", "unlock the first one for me." LLaMA 3 understands all these as the same intent. It also handles completely new commands it was never specifically programmed for.

**Q: Why does the gesture engine run in a separate thread?**
A: Because OpenCV's VideoCapture.read() is a blocking call — it waits until a new frame is available from the webcam. If this ran in the main thread, it would block FastAPI from handling WebSocket messages 30 times per second. In a separate thread, it captures frames independently and the main thread only processes the results when they arrive via the queue.

**Q: What is the wake word for and can it be removed?**
A: The wake word "JARVIS" prevents the system from calling the Groq API on every background sound or conversation. Without it, your microphone would transcribe every background noise and make an API call for each one — wasting your 30 req/min limit and causing false commands. You can remove it but it is not recommended.

**Q: How does the 3D UI know when a phone connects?**
A: The device registry runs `adb devices` every 30 seconds. When it detects a new device, it calls `ws_manager.broadcast()` which sends a `device_status` message to the browser. The browser's WebSocket listener receives this and updates the Three.js sphere material color from red to green.

**Q: Why base64 for the camera feed?**
A: WebSocket transmits text (JSON strings) by default. Raw binary image data cannot be included in a JSON string directly. Base64 encoding converts binary image bytes into a string of printable characters that can safely be embedded in JSON. The trade-off is ~33% larger data size, but for a 200×150 thumbnail at 30fps this is acceptable.

**Q: What is the role of asyncio in this system?**
A: asyncio is Python's async framework for managing concurrent I/O operations. When the FastAPI server awaits a Groq API response, asyncio suspends that coroutine and processes other ready tasks (like sending a WebSocket frame) instead of blocking. This allows one Python process to handle many simultaneous operations without true multi-threading in the main async loop.

---

## Architecture Level Questions

**Q: If the Groq API goes down, does the whole system crash?**
A: No. We have a `keyword_fallback()` method in brain.py that does simple rule-based intent matching without any API. Common commands like unlock, open YouTube, open Chrome still work. The response text will be less natural but core functionality continues.

**Q: What is the CommandRouter's job?**
A: It acts as a bridge between the AI brain's abstract intent (what the user WANTS) and the concrete module that can DO it. brain.py returns `{intent: "open_app", target: "phone_1", app_name: "youtube"}`. Router translates this to `phone_controller.open_app("phone_1", "youtube")`. This separation means you can change how apps are opened without touching the AI brain code.

**Q: Why serve the 3D UI through FastAPI instead of just opening the HTML file directly?**
A: Two reasons. First, WebSocket connections require a server — you cannot open a WebSocket from a `file://` URL in most browsers due to security restrictions. Second, serving via FastAPI lets the backend send the current device state as soon as the page loads (via the WebSocket startup message), so the UI immediately reflects reality rather than starting with a blank state.

**Q: How would you add a new device type, like a smart TV?**
A: Four steps: (1) Add the TV entry to config/devices.json with a new type like "smart_tv". (2) Create a tv_control.py module with functions like open_netflix(), set_volume() using the TV's API or ADB (if Android TV). (3) Add routing logic in router.py for TV-related intents. (4) Add a new node type in the Three.js UI. The AI brain doesn't need changes — it already handles intent classification generically.

---

## Conceptual / "Why" Questions

**Q: Why is this called a "multi-modal" system?**
A: Modal means "mode of input/output." Single-modal systems accept one type of input (like a chatbot that only takes typed text). JARVIS accepts voice (audio modal) AND hand gestures (visual/spatial modal) AND UI clicks (mouse modal) simultaneously — hence multi-modal.

**Q: What is the difference between JARVIS and ULTRON in the Marvel films, and why name this project JARVIS?**
A: In Marvel, JARVIS (Just A Rather Very Intelligent System) is Tony Stark's helpful AI that follows orders — polite, obedient, and always serving the user. ULTRON is a self-aware AI that turns hostile and decides humans should not be in control. We renamed this project to JARVIS because our system is exactly that — a helpful, obedient assistant that does what you tell it. The name fits perfectly: it listens, it responds, it controls devices on your behalf, and it never acts on its own. JARVIS > ULTRON for a personal assistant.

**Q: Could this system be used for something harmful?**
A: In theory, anyone with physical access to your devices could use ADB to control phones. This is why ADB requires Developer Mode to be manually enabled on the phone, and wireless ADB only works on the same Wi-Fi network. The system has no remote access — it only works on your local network.

---

## Summary: The Mental Model

Think of JARVIS as a **smart home hub, but for your personal devices**.

```
Smart Home Hub analogy:
  Voice command → Hub understands → Controls lights/TV/AC

JARVIS (our project):
  Voice command → AI Brain understands → Controls phones/PC/browser

Extra JARVIS features:
  Hand gestures → Controls the visual interface
  3D UI → Shows what's happening in real-time
```

The sophistication is in the **understanding layer** (LLaMA 3 via Groq) and the **3D visualization** (Three.js). Everything else is plumbing — well-known tools doing well-known jobs, connected cleverly.

---

---

# 9. ERROR SCENARIOS & HOW JARVIS HANDLES THEM

Understanding what happens when things go wrong is just as important as knowing the happy path. This section covers every failure point.

## 9.1 What If the Microphone Doesn't Hear You?

```
listen_loop() calls recognizer.listen(source, timeout=5)
         │
         ├── No sound for 5 seconds
         │       ↓
         │   WaitTimeoutError raised
         │       ↓
         │   Caught silently → loop continues
         │   (no crash, just keeps listening)
         │
         ├── Sound heard but can't understand
         │       ↓
         │   UnknownValueError raised
         │       ↓
         │   Caught silently → loop continues
         │
         └── Google STT servers unreachable
                 ↓
             RequestError raised
                 ↓
             Print warning: "STT service unavailable"
                 ↓
             Loop continues (try again next time)
```

**User impact:** Nothing happens. No crash. JARVIS just keeps listening. You try again.

---

## 9.2 What If Groq API Times Out?

```
brain.process("unlock phone 1")
         │
         ├── Groq responds normally → JSON returned → all good
         │
         └── Groq timeout / error
                 ↓
             Exception caught in brain.process()
                 ↓
             keyword_fallback(text) called instead
                 ↓
             Simple rule matching:
             "unlock" + "phone" detected → returns unlock_phone intent
                 ↓
             Action still executes!
                 ↓
             Response text: "Processing your command." (generic)
```

**User impact:** Basic commands still work. Complex natural language may fail. JARVIS speaks a generic response but still executes the action.

---

## 9.3 What If ADB Is Not Installed?

```
registry.discover() called
         │
         └── subprocess.run(["adb", "devices"])
                 ↓
             FileNotFoundError: [WinError 2]
             'adb' is not recognized
                 ↓
             Caught → print warning
             "ADB not found — phone control disabled"
                 ↓
             All android devices set to OFFLINE
                 ↓
             System continues starting up normally
                 ↓
             3D UI shows all phone nodes as red (OFFLINE)
                 ↓
             Voice commands for phones:
             router.route() called
                 ↓
             phone_control.unlock_phone() called
                 ↓
             _run_adb() runs → FileNotFoundError again
                 ↓
             Returns {"success": False, "message": "ADB not installed"}
                 ↓
             UI shows red toast: "✗ ADB not installed"
```

**User impact:** Everything except phone control works. PC control, voice, gestures, 3D UI — all fine.

---

## 9.4 What If the Phone Is Connected to ADB But Screen Is Locked With PIN?

```
phone_control.unlock_phone("phone_1")
         │
         ├── adb shell input keyevent 26 → success (screen turns on)
         │
         ├── sleep(0.5)
         │
         └── adb shell input swipe 540 1600 540 800
                 ↓
             ADB command executes successfully
                 ↓
             But Android sees:
             Lock screen type = PIN/Pattern/Fingerprint
                 ↓
             Swipe gesture is ignored by PIN lock screen
                 ↓
             Phone shows PIN entry screen
                 ↓
             Function returns {"success": True} ← ADB command ran
                 ↓
             But phone NOT actually unlocked
```

**User impact:** Phone screen turns on, shows PIN screen. ADB thinks it succeeded (command ran without error) but the phone is not actually unlocked. This is an Android security feature — ADB cannot bypass PIN locks.

**Solution:** Set phone lock screen to "Swipe" in Settings → Security → Screen Lock.

---

## 9.5 What If WebSocket Disconnects Mid-Session?

```
Browser WebSocket connection drops
(e.g., network blip, browser refresh)
         │
         ▼
server/websocket_manager.py:
manager.broadcast() called
         │
         └── send to disconnected connection
                 ↓
             WebSocketDisconnect exception
                 ↓
             Caught in broadcast():
             manager.disconnect(ws) → removed from list
                 ↓
             Continues sending to remaining connections
```

```
Browser side:
WebSocket onclose event fires
         │
         ▼
Reconnection logic (we add this):
setTimeout(() => {
  ws = new WebSocket("ws://localhost:8000/ws");
  ws.onopen = () => console.log("Reconnected");
}, 2000);  // retry after 2 seconds
```

**User impact:** Brief disconnect. UI shows "RECONNECTING..." for 2 seconds. Then reconnects and resumes. No commands lost (they process on backend regardless of UI connection).

---

## 9.6 What If You Run Two Instances of JARVIS?

```
First instance: python jarvis.py → binds to port 8000 → OK
Second instance: python jarvis.py → tries to bind port 8000
         │
         └── OSError: [WinError 10048]
             Address already in use
                 ↓
             uvicorn crashes with error
```

**Solution:** Check if port 8000 is in use: `netstat -ano | findstr 8000` (Windows). Kill the old process or change the port in the code.

---

# 10. PERFORMANCE & OPTIMIZATION GUIDE

## 10.1 Where Are the Bottlenecks?

```
Operation               | Typical Time | Bottleneck?
─────────────────────────────────────────────────────
Google STT transcription | 200-500ms   | Network (Google servers)
Groq LLaMA 3 inference  | 150-300ms   | Network (Groq servers)
ADB command execution   | 100-500ms   | Network (Wi-Fi to phone)
MediaPipe per frame     | 10-30ms     | CPU
OpenCV frame capture    | 33ms (30fps)| Camera hardware
WebSocket send          | <1ms        | Local (localhost)
pyttsx3 TTS start       | 50-100ms    | CPU (audio engine init)
Three.js render frame   | 5-16ms      | GPU
```

**Total voice command time:** ~600ms–1300ms (mostly STT + Groq)
**Gesture update rate:** ~30fps (limited by camera)
**UI update latency:** <5ms (WebSocket localhost)

---

## 10.2 How to Make It Faster

**Speed up voice (biggest win):**
- Use a USB microphone instead of built-in laptop mic (cleaner audio = faster transcription)
- Keep commands short: "unlock all" instead of "can you please unlock all my phones for me"
- Reduce phrase_time_limit from 10s to 5s so it stops listening sooner

**Speed up AI response:**
- Use `llama3-8b-8192` (we already do) — fastest free Groq model
- Keep system prompt concise — fewer tokens = faster processing
- For common commands, add keyword_fallback rules to bypass Groq entirely

**Speed up ADB:**
- Use wired USB debugging instead of wireless (much faster)
- Keep phone and PC on same Wi-Fi band (5GHz > 2.4GHz for latency)
- Pre-warm ADB connection: run `adb -s serial shell echo ok` on startup

**Speed up gesture:**
- Reduce webcam resolution: `cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)` — smaller frames = faster MediaPipe
- Use `model_complexity=0` in MediaPipe (less accurate but faster)
- Send skeleton only every 3rd frame instead of every frame

---

## 10.3 Memory Usage

```
Component            | RAM Usage
─────────────────────────────────
Python base          | ~30MB
FastAPI + uvicorn    | ~50MB
MediaPipe model      | ~100MB
OpenCV               | ~30MB
pyttsx3              | ~20MB
Browser (Three.js)   | ~150MB
─────────────────────────────────
Total approx         | ~380MB
```

On a system with 8GB RAM this is perfectly fine (~5% usage). On 4GB RAM systems it may cause slowdowns if many other applications are open.

---

# 11. SECURITY CONSIDERATIONS

## 11.1 Is JARVIS Safe?

**What JARVIS can access:**
- Your microphone (always listening for wake word)
- Your webcam (running at 30fps)
- Your Android phones (via ADB, local Wi-Fi only)
- Your PC files/applications (via subprocess/pyautogui)
- Internet (for Google STT and Groq API)

**What JARVIS CANNOT do:**
- Access phones outside your local Wi-Fi network
- Bypass phone PIN/password locks
- Access other people's devices
- Store or transmit your commands anywhere (Groq API receives text but does not store it per their policy)
- Run without you starting it manually

## 11.2 The Wake Word Protection

```
Without wake word:
  Any sound → Google STT → Groq API call
  Background TV: "unlock the door" → Groq called → action maybe triggered!

With wake word ("jarvis"):
  Any sound → check for "jarvis"
  Background TV: "unlock the door" → no "jarvis" → ignored
  You say: "Jarvis, unlock phone 1" → "jarvis" detected → process command
```

The wake word is your first security layer. It prevents accidental activations.

## 11.3 Local Network Only

ADB wireless connections only work on the same Wi-Fi network. Nobody outside your home/office network can connect to your ADB-enabled phones. This is enforced by the ADB protocol itself — it only listens on the local network interface.

---

# 12. HOW TO EXTEND JARVIS — ADDING NEW FEATURES

## 12.1 Adding a New Voice Command

Example: "Jarvis, take a selfie on phone 1"

**Step 1 — Add intent to system prompt in brain.py:**
```python
# Add to the intent list in system_prompt:
"- take_selfie: user wants to take a photo with phone camera"
```

**Step 2 — Add to phone_control.py:**
```python
def take_selfie(self, device_id: str) -> dict:
    device = self.registry.get_device(device_id)
    serial = device["adb_serial"]
    # Open camera app
    self._run_adb(serial, "shell", "monkey", "-p",
                  "com.android.camera2", "-c",
                  "android.intent.category.LAUNCHER", "1")
    time.sleep(1)
    # Simulate shutter button (volume down = camera shutter on most phones)
    self._run_adb(serial, "shell", "input", "keyevent", "25")
    return {"success": True, "message": f"Selfie taken on {device_id}"}
```

**Step 3 — Add to router.py:**
```python
if intent == "take_selfie":
    result = self.phone.take_selfie(target)
```

That's it. 3 steps. The rest of the system (AI brain, voice engine, UI) automatically handles it.

---

## 12.2 Adding a New Device Type (Smart TV)

**Step 1 — Add to config/devices.json:**
```json
{
  "id": "living_room_tv",
  "name": "Living Room TV",
  "type": "android_tv",
  "adb_serial": "192.168.1.200:5555",
  "display_label": "TV",
  "icon": "📺"
}
```

**Step 2 — Create core/tv_control.py:**
```python
class TVController:
    def __init__(self, device_registry):
        self.registry = device_registry

    def open_netflix(self, device_id):
        # Android TV uses same ADB commands
        serial = self.registry.get_device(device_id)["adb_serial"]
        # Netflix package on Android TV
        subprocess.run(["adb", "-s", serial, "shell", "monkey",
                        "-p", "com.netflix.ninja",
                        "-c", "android.intent.category.LAUNCHER", "1"])
        return {"success": True, "message": "Opened Netflix on TV"}

    def set_volume(self, device_id, level):
        # ADB keyevents for volume
        serial = self.registry.get_device(device_id)["adb_serial"]
        for _ in range(level):
            subprocess.run(["adb", "-s", serial, "shell",
                            "input", "keyevent", "24"])  # VOLUME_UP
        return {"success": True, "message": f"Volume set"}
```

**Step 3 — Add TV node to Three.js UI:**
A new sphere node labeled "TV" appears in the 3D interface automatically when device_registry broadcasts the new device status.

---

## 12.3 Adding Spotify Control

**Install:** `pip install spotipy`

**Create core/spotify_control.py:**
```python
import spotipy
from spotipy.oauth2 import SpotifyOAuth

class SpotifyController:
    def __init__(self):
        self.sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id="your_client_id",
            client_secret="your_client_secret",
            redirect_uri="http://localhost:8888/callback",
            scope="user-modify-playback-state user-read-playback-state"
        ))

    def play_song(self, query: str):
        results = self.sp.search(q=query, limit=1)
        uri = results["tracks"]["items"][0]["uri"]
        self.sp.start_playback(uris=[uri])
        return {"success": True, "message": f"Playing {query}"}

    def pause(self):
        self.sp.pause_playback()
        return {"success": True, "message": "Music paused"}
```

**New voice command enabled:** "Jarvis, play Shape of You on Spotify"

---

# 13. GLOSSARY — EVERY TECHNICAL TERM EXPLAINED

| Term | Simple Explanation |
|---|---|
| **API** | A way for two programs to talk to each other. Like a waiter between you and the kitchen. |
| **ADB** | Android Debug Bridge — Google's tool to send commands to Android phones from a PC. |
| **Async / Await** | A way to write code that can do multiple things "at once" by not waiting for slow operations. |
| **Base64** | A way to convert binary data (like an image) into text so it can be sent inside a JSON string. |
| **BGR** | Blue-Green-Red — OpenCV's default color format (opposite of the usual RGB). |
| **Coroutine** | An async function in Python that can be paused and resumed. Used with asyncio. |
| **CDN** | Content Delivery Network — servers worldwide that host files (like Three.js). You link to them instead of hosting yourself. |
| **Daemon thread** | A background thread that automatically stops when the main program exits. Our voice and gesture threads are daemons. |
| **FastAPI** | A Python web framework for building APIs and servers. Fast and supports async. |
| **GIL** | Global Interpreter Lock — Python's limitation that prevents true parallel execution of Python code across threads. |
| **Groq** | A company that runs AI models on specialized hardware. Offers free API access to LLaMA 3. |
| **GPU** | Graphics Processing Unit — a processor specialized for rendering graphics and running AI models. |
| **Intent** | What the user WANTS to do. "unlock my phone" has intent = unlock_phone. |
| **JSON** | JavaScript Object Notation — a text format for structured data. {"key": "value"}. |
| **Keyevent** | An Android ADB command that simulates pressing a hardware button (like power = 26, volume up = 24). |
| **Landmark** | A specific detected point on the hand (MediaPipe returns 21 of them). |
| **LLM** | Large Language Model — an AI trained on massive text data. Can understand and generate text. GPT, LLaMA, etc. |
| **LLaMA** | Meta's open-source LLM. "LLaMA 3" is the third version. We use the 8B (8 billion parameter) variant. |
| **MediaPipe** | Google's library for detecting hands, faces, and poses in real-time from camera input. |
| **Multi-modal** | A system that accepts multiple types of input (voice + gesture + text). |
| **OpenCV** | Open Computer Vision — the world's most popular library for processing images and video. |
| **pyttsx3** | Python text-to-speech library. Uses your OS's built-in voice engine. Works offline. |
| **Raycaster** | A Three.js tool that casts an invisible ray from your mouse cursor into the 3D scene to detect what was clicked. |
| **REST API** | A standard way of building web APIs using HTTP methods (GET, POST, etc.). |
| **RGB** | Red-Green-Blue — the standard color format for images. |
| **Socket** | A low-level network connection endpoint. WebSocket is built on top of regular sockets. |
| **SpeechRecognition** | Python library for capturing microphone audio and converting it to text. |
| **STT** | Speech-to-Text — converting spoken audio into written text. |
| **subprocess** | Python module for running shell/terminal commands from within Python code. |
| **Thread** | A unit of execution that can run concurrently with other threads in the same process. |
| **Three.js** | JavaScript library for creating 3D graphics in the browser using WebGL. |
| **Token** | The smallest unit of text that an LLM processes. Roughly a word or part of a word. |
| **TTS** | Text-to-Speech — converting written text into spoken audio. |
| **uvicorn** | A fast Python ASGI server that runs FastAPI applications. |
| **Wake word** | A trigger word that activates a voice assistant. Ours is "jarvis". |
| **WebGL** | Web Graphics Library — a browser API for rendering 2D and 3D graphics on the GPU. |
| **WebSocket** | A protocol for real-time, bidirectional, persistent communication between browser and server. |
| **Wi-Fi ADB** | Wireless ADB — connecting to Android phones over Wi-Fi instead of USB cable. |

---

# 14. JARVIS vs REAL ASSISTANTS — HOW WE COMPARE

| Feature | Our JARVIS | Google Assistant | Alexa | Siri |
|---|---|---|---|---|
| **Cost** | Free (self-hosted) | Free | Free (needs Echo) | Free (needs Apple device) |
| **Privacy** | Local + Groq API | Google servers | Amazon servers | Apple servers |
| **Android phone ADB control** | ✅ Yes | ❌ No | ❌ No | ❌ No |
| **Custom wake word** | ✅ Yes (change in code) | ❌ Fixed ("Hey Google") | ❌ Fixed ("Alexa") | ❌ Fixed ("Hey Siri") |
| **3D Visual Interface** | ✅ Yes (Iron Man style) | ❌ No | ❌ No | ❌ No |
| **Hand gesture control** | ✅ Yes | ❌ No | ❌ No | ❌ No |
| **Works without internet** | ⚠️ Partial (no STT/AI) | ❌ No | ❌ No | ⚠️ Partial |
| **Open source / customizable** | ✅ Fully | ❌ No | ❌ No | ❌ No |
| **Multi-device control** | ✅ Yes (3+ phones) | ⚠️ Limited | ⚠️ Limited | ⚠️ Apple only |
| **PC/laptop control** | ✅ Yes | ❌ No | ❌ No | ❌ No |
| **Smart home (Alexa/Hue etc.)** | ⚠️ Extendable | ✅ Yes | ✅ Yes | ✅ Yes |
| **NLP quality** | ⭐⭐⭐⭐ (LLaMA 3) | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |

**Our JARVIS wins at:** Visual experience, phone control depth, full customizability, gesture control, no monthly cost.
**Commercial assistants win at:** Smart home ecosystems, always-on reliability, NLP accuracy, mobile integration.

---

# 15. FINAL PROJECT SUMMARY CARD

```
┌──────────────────────────────────────────────────────────────┐
│              PROJECT JARVIS (Codename: Leo)                   │
│           Real-Life Multi-Modal AI Assistant System           │
├──────────────────────────────────────────────────────────────┤
│  INPUT METHODS                                               │
│  • Voice commands (wake word: "Jarvis" + variants)           │
│  • Virtual Mouse (hand gestures via webcam)                  │
│  • UI clicks (3D node interaction)                           │
├──────────────────────────────────────────────────────────────┤
│  AI INTELLIGENCE                                             │
│  • OpenRouter (Gemini 2.0/LLaMA 3.3) — Primary             │
│  • Groq (Qwen 32B/LLaMA 3.3) — Fallback                    │
│  • Keyword matching — Offline safety net                     │
│  • 24+ intent types (vs 7 before)                           │
│  • Persistent memory (SQLite) — remembers you               │
│  • Casual personality (not robotic)                          │
├──────────────────────────────────────────────────────────────┤
│  GESTURE CONTROL (Virtual Mouse — Option 2 Scheme)           │
│  • ✋ Open Palm  → Move cursor (palm center tracked)         │
│  • ✊ Fist       → Left click (position freeze + drag mode)  │
│  • ✌️ V-Sign     → Right click                               │
│  • ☝️ Index Only  → Scroll up/down                           │
│  • 1-Euro Filter for adaptive smoothing                      │
├──────────────────────────────────────────────────────────────┤
│  DEVICE & SYSTEM CONTROL                                     │
│  • Android phones: unlock, open apps, battery (ADB)          │
│  • PC/Laptop: apps, browser, volume, screenshot, clipboard   │
│  • File/Folder Search: searches entire PC drive              │
│  • WiZ Smart Lights: brightness, color control              │
│  • Web: Google search, YouTube search                        │
├──────────────────────────────────────────────────────────────┤
│  PRODUCTIVITY ENGINE                                         │
│  • Reminders: set, alert, manage (SQLite)                    │
│  • Timers: countdown with voice alert                        │
│  • Notes: save, read, list, delete                           │
│  • Weather: real-time (OpenWeatherMap)                       │
│  • Calculator: natural language math + unit conversion       │
│  • Dictionary: definitions (DictionaryAPI.dev)               │
│  • News: headlines (GNews API)                               │
│  • Daily Briefing: personalized morning summary             │
├──────────────────────────────────────────────────────────────┤
│  VISION & DOCUMENT INTELLIGENCE                              │
│  • Screen Reading: capture screen → Gemini Vision reads it   │
│  • PDF Summarizer: upload PDF → get summary                  │
├──────────────────────────────────────────────────────────────┤
│  VISUAL INTERFACE                                            │
│  • Three.js 3D HUD (Iron Man style, rotating torus rings)    │
│  • Live camera feed (320×240) + hand skeleton overlay        │
│  • Device nodes with real-time online/offline status         │
│  • Command history + toast notifications                     │
│  • Boot sequence animation on startup                        │
├──────────────────────────────────────────────────────────────┤
│  TECH STACK                                                  │
│  Python 3.13 │ FastAPI │ Three.js │ OpenRouter + Groq        │
│  MediaPipe Tasks API │ OpenCV │ faster-whisper + Google STT  │
│  ADB │ pyttsx3 │ pyautogui │ SQLite │ WebSockets             │
│  psutil │ pyperclip │ requests │ pywizlight │ ctypes         │
├──────────────────────────────────────────────────────────────┤
│  HARDWARE (User's Machine)                                   │
│  CPU: 11th Gen Intel Core i5                                 │
│  RAM: 16GB                                                   │
│  GPU: NVIDIA RTX 2050 (4GB VRAM) — CUDA not yet configured   │
│  OS: Windows 11                                              │
├──────────────────────────────────────────────────────────────┤
│  COST                                                        │
│  Hardware: ₹0 (uses your existing PC + phones)               │
│  Software: ₹0 (all free tiers)                               │
│  Running cost: ₹0 (OpenRouter free / Groq 30 req/min)       │
└──────────────────────────────────────────────────────────────┘
```

---

---

# 16. CODE PATTERNS — UNDERSTANDING THE CORE PATTERNS USED

This section explains the recurring code patterns used throughout JARVIS so that when you read the code, nothing surprises you.

## 16.1 The Singleton Pattern (WebSocketManager, DeviceRegistry)

A Singleton ensures only ONE instance of a class exists in the entire program. We use it for WebSocketManager because there must be exactly one list of connected WebSocket clients — not multiple separate lists.

```python
# Without Singleton — WRONG
class WebSocketManager:
    def __init__(self):
        self.connections = []

manager1 = WebSocketManager()  # has its own empty list
manager2 = WebSocketManager()  # has a DIFFERENT empty list
# They don't share connections — broadcasting from manager1
# won't reach clients connected to manager2
```

```python
# With Singleton — CORRECT
class WebSocketManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.connections = []
        return cls._instance

manager1 = WebSocketManager()
manager2 = WebSocketManager()
# manager1 IS manager2 — same object, same list
```

**In JARVIS:** We instantiate WebSocketManager once in `server/app.py` and pass it to every module that needs to broadcast. This way voice engine, gesture engine, and router all broadcast to the same set of clients.

---

## 16.2 The Callback Pattern (VoiceEngine)

A callback is a function you pass to another function to be called later. VoiceEngine doesn't know what to DO with a command — it just captures it. We tell it what to do via callback.

```python
# VoiceEngine doesn't know about brain.py or router.py
# It just calls whatever function was given to it

class VoiceEngine:
    def __init__(self, on_command_callback):
        self.callback = on_command_callback   # store the function

    def listen_loop(self):
        while True:
            text = self.transcribe()
            if "jarvis" in text:
                command = text.replace("jarvis", "").strip()
                self.callback(command)   # call whatever was passed in
```

```python
# In app.py — we define what happens and pass it in
async def handle_command(text):
    result = await brain.process(text)
    await router.route(result)

voice = VoiceEngine(on_command_callback=handle_command)
# Now VoiceEngine calls handle_command() whenever it hears a command
```

**Why this is good:** VoiceEngine can be reused with completely different logic just by passing a different callback. It has no dependency on brain.py or router.py.

---

## 16.3 The Thread + asyncio Bridge Pattern

This is the trickiest part. Voice runs in a Thread (blocking), but handle_command is an async function (asyncio). You cannot call async functions directly from threads.

```python
# WRONG — this will crash
def listen_loop(self):
    command = self.transcribe()
    await self.callback(command)   # SyntaxError: await outside async function
```

```python
# CORRECT — bridge thread to asyncio event loop
import asyncio

class VoiceEngine:
    def __init__(self, on_command_callback, loop):
        self.callback = on_command_callback
        self.loop = loop   # the main asyncio event loop

    def listen_loop(self):
        command = self.transcribe()
        # Schedule the async callback on the main event loop
        # from this background thread
        asyncio.run_coroutine_threadsafe(
            self.callback(command),
            self.loop
        )
```

```python
# In app.py — pass the running event loop
loop = asyncio.get_event_loop()
voice = VoiceEngine(on_command_callback=handle_command, loop=loop)
```

**Mental model:** Think of the event loop as a task manager. The voice thread is a worker in another room. `run_coroutine_threadsafe` is like sliding a task note under the door — the task manager picks it up and schedules it properly.

---

## 16.4 The Context Manager Pattern (Microphone)

SpeechRecognition uses Python's `with` statement (context manager) for the microphone:

```python
with sr.Microphone() as source:
    audio = recognizer.listen(source)
```

The `with` statement ensures:
- Microphone is opened BEFORE the block runs
- Microphone is CLOSED after the block ends (even if an exception occurs)
- No resource leaks — mic is always released properly

Without this, the microphone could stay locked, preventing other applications from using it.

---

## 16.5 The Producer-Consumer Pattern (asyncio.Queue)

Voice thread PRODUCES commands. Main thread CONSUMES them. Queue sits between them.

```
Voice Thread (Producer)          Main Thread (Consumer)
───────────────────────          ──────────────────────
transcribe audio
detect wake word
extract command
queue.put(command)  ──────────►  command = await queue.get()
                                 result = await brain.process(command)
                                 await router.route(result)

Gesture Thread (Producer)
─────────────────────────
detect gesture
queue.put(gesture)  ──────────►  gesture = await queue.get()
                                 handle_gesture(gesture)
```

**Why Queue:** Without it, if voice and gesture both triggered simultaneously, they would both call brain.process() at the same time — causing a race condition. Queue serializes them — processes one at a time, in order.

---

# 17. THE JAVASCRIPT SIDE — THREE.JS CONCEPTS EXPLAINED

Since most of the project is Python but the UI is JavaScript + Three.js, here is what you need to understand about that side.

## 17.1 The Three.js Scene Graph

Think of the Three.js scene like a tree of objects:

```
Scene (root)
├── AmbientLight          (fills everything with soft light)
├── DirectionalLight      (like the sun — casts shadows)
├── TorusGeometry ring 1  (outer rotating ring)
│   └── MeshBasicMaterial (cyan wireframe)
├── TorusGeometry ring 2  (middle ring, different axis)
├── TorusGeometry ring 3  (inner ring)
├── SphereGeometry node 1 (Phone 1)
│   └── MeshPhongMaterial (shiny, reacts to light)
├── SphereGeometry node 2 (Phone 2)
├── SphereGeometry node 3 (Phone 3)
├── SphereGeometry node 4 (Laptop)
└── GridHelper            (floor grid lines)
```

Every object in the scene is called a **Mesh** = Geometry (shape) + Material (appearance).

## 17.2 The Animation Loop

```javascript
function animate() {
    requestAnimationFrame(animate);  // schedule next frame (~60fps)

    // Rotate the rings every frame
    ring1.rotation.x += 0.01;
    ring2.rotation.y += 0.008;
    ring3.rotation.z += 0.006;

    // Update controls (OrbitControls for mouse drag)
    controls.update();

    // Render the scene from the camera's perspective
    renderer.render(scene, camera);
}

animate();  // start the loop
```

`requestAnimationFrame` is the browser's built-in function for smooth animations. It calls your function before every screen repaint — typically 60 times per second. This is why the rings rotate smoothly.

## 17.3 Raycasting — How Node Clicks Work

When you click the 3D UI, how does JARVIS know WHICH node you clicked?

```javascript
const raycaster = new THREE.Raycaster();
const mouse = new THREE.Vector2();

window.addEventListener('click', (event) => {
    // Convert mouse pixel position to -1 to +1 range
    mouse.x = (event.clientX / window.innerWidth) * 2 - 1;
    mouse.y = -(event.clientY / window.innerHeight) * 2 + 1;

    // Cast a ray from camera through the mouse position
    raycaster.setFromCamera(mouse, camera);

    // Find all objects the ray intersects
    const intersects = raycaster.intersectObjects(deviceNodes);

    if (intersects.length > 0) {
        // First intersection = closest object to camera
        const clickedNode = intersects[0].object;
        const deviceId = clickedNode.userData.deviceId;

        // Send to backend
        ws.send(JSON.stringify({
            type: "node_click",
            device_id: deviceId
        }));
    }
});
```

**Mental model:** A ray is like a laser pointer shooting from your camera through your mouse cursor. Whatever the laser hits first is what was clicked.

## 17.4 WebSocket in the Browser

```javascript
// Connect
const ws = new WebSocket("ws://localhost:8000/ws");

// When connection opens
ws.onopen = () => {
    console.log("Connected to JARVIS backend");
};

// When message arrives from Python
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);

    if (data.type === "device_status") {
        updateNodeColor(data.device_id, data.connected);
    }
    else if (data.type === "jarvis_speak") {
        showResponseText(data.text);
    }
    else if (data.type === "camera_frame") {
        drawCameraFrame(data.frame);  // base64 JPEG
    }
    else if (data.type === "gesture_skeleton") {
        drawHandSkeleton(data.landmarks);
    }
};

// Send to Python backend
ws.send(JSON.stringify({
    type: "node_click",
    device_id: "phone_1"
}));

// Handle disconnection
ws.onclose = () => {
    console.log("Disconnected — retrying in 2s");
    setTimeout(() => location.reload(), 2000);
};
```

---

# 18. UNDERSTANDING THE GROQ SYSTEM PROMPT — DEEP DIVE

The system prompt is the most important piece of the AI Brain. It is what transforms a general-purpose LLM into JARVIS's specific command parser.

## 18.1 Why System Prompts Work

LLMs are trained to be helpful and follow instructions. The system prompt is like a job description given before every conversation. Because LLaMA 3 was trained on millions of examples including JSON, API documentation, and instruction-following datasets, it is very good at following precise format requirements.

## 18.2 The Full System Prompt Explained Line by Line

```python
system_prompt = """
You are JARVIS, an advanced AI assistant that controls multiple devices.
```
This establishes the identity and role. LLMs respond differently based on who they are told to be. "Advanced AI assistant that controls devices" primes it to think about device actions rather than essays or poetry.

```python
You receive voice commands from the user and must respond
with a structured JSON object.
```
Tells it the exact input type (voice commands) and exact output format (JSON). This is critical — without specifying JSON, it would respond in natural language.

```python
Your JSON response must ALWAYS follow this exact schema:
{
  "intent": "...",
  "target": "...",
  "action": "...",
  "app_name": "...",
  "query": "...",
  "response_text": "..."
}
```
Providing the exact schema with all keys forces the model to always include all fields. If we didn't specify this, sometimes it might return `{"intent": "unlock"}` without the other fields, breaking our parser.

```python
Intent guide:
- unlock_phone: user wants to unlock a phone
- open_app: user wants to open a specific app
...
```
Without this guide, the model might invent its own intent names like "phone_unlock" or "UNLOCK_DEVICE". By listing exact strings, we ensure consistency every time.

```python
Return ONLY valid JSON. No preamble. No explanation.
No markdown code blocks.
```
This prevents the model from saying:
```
Sure! Here is the JSON for your request:
```json
{"intent": "unlock_phone"...}
```
That markdown and preamble would break `json.loads()`. We need raw JSON only.

## 18.3 Temperature = 0.1 — Why So Low?

Temperature controls randomness:
- Temperature 0.0 = always picks the most likely token (deterministic)
- Temperature 1.0 = more random, creative
- Temperature 2.0 = very random, often nonsensical

For command parsing we want **determinism**. "Unlock phone 1" should ALWAYS return `unlock_phone` — not sometimes `open_phone`, not sometimes `phone_unlock`. Low temperature ensures consistency.

## 18.4 What Happens With Ambiguous Commands

```
Input: "Jarvis, wake up my devices"

LLM interprets:
- "wake up" = could mean unlock (wake screen) OR could mean something else
- "devices" = ambiguous — which ones?

Most likely JSON output:
{
  "intent": "unlock_phone",
  "target": "all_phones",
  "action": "unlock",
  "response_text": "Waking all devices now."
}
```

The LLM uses context to make reasonable assumptions. "Wake up devices" is semantically close to "unlock phones" in the vector space it learned from training data. This is why LLM intent parsing is so much better than keyword matching.

---

# 19. MEDIAPIPE HAND DETECTION — TECHNICAL DEPTH

## 19.1 How the Neural Network Was Trained

MediaPipe's hand model was trained by Google on:
- Thousands of annotated hand images (human-labelled landmark positions)
- Synthetic rendered 3D hand images (generated by computer graphics)
- Various skin tones, lighting conditions, backgrounds

This means it works reasonably well across different skin tones and lighting. However it can struggle with:
- Very dark lighting (poor contrast)
- Occluded hands (hand partially behind object)
- Two hands close together
- Non-standard hand positions (extreme angles)

## 19.2 The Two-Stage Pipeline in Detail

**Stage 1 — BlazePalm (Fast Palm Detector):**
- Input: Full camera frame (resized to 256×256)
- Architecture: Lightweight CNN optimized for mobile
- Output: Bounding box around the palm + orientation
- Speed: ~3ms per frame
- This runs FIRST on every frame

**Stage 2 — Hand Landmark Model:**
- Input: Cropped palm region (224×224)
- Architecture: Deeper CNN
- Output: 21 × 3D coordinates (normalized 0–1)
- Speed: ~10ms per frame
- Only runs when Stage 1 found a hand

This two-stage approach is efficient: Stage 1 quickly filters out frames with no hands, Stage 2 only runs on confirmed hand regions.

## 19.3 The 21 Landmark Connections (for drawing skeleton)

When we draw the hand skeleton, we connect specific pairs of landmarks:

```python
HAND_CONNECTIONS = [
    # Thumb
    (0, 1), (1, 2), (2, 3), (3, 4),
    # Index finger
    (0, 5), (5, 6), (6, 7), (7, 8),
    # Middle finger
    (0, 9), (9, 10), (10, 11), (11, 12),
    # Ring finger
    (0, 13), (13, 14), (14, 15), (15, 16),
    # Pinky
    (0, 17), (17, 18), (18, 19), (19, 20),
    # Palm connections
    (5, 9), (9, 13), (13, 17)
]
```

Each tuple (A, B) means "draw a line from landmark A to landmark B." This is how we get the skeleton outline visible in the camera feed.

---

# 20. WHAT YOU SHOULD BE ABLE TO EXPLAIN TO ANYONE

After reading this document, you should be able to answer ALL of the following confidently:

## To a Non-Technical Person:
- "It is like having a real-life Iron Man assistant. You speak to it, wave your hand, and it controls your phones and computer."
- "It uses AI to understand what you are saying, not just pre-programmed keywords."
- "The 3D display is like a heads-up display, but on your monitor screen instead of floating in the air."

## To a CS Student:
- "The backend is FastAPI with WebSocket support. Voice and gesture engines run in daemon threads and communicate with the async main loop via asyncio.Queue."
- "Intent classification is done by LLaMA 3 via Groq API with a structured JSON output schema enforced through the system prompt."
- "Phone control uses ADB shell commands over wireless TCP connection, gesture detection uses MediaPipe's 21-landmark hand model with custom finger extension logic."

## To a Senior Developer / Interviewer:
- "The architecture follows a clear separation of concerns: input capture (voice/gesture), intelligence (LLM), routing (CommandRouter), and output (device controllers). Each module is independently testable."
- "Thread safety is handled by routing all cross-thread communication through asyncio.Queue, avoiding race conditions on the Groq API. The WebSocketManager uses a single shared connection list broadcast pattern."
- "The system degrades gracefully — ADB failure disables phone control but leaves everything else running; Groq failure triggers local keyword fallback; WebSocket disconnection auto-reconnects after 2 seconds."

## To an HPE Panel (If Presenting This):
- "This project demonstrates practical application of multi-modal AI systems, combining speech recognition, computer vision, and LLM-based NLP in a unified pipeline."
- "The architectural pattern mirrors production agentic systems — a central orchestrator (CommandRouter) receiving structured output from an AI model and dispatching to specialized action modules — similar in concept to the Agentic Bug Triage system."
- "Key engineering decisions prioritized developer experience and cost: Groq over OpenAI for zero cost and 5x lower latency, MediaPipe over custom CV models to eliminate training overhead, WebSockets over polling for real-time UI without network overhead."

---

---

# 21. SKILLS ARCHITECTURE — THE PLUGIN SYSTEM

JARVIS uses a **skills-based plugin architecture** — each capability is a separate, self-contained module in the `skills/` directory. This makes the system modular, easy to extend, and easy to disable parts without breaking others.

## 21.1 How the Skill System Works

```
Voice Command Received
    ↓
AI Brain classifies intent (e.g., intent = "weather")
    ↓
CommandRouter / SkillManager checks which skill handles this intent
    ↓
Skill module is invoked (e.g., UtilitiesSkill.handle_weather(query))
    ↓
Skill returns result dict: {success: True, message: "Delhi: 32°C, sunny"}
    ↓
Router broadcasts result to UI + speaks via TTS
```

## 21.2 The BaseSkill Abstract Class (`core/base_skill.py`)

All skills inherit from `BaseSkill`. This ensures every skill has the same interface:

```python
class BaseSkill:
    def __init__(self, ws_manager, voice_engine=None):
        self.ws = ws_manager
        self.voice = voice_engine

    async def handle(self, intent: str, data: dict) -> dict:
        """Every skill must implement this."""
        raise NotImplementedError

    async def broadcast(self, message: dict):
        """Helper to send data to UI via WebSocket."""
        await self.ws.broadcast(message)
```

## 21.3 All Skill Modules

| Skill File | Handles Intents | Key Dependencies |
|---|---|---|
| `skill_pc_control.py` | pc_control, web_search, file_search, screenshot, volume_control, clipboard, system_info | pyautogui, subprocess, os, psutil, pyperclip |
| `skill_phone_control.py` | unlock_phone, open_app, battery, music_control, whatsapp | ADB (subprocess), phone_control.py |
| `skill_reminders.py` | reminder, timer, note | reminders.py (SQLite) |
| `skill_utilities.py` | weather, calculate, define, translate, news, general | utilities.py, requests |
| `skill_vision_reader.py` | read_screen, screen_analysis, camera_control | pyautogui (screenshot), OpenRouter Vision |
| `skill_wiz_light.py` | wiz_light (smart home) | pywizlight library |
| `skill_pdf_summarizer.py` | pdf_summarize | pypdf / PyPDF2, OpenRouter |

## 21.4 Adding a New Skill

To add a new capability (e.g., Spotify control), you:
1. Create `skills/skill_spotify.py` inheriting from `BaseSkill`
2. Add the new intent (e.g., `"spotify_play"`) to the AI brain's system prompt in `brain.py`
3. Register the skill in `skill_manager.py`
4. No other files need to change

The skill system is the reason new features can be added in under 30 minutes.

---

# 22. VIRTUAL MOUSE CONTROL SYSTEM — COMPLETE DEEP DIVE

The virtual mouse is the most technically sophisticated gesture feature in JARVIS. It lets you control your PC cursor entirely with your hand in front of the webcam.

## 22.1 The Gesture Scheme (Option 2 — Open Palm & Fist)

This was designed after testing and iteration. The scheme was chosen specifically because:
- **Open Palm and Fist are maximally distinct shapes** — the camera almost never confuses them
- **Tracking the palm center (not a fingertip) for movement** gives rock-solid stability
- **Cursor freeze on fist** means clicking is always precise even if your hand moves slightly while closing

| Gesture | Hand Shape | Action | Why This Shape |
|---|---|---|---|
| ✋ **Open Palm** | 4+ fingers extended | Move cursor | Stable, large tracking target |
| ✊ **Fist / Soft Squeeze** | All 4 fingers curled down | Left Click / Drag | Maximally distinct from palm |
| ✌️ **V-Sign / Peace Sign** | Index + Middle extended | Right Click | Natural two-finger gesture |
| ☝️ **Index Only** | Only index finger extended | Scroll up/down | Pointing gesture |

## 22.2 The 1-Euro Filter — How Jitter Is Eliminated

Raw MediaPipe landmark positions jitter slightly every frame, even when your hand is still. Without smoothing, the cursor would shake constantly.

The **1-Euro Filter** is an adaptive filter that:
- Applies **heavy smoothing when the hand is still** (removes micro-jitter)
- Applies **light smoothing when the hand is moving fast** (preserves responsiveness)
- Uses the **derivative (speed) of the position** to decide how much to smooth

```python
class OneEuroFilter:
    def __init__(self, min_cutoff=1.5, beta=0.1, d_cutoff=1.0):
        # min_cutoff: base smoothing level (higher = smoother but more lag)
        # beta: speed coefficient (higher = faster response when moving fast)
        # d_cutoff: derivative smoothing

    def filter(self, x, t):
        # Calculate time delta since last frame
        # Estimate velocity (derivative)
        # Calculate adaptive cutoff frequency
        # Apply low-pass filter with adaptive cutoff
        # Return smoothed position
```

We use `min_cutoff=1.5, beta=0.1` — tuned through testing to give the best balance of smoothness and responsiveness on the user's 1920×1080 screen.

## 22.3 Position Snap-Lock on Click

**The problem with naive clicking:** When you close your hand into a fist, your entire hand moves slightly — which would move the cursor right as you're clicking, causing misses.

**The solution — Position Snap-Lock:**
```
Frame N:   Hand is Open Palm → cursor follows palm center → cursor at (650, 400)
Frame N+1: First frame detected as Fist:
           → cursor position FREEZES immediately at (650, 400)  ← snap-lock!
           → LEFT MOUSE BUTTON DOWN event fires at frozen position
           → Even if palm moves 50px while closing the fist, click lands at (650, 400)
Frames N+2 to N+5: Still fist, under 300ms:
           → Cursor stays frozen (precise click mode)
Frames N+6+: Still fist, over 300ms:
           → DRAG MODE ACTIVATES: cursor unfreezes and follows palm again
           → Button remains held down → you are now dragging
```

## 22.4 Tracking Palm Center vs Fingertip

**Old approach (V-sign, index fingertip tracking):**
- Tracked landmark[8] (index fingertip)
- Fingertip is small → jitters more
- V-sign is an awkward shape to hold

**New approach (palm center tracking — landmark[9]):**
- Tracks landmark[9] = Middle Finger MCP (base joint) — the geometric center of the palm
- Palm center is large and stable → much less jitter naturally
- Open palm is a natural, comfortable pose
- Result: cursor movement feels like moving a physical mouse

## 22.5 The Backpressure System (Prevents System Freeze)

Before the backpressure fix, switching browser tabs would cause the system to freeze. Here's why:

```
Browser tab switched → WebSocket still connected but UI not rendering
    ↓
Gesture engine keeps sending 30 frames/second
    ↓
WebSocket buffer fills up (thousands of unprocessed frames queued)
    ↓
Python RAM usage spikes → system slows/freezes
```

**The fix — two boolean flags:**
```python
self._frame_sending = False   # True while a camera frame WS send is in-flight
self._skel_sending = False    # True while skeleton data WS send is in-flight

# Before sending:
if not self._frame_sending:
    self._frame_sending = True
    # send frame → when done, _frame_sending = False
    # If still True → skip this frame → buffer never fills
```

This ensures only ONE frame is ever queued at a time — new frames are simply dropped if the previous one hasn't been acknowledged. The UI gets slightly lower effective framerate but the system stays responsive.

## 22.6 Cursor Zone Mapping

Not the full camera view is used for cursor movement — a **center zone** is defined:

```
Camera frame: 0.0 ───────────────────── 1.0 (x-axis)
                    ┌─────────────┐
              0.18  │  ACTIVE     │  0.82   ← ZONE_L to ZONE_R
                    │  CURSOR     │
              0.18  │  ZONE       │  0.82   ← ZONE_T to ZONE_B
                    └─────────────┘
              0.0 ───────────────────── 1.0 (y-axis)
```

Moving your palm within this zone maps to the full screen area. Moving to the edge of the zone = edge of screen. Moving outside the zone = clamped to screen edge.

This gives comfortable working range without needing to move your hand to extreme positions.

---

# 23. MEMORY, REMINDERS, TIMERS & NOTES ENGINE

## 23.1 Memory Engine (`core/memory.py`)

JARVIS remembers you across sessions using SQLite. There are two types of memory:

### Short-Term Memory (Conversation History)
```sql
CREATE TABLE conversations (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    role      TEXT NOT NULL,       -- 'user' or 'assistant'
    message   TEXT NOT NULL,       -- the actual text
    intent    TEXT,                -- classified intent
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
```
- Stores every command you give and every response JARVIS gives
- Last **25 conversations** are injected into the AI brain context on each new command
- This means JARVIS "remembers" what you were just talking about
- Automatically cleaned up (keeps last 1,000 entries)

### Long-Term Memory (User Facts)
```sql
CREATE TABLE memories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    key        TEXT UNIQUE NOT NULL,   -- e.g., 'user_name', 'city'
    value      TEXT NOT NULL,          -- e.g., 'Anuj', 'Jaipur'
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```
- Stores persistent facts extracted from conversations
- Examples: `user_name = "Anuj"`, `city = "Jaipur"`, `preferred_language = "Hinglish"`
- Used by BriefingEngine to personalize greetings
- Survives across sessions — JARVIS will remember your name next time

### How Facts Are Extracted:
```
You say: "Jarvis, my name is Anuj"
    ↓
Brain classifies: intent = "general"
    ↓
Memory engine detects: entity extraction → key="user_name", value="Anuj"
    ↓
memory.set_memory("user_name", "Anuj")
    ↓
Next session: brain.process() called → memory context injected:
"[Context: User's name is Anuj, City: unknown]"
```

## 23.2 Reminder Engine (`core/reminders.py`)

Manages three types of time-aware data:

### Reminders
```sql
CREATE TABLE reminders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,        -- "Call mom"
    remind_at  DATETIME NOT NULL,    -- "2026-09-25 18:00:00"
    is_done    INTEGER DEFAULT 0,    -- 0=pending, 1=alerted
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

**How reminders work:**
1. You say: "Jarvis, remind me at 6 PM to call mom"
2. Brain returns: `{intent: "reminder", action: "at 6 PM", query: "call mom"}`
3. ReminderEngine parses "at 6 PM" → converts to absolute datetime
4. Stores in SQLite
5. Background thread checks every 30 seconds:
   - If `remind_at <= now AND is_done == 0`:
     → JARVIS speaks: "Reminder: call mom!"
     → WebSocket broadcasts alert to UI
     → Marks `is_done = 1`

### Timers (Countdown)
```sql
CREATE TABLE timers (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    label            TEXT,            -- "Pizza timer"
    duration_seconds INTEGER NOT NULL, -- 600 for 10 minutes
    started_at       DATETIME NOT NULL,
    is_done          INTEGER DEFAULT 0
);
```

- "Set a 10-minute timer" → stores `duration_seconds = 600`, `started_at = now`
- Background checker: `if (now - started_at).seconds >= duration_seconds AND is_done == 0` → fire alert
- JARVIS speaks: "Your 10-minute timer is done!"

### Notes
```sql
CREATE TABLE notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    content    TEXT NOT NULL,       -- "Buy milk tomorrow"
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

- **Save**: "Note: buy milk tomorrow" → stores content
- **Read/List**: "Show my notes" → reads last N notes
- **Delete**: "Delete my notes about milk" → searches and removes

## 23.3 The Background Checker Thread

All three (reminders, timers) share one background daemon thread that wakes every 30 seconds:

```
Background Thread (30s interval)
    ↓
[1] Query DB: SELECT * FROM reminders WHERE remind_at <= NOW() AND is_done = 0
    → For each due reminder: speak + broadcast + mark done
    ↓
[2] Query DB: SELECT * FROM timers WHERE is_done = 0
    → For each timer: check if (now - started_at) >= duration
    → If expired: speak + broadcast + mark done
```

This happens completely in the background — you don't need to ask JARVIS to check reminders. It will interrupt you automatically when something is due.

---

# 24. UTILITIES, BRIEFING & DAILY INTELLIGENCE

## 24.1 Utilities Engine (`core/utilities.py`)

Provides real-time information capabilities via free APIs:

### Weather (OpenWeatherMap)
```
You: "Jarvis, what's the weather in Mumbai?"
    ↓
Brain: {intent: "weather", query: "Mumbai"}
    ↓
Utilities.get_weather("Mumbai")
    → GET api.openweathermap.org/data/2.5/weather?q=Mumbai&units=metric
    → Returns: "Mumbai: 32°C, partly cloudy. Feels like 36°C. Humidity 78%"
    ↓
JARVIS speaks the result
```
Requires: Free `WEATHER_API_KEY` from openweathermap.org in `.env`

### Calculator (Natural Language Math)
```
You: "Jarvis, what is 15 percent of 4500?"
You: "Jarvis, convert 50 km to miles"
You: "Jarvis, what is the square root of 144?"
    ↓
Brain: {intent: "calculate", query: "15 percent of 4500"}
    ↓
Utilities.calculate("15 percent of 4500")
    → Parses natural language patterns:
      "X percent of Y" → (X/100) * Y
      "X km to miles" → X * 0.621371
      "sqrt of X" → math.sqrt(X)
    → Returns: "15% of 4500 = 675.0"
```
Works completely offline — no API needed for math.

### Dictionary (DictionaryAPI.dev)
```
You: "Jarvis, what does serendipity mean?"
    ↓
Utilities.define("serendipity")
    → GET api.dictionaryapi.dev/api/v2/entries/en/serendipity (FREE, no key)
    → Returns: definition + phonetics + example sentences
```

### News (GNews)
```
You: "Jarvis, what's in the news today?"
    ↓
Utilities.get_news()
    → GET gnews.io/api/v4/top-headlines?lang=en&country=in (free tier)
    → Returns: top 5 headlines
    → JARVIS reads them out one by one
```

### Translation
```
You: "Jarvis, translate hello to Hindi"
    ↓
Brain: {intent: "translate", query: "hello", action: "hindi"}
    ↓
Utilities.translate("hello", target_lang="hindi")
    → Uses MyMemory free translation API
    → Returns: "Namaste"
```

## 24.2 Briefing Engine (`core/briefing.py`)

Generates personalized daily briefings — like a personal news anchor for you.

### What a Daily Briefing Includes:
```
[Greeting] "Good morning, Anuj!"
[Date]     "Today is Wednesday, September 24."
[Reminders] "You have 2 active reminders:
             - Call mom at 6 PM
             - Gym at 7:30 AM"
[Weather]  "In Jaipur: 28°C, clear skies. Great day to go out!"
[News]     "Top story: [headline]"
[Closing]  "Have a great day! Let me know if you need anything."
```

### How to Trigger:
- "Jarvis, good morning" → full briefing
- "Jarvis, give me a briefing" → full briefing
- Automatic on first WebSocket connection if `daily_briefing_on_start = True`

### Personalization via Memory:
- Greeting uses your name from memory: `memory.get_memory("user_name")`
- Weather uses your city from memory: `memory.get_memory("city")`
- Time-aware greeting: "Good morning", "Good afternoon", "Good evening", "Hey" (late night)

## 24.3 Screen Vision Reader (`skills/skill_vision_reader.py`)

One of the most impressive features — JARVIS can literally **read and understand what is on your screen**.

```
You: "Jarvis, what does my screen say?"
   OR "Jarvis, read the error on my screen"
   OR "Jarvis, describe what I'm looking at"
    ↓
Brain: {intent: "read_screen" or "screen_analysis"}
    ↓
skill_vision_reader handles:
    1. pyautogui.screenshot() → captures full screen
    2. Saves as temp file
    3. Encodes image as base64
    4. Sends to OpenRouter Vision API (Gemini/LLaMA Vision)
    5. Prompt: "Describe what you see in this screenshot. What is happening?"
    6. Vision AI returns text description
    7. JARVIS speaks the description
```

This means JARVIS can help you understand error messages, read website content aloud, describe images, answer questions about what you're working on — all without you having to type anything.

---

# 25. CURRENT PROJECT STATE — FULL STATUS (SEPTEMBER 2026)

## 25.1 What Is Working Perfectly Right Now

| System | Status | Notes |
|---|---|---|
| 3D Holographic UI (Three.js) | ✅ Full | Iron Man HUD, rotating rings, animated boot sequence |
| Voice Recognition | ✅ Full | Google STT (Whisper loads but CUDA not detected) |
| AI Brain (Dual API) | ✅ Full | OpenRouter → Groq → Keyword fallback chain |
| Virtual Mouse (Gestures) | ✅ Full | Palm move, fist click/drag, V-sign right-click, index scroll |
| Persistent Memory | ✅ Full | SQLite, survives sessions, last 25 conversations in context |
| Reminders | ✅ Full | Set, auto-alert in background, mark done |
| Timers | ✅ Full | Countdown with voice alert |
| Notes | ✅ Full | Save, read, list, delete |
| PC App Control | ✅ Full | Open Chrome, Notepad, VS Code, Spotify, etc. |
| File & Folder Search | ✅ Full | Searches both files AND directories across drives |
| Volume Control | ✅ Full | Up, down, mute via voice |
| Screenshots | ✅ Full | Full-screen capture, saved with timestamp |
| Web Search | ✅ Full | Google + YouTube search |
| Screen Reading / Vision | ✅ Full | Screenshot → Gemini Vision AI reads aloud |
| Weather | ✅ Full | Requires WEATHER_API_KEY in .env |
| Calculator | ✅ Full | Natural language math, offline |
| Dictionary | ✅ Full | Free DictionaryAPI.dev |
| News Headlines | ✅ Full | GNews API |
| Daily Briefing | ✅ Full | Personalized by name + city from memory |
| Clipboard Operations | ✅ Full | Read/copy/paste via voice |
| System Info (CPU/RAM) | ✅ Full | psutil stats |
| Android Phone Control | ✅ Working | Needs ADB + phone in Developer Mode |
| PDF Summarizer | ✅ Working | Needs PDF file path |
| WiZ Smart Lights | ✅ Working | Needs WiZ bulbs on same Wi-Fi |
| LangGraph Agentic Planning | ✅ Full | Multi-step goal decomposition, missing-info gating, confirmation flow |
| Playwright Web Research | ✅ Full | Headless Chromium web scraping, search summarization |
| Windows UI Automation (UIA) | ✅ Full | Resolution-independent clicking by name, field typing, window reading |
| Automated Test Suite | ✅ Full | 265/265 tests passing across unit, skill, integration, server suites |
| Unified Master Dependencies | ✅ Full | Single consolidated requirements.txt with .env.example template |

## 25.2 Known Issues / Pending

| Issue | Root Cause | Fix |
|---|---|---|
| Whisper runs on Google STT | CUDA not initialized on RTX 2050 | Install CUDA Toolkit OR change to `device="cpu"` in voice.py |
| Phone control needs ADB setup | No Android phones connected during testing | Run `adb connect IP:PORT` for each phone |
| Weather needs API key | WEATHER_API_KEY not in .env | Get free key from openweathermap.org |

## 25.3 Hardware Profile (Developer's Machine)

```
Processor  : 11th Gen Intel Core i5
RAM        : 16GB DDR4
GPU        : NVIDIA RTX 2050 (4GB VRAM)
OS         : Windows 11
Resolution : 1920×1080 (auto-detected by gesture engine via ctypes)
Python     : 3.13
```

## 25.4 The Gesture Engine Technical Upgrade History

The gesture engine went through two major rewrites:

**Version 1 (Original):**
- Used legacy `mp.solutions.hands` API
- V-sign (index+middle) = move, pinch = click
- Jitter issues with fingertip tracking
- Click instability (cursor moved on click)

**Version 2 (Current):**
- Upgraded to MediaPipe Tasks API (`vision.HandLandmarker`)
- Added `OneEuroFilter` for adaptive smoothing
- Added `_frame_sending` / `_skel_sending` backpressure flags
- Switched to Option 2 scheme (Palm/Fist/V-Sign/Index)
- Palm CENTER tracking (landmark[9]) instead of fingertip
- Position snap-lock on first fist frame
- Drag mode after 300ms hold
- Enlarged cursor zone (0.18–0.82 vs 0.20–0.80)

## 25.5 How to Explain This Project (Short Version)

**To a non-technical person:**
> "It's a real-life JARVIS from Iron Man. I speak to it, wave my hand in front of the camera to control my mouse, and it controls my phone, computer, plays music, checks the weather, sets reminders, and reads my screen. It understands natural language and remembers me across sessions."

**To a mentor/professor:**
> "Leo is a multi-modal AI assistant built on a FastAPI backend with a Three.js 3D frontend. It uses a dual-fallback LLM chain (OpenRouter primary, Groq secondary) for intent classification, MediaPipe Tasks API for real-time hand gesture detection with a 1-Euro filter for cursor smoothing, SQLite for persistent memory and reminders, and a skills-based plugin architecture for extensibility. The system handles voice input via faster-whisper with Google STT fallback."

**In a problem-solution format:**
> **Problem**: Controlling multiple devices (phone, PC, browser) requires switching between many apps and interfaces, wasting time and breaking flow.
> **Solution**: Leo — a unified AI assistant that accepts natural language voice commands and hand gestures, intelligently routes them to the right device or service, and provides a real-time 3D visual interface showing everything happening at once.
> **What it does**: Controls your PC and Android phones by voice, uses your webcam as a gesture-based mouse, remembers your preferences, manages your reminders and notes, checks weather, answers questions, reads your screen — all hands-free, all in real-time.

---

# 26. LANGGRAPH AGENTIC PLANNING ENGINE — AUTONOMOUS MULTI-STEP REASONING

## 26.1 Why Standard Function Calling Was Not Enough

Traditional voice assistants and single-turn LLMs operate on a simple **one-shot mapping**:
```
User speaks → LLM picks 1 function → Function executes → Output spoken
```
This breaks down immediately when a user asks for something complex like:
> *"Jarvis, research the top 3 open-source vector databases, create a markdown summary of their pros and cons, and save it to my Documents folder."*

A single function cannot perform this. It requires **multi-step reasoning, dynamic tool selection, observation, error handling, and iterative progress tracking**.

To solve this, JARVIS integrates a **LangGraph-based Agentic Planning Engine** (`core/agent_executor.py`).

## 26.2 The Agentic State Graph Architecture

The agent operates as a **cyclic directed state graph** where state is explicitly modeled as a TypedDict:

```
                  ┌──────────────────────┐
                  │     USER GOAL        │
                  └──────────┬───────────┘
                             │
                             ▼
                  ┌──────────────────────┐
                  │    ANALYZE GOAL      │
                  └──────────┬───────────┘
                             │
            ┌────────────────┴────────────────┐
            ▼                                 ▼
   [Missing Information?]             [Irreversible Action?]
            │                                 │
            ▼                                 ▼
┌────────────────────────┐       ┌────────────────────────┐
│ CLARIFY MISSING INFO   │       │  REQUEST CONFIRMATION  │
│ (Ask user via voice)   │       │  (Wait for approval)   │
└────────────────────────┘       └────────────────────────┘
            │                                 │
            └────────────────┬────────────────┘
                             │ (Context resolved)
                             ▼
                  ┌──────────────────────┐
                  │     EXECUTE STEP     │◄─────────┐
                  └──────────┬───────────┘          │
                             │                      │
                             ▼                      │ (More steps)
                  ┌──────────────────────┐          │
                  │   REFLECT & REPLAN   ├──────────┘
                  └──────────┬───────────┘
                             │ (Goal achieved OR tool failed)
                             ▼
                  ┌──────────────────────┐
                  │    FINAL HANDOFF     │
                  └──────────────────────┘
```

### Key Graph States (`AgentState`):
- `goal`: The original user prompt.
- `plan`: An ordered list of discrete executable sub-tasks.
- `current_step_idx`: Pointer to the active task.
- `step_results`: History of observations from completed steps.
- `missing_info`: Parameters needed from user before execution can begin.
- `is_confirmed`: Safety flag indicating whether an irreversible operation is authorized.
- `handoff_reason`: Clear explanation delivered if the agent completes successfully or yields to the user.

## 26.3 Safety & Confirmation Gates

JARVIS classifies operations into **Safe** vs **Irreversible Actions**:
- **Safe**: Web search, opening apps, taking screenshots, reading clipboard, math, system info.
- **Irreversible (`IRREVERSIBLE_ACTIONS`)**: Deleting files, formatting drives, sending emails, terminating active processes, modifying system registry.

When an irreversible action is detected, the agent enters the `confirming` state, halts execution, and broadcasts a high-priority confirmation prompt to both the voice engine and the 3D HUD. It will NOT proceed until explicit user confirmation is given.

---

# 27. PLAYWRIGHT BROWSER AUTOMATION & WEB RESEARCH ENGINE

## 27.1 Architecture (`core/browser_controller.py`)

JARVIS uses **Playwright** controlling headless Chromium for automated research:
- **Asynchronous Execution**: Fully native to Python `asyncio`, never blocking the FastAPI server or audio threads.
- **Headless Sandboxing**: Runs silently in the background without stealing user window focus.
- **Text & Content Extraction**: Strips HTML tags, navigation bars, cookie banners, and scripts, distilling clean text for LLM consumption.

```
User: "Research latest news about DeepSeek V3"
                 ↓
PCController.browser_research()
                 ↓
Playwright navigates to Google Search
                 ↓
Extracts top organic URLs
                 ↓
Navigates to each page asynchronously (max 3 concurrent tabs)
                 ↓
Page readability parsing (limits to 3,000 characters per page)
                 ↓
Synthesized research summary delivered to LangGraph Agent
```

---

# 28. WINDOWS UI AUTOMATION (UIA) — RESOLUTION-INDEPENDENT CONTROL

## 28.1 The Problem with Coordinate-Based Automation

Basic automation tools like `pyautogui` rely on hardcoded pixel coordinates (`x=500, y=300`) or image matching. This breaks if:
- Screen resolution changes (1080p vs 4K).
- Windows are resized or moved.
- Display scaling is set to 125% or 150%.
- App theme changes (Dark Mode vs Light Mode breaks image matching).

## 28.2 The Solution: Windows Accessibility Tree (`core/uia_controller.py`)

Windows has a built-in accessibility framework called **UI Automation (UIA)**. Every native window exposes an element hierarchy:
```
Window: "Notepad"
  ├── TitleBar
  ├── EditArea: "Text Editor" (AutomationId: "15")
  └── MenuBar
        ├── MenuItem: "File"
        └── MenuItem: "Save"
```
JARVIS leverages `uiautomation` to interact directly with these semantic controls:
- `click_button(window_title, button_name)`: Finds the exact button by its programmatic name and sends a native `InvokePattern` click event.
- `type_into_field(window_title, field_hint, text)`: Sets value directly into the target input box without moving the mouse.
- `get_window_text(window_title)`: Reads all visible text inside an active app window without taking a screenshot.

---

# 29. COMPLETE AUTOMATED TEST SUITE ARCHITECTURE — 265 TESTS

Testing a multimodal AI assistant is notoriously difficult because standard unit tests fail when real hardware (microphone, camera, physical phones, GPU Whisper models, external APIs) is missing.

JARVIS implements an **enterprise-grade automated test suite** with **265 tests across 4 dedicated test suites**, achieving a **100% pass rate** in under 60 seconds with **zero hardware dependencies**.

## 29.1 Test Suite Breakdown

```
tests/
├── test_jarvis.py          → 163 Tests (Unit Auto-Discovery & Module Inspection)
├── test_skills.py          →  43 Tests (Dynamic Plugin Discovery & Contract Verification)
├── test_integration.py     →  34 Tests (End-to-End Pipeline Chain across 20 Voice Commands)
├── test_server.py          →  25 Tests (FastAPI HTTP Endpoints & Real-time WebSockets)
└── Total                   → 265 Tests (100% Passing)
```

### 1. `tests/test_jarvis.py` (163 Tests)
Uses Python's `inspect` module to dynamically discover and test every public method across all `core/` modules. It tests edge cases, default parameters, and boundary conditions without hardcoded brittle test lists.

### 2. `tests/test_skills.py` (43 Tests)
Validates the plugin architecture:
- Auto-discovers every skill subclassing `BaseSkill`.
- Asserts that every skill declares `name`, `intents`, and an async `execute()` method.
- Verifies constructor dependency injection with mock providers.

### 3. `tests/test_integration.py` (34 Tests)
Validates the complete end-to-end chain:
$$\text{Raw Text Input} \longrightarrow \text{brain.process()} \longrightarrow \text{router.route()} \longrightarrow \text{skill.execute()} \longrightarrow \text{Result Dict}$$
- **20 Exact Voice Commands Tested**: Unlocking phones, opening apps, taking screenshots, math calculations, weather queries, timer/reminder scheduling, news retrieval, volume adjustment, and file organization.
- **Consistency Verification**: Parses the system prompt in `core/brain.py` and verifies every single intent has an active handler in `CommandRouter` or `SkillManager` (0 unhandled fall-through intents).
- **Memory Pipeline Integration**: Validates SQLite fact extraction, multi-turn history recording, and cross-command context injection.
- **Agentic Pipeline Integration**: Validates multi-step goal execution, missing-info clarification, confirmation gating, and graceful handoffs.
- **Error Recovery (Self-Healing)**: Tests graceful fallbacks when Groq API raises exceptions, skills throw errors, database files are locked, or ADB binaries are missing.

### 4. `tests/test_server.py` (25 Tests)
Uses `fastapi.testclient.TestClient` and `websockets` async clients:
- HTTP 200, HTML serving, CSS static file access, 404 handling.
- Real-time WebSocket connection lifecycle, initial synchronization payloads (`system_status`, `device_status`, `history_sync`).
- Bi-directional event processing (`toggle_voice`, `device_clicked`, `toggle_camera`, `update_wake_word`).
- Multi-client broadcasting and graceful cleanup on abrupt client disconnections.

## 29.2 Hardware Boundary Mocking Strategy

The test suite achieves 100% reliability through strict boundary mocking:
- **Subprocess Boundary**: ADB commands and shell processes mocked via `unittest.mock.patch("subprocess.run")`.
- **GUI Boundary**: PyAutoGUI desktop interactions intercepted with virtual screen mocks.
- **Network Boundary**: External Groq/OpenRouter HTTP calls and weather endpoints mocked with deterministic offline JSON generators.
- **Database Boundary**: Isolated temporary SQLite databases (`tempfile.NamedTemporaryFile`) created and cleaned up per test fixture.

---

# 30. PRODUCTION READINESS, SECURITY & GIT REPOSITORY STRUCTURE

## 30.1 Master Unified Dependencies (`requirements.txt`)

All dependencies across core services, agentic planning, browser research, vision, and testing have been consolidated into a clean, categorized manifest:

```text
# --- Core Server & Real-time Communication ---
fastapi, uvicorn[standard], websockets, python-dotenv, requests, httpx

# --- AI Brain, Multi-Model Routing & Agentic Planning ---
groq, langchain, langgraph, langchain-groq, langchain-core

# --- Voice Engine (Speech-to-Text & Neural Text-to-Speech) ---
SpeechRecognition, pyttsx3, pyaudio, faster-whisper, edge-tts

# --- Vision & Gesture Tracking ---
opencv-python, mediapipe, Pillow, pytesseract

# --- PC Control & Automation ---
pyautogui, psutil, pyperclip, PyPDF2, uiautomation, playwright

# --- Testing & Quality Assurance ---
pytest, pytest-asyncio, pytest-cov, pytest-html
```

## 30.2 Secret Management & `.gitignore` Architecture

To prevent credential leaks and repository bloat, JARVIS enforces strict Git tracking boundaries:

- **`.env.example`**: Committed publicly/privately as a safe template with placeholder keys.
- **`.env`**: Strictly ignored by Git. Contains real production keys (`GROQ_API_KEY`, `OPENROUTER_API_KEY`, `WEATHER_API_KEY`).
- **Ignored Runtime Artifacts**:
  - `memory.db`, `reminders.db` (Personal SQLite user data).
  - `screenshots/` (PC automation screenshots).
  - `.pytest_cache/`, `.coverage`, `tests/full_test_report.txt`, `tests/integration_report.txt` (Generated test artifacts).
  - `__pycache__/` (Python bytecode).

---

# 31. NATIVE CHROME GMAIL MULTI-PROFILE EMAIL AUTOMATION

## 31.1 The Challenge: Zero-Setup Email Automation Without Password Fatigue

Traditional email automation frameworks force users to generate Google Workspace App Passwords, configure insecure IMAP/SMTP ports in plaintext `.env` files, or navigate Google Cloud OAuth2 consent screens that expire after 7 days in testing mode.

JARVIS eliminates this entire barrier by operating directly through the user's **already-authenticated Google Chrome browser profiles**.

When an owner maintains 8–10 distinct Google accounts (such as a personal email, academic institutional email `@jecrcu.edu.in`, hackathon alias, and client profiles), JARVIS dynamically detects all active Chrome profile folders and launches Gmail's native compose window pre-filled with recipient, AI-drafted subject, and structured body content.

```
USER VOICE COMMAND
"Jarvis, send an email to Poorvi regarding the presentation"
                      │
                      ▼
            AI BRAIN / KEYWORD GATE
  - Intent: send_email
  - Recipient: "Poorvi" (checks MemoryEngine -> poorvi0606@gmail.com)
  - Topic: "presentation"
  - Profile: default / personal (or "college" if requested)
                      │
                      ▼
          CHROME PROFILE DETECTOR
  - Reads %LOCALAPPDATA%\Google\Chrome\User Data\Local State
  - Resolves folder: "Default", "Profile 7" (jecrcu), "Profile 6", etc.
                      │
                      ▼
         CHROME GMAIL DIRECT COMPOSE
  - Launches: chrome.exe --profile-directory="<folder>" "https://mail.google.com/mail/?view=cm&fs=1&to=...&su=...&body=..."
  - Native Gmail Contact Autocomplete active
  - Draft visually rendered on screen for user inspection
                      │
                      ▼
            SAFETY CONFIRMATION GATE
  - Spoken prompt: "Drafted email on screen. Say 'Send it' to dispatch."
  - User speaks: "Send it" / "Send"
  - JARVIS focuses Chrome & fires native shortcut: Ctrl + Enter
  - Email dispatched instantly!
```

---

## 31.2 Dynamic Chrome Profile Discovery (`Local State`)

Google Chrome persists user profile metadata on Windows at:
`%LOCALAPPDATA%\Google\Chrome\User Data\Local State` (JSON format).

Inside `profile.info_cache`, each profile directory (`Default`, `Profile 1`, `Profile 7`, etc.) maintains:
- `name`: Display name (e.g. `"Anuj Modani"`, `"jecrcu.edu.in - ANUJ MODANI"`, `"Hackathon"`)
- `gaia_name`: Google Account full name
- `user_name`: Authenticated Google account email (e.g. `"anuj.23bcon1747@jecrcu.edu.in"`)

JARVIS's `get_chrome_profiles()` parses this file dynamically without restarting Chrome.
`find_chrome_profile(query)` provides fuzzy matching across spoken synonyms:
- `"college"`, `"jecrc"`, `"university"` ──► selects the JECRC academic profile (`Profile 7`)
- `"personal"`, `"primary"`, `"anuj"` ──► selects the primary personal account (`Default` / `Profile 9`)
- `"hackathon"` ──► selects the Hackathon team profile (`Profile 6`)

---

## 31.3 Direct Web Compose Scheme & Contact Autocomplete

Instead of navigating the heavy Gmail inbox DOM and waiting for full client-side SPA rendering, JARVIS invokes the dedicated Gmail standalone compose endpoint:

```
https://mail.google.com/mail/?view=cm&fs=1&to={to}&su={su}&body={body}
```

- `view=cm`: Triggers direct Compose Mode.
- `fs=1`: Maximizes/formats the compose canvas cleanly.
- `to={to}`: Pre-populates the recipient field. If the user mentions a contact name like `"Poorvi"` without a domain, Gmail's native autocomplete mechanism immediately highlights the matching contact card (`poorvi0606@gmail.com`).
- `su={su}`: Sets the AI-synthesized subject line.
- `body={body}`: Inserts a polite, professionally structured draft.

---

## 31.4 The Two-Tier Confirmation Safety Flow

Email dispatch is an **irreversible real-world action**. To ensure total reliability and zero accidental sends:

1. **Visual Drafting on Screen**: JARVIS opens the compose window in the target Chrome profile so the user can visually review every word, recipient, and attachment.
2. **Explicit Voice Confirmation**: JARVIS stays in standby. When the user confirms with:
   - *"Jarvis, send it"*
   - *"Send"*
   - *"Confirm send"*
   JARVIS brings Google Chrome to the foreground via `focus_app("Chrome")` and transmits the universal Gmail dispatch shortcut: **`Ctrl + Enter`**.

---

## 31.5 Dual-Path Architecture: Agentic & Plugin Execution

The email system is designed with dual-redundancy:
1. **Autonomous LangGraph Agent (`JarvisAgentExecutor`)**:
   - Registered tools: `compose_gmail` and `send_active_gmail`.
   - `send_active_gmail` is registered in `IRREVERSIBLE_ACTIONS`, requiring state-graph confirmation before triggering.
2. **Modular Skill (`EmailSkill`)**:
   - Auto-discovered plugin in `skills/skill_email.py`.
   - Direct execution via `CommandRouter` for sub-second, direct voice handling even if LangGraph is disabled or offline.
   - Fallback keyword parsing in `core/brain.py` guarantees 100% operation even under API rate limits or network drops.

---

*JARVIS Master Knowledge Document — Updated September 2026.*
*31 complete sections covering the entire architecture — from low-level WebGL 3D rendering to MediaPipe 1-Euro gesture smoothing, from dual-LLM fallback routing to LangGraph agentic graphs, Windows UI automation, multi-profile Chrome Gmail automation, and the 271-test automated verification suite.*
*Maintained as a living engineering document.*
