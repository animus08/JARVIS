# JARVIS AI System

Just A Rather Very Intelligent System — Iron Man-style AI assistant with a 3D holographic UI, real-time hand gesture tracking, STT/TTS voice integration, Groq LLM brain, Android phone ADB control, and local PC automation.

---

## Quick Start
1. Clone/download the project
2. Install dependencies: `pip install -r requirements.txt`
3. Get a free Groq API key from [https://console.groq.com](https://console.groq.com)
4. Create `.env` file: `GROQ_API_KEY=your_key_here`
5. (Optional) Connect Android phones via wireless ADB
6. Run: `python jarvis.py`

---

## Voice Commands
- *"Jarvis, unlock phone 1"*
- *"Jarvis, unlock all phones"*
- *"Jarvis, open YouTube on phone 2"*
- *"Jarvis, open Chrome on my laptop"*
- *"Jarvis, search for lo-fi music"*
- *"Jarvis, take a screenshot"*
- *"Jarvis, increase the volume"*
- *"Jarvis, what time is it?"*

---

## Hand Gestures
- **Open Palm** → Expand device panels
- **Fist** → Collapse panels
- **Pinch** → Select node
- **Point Index** → Air-drag 3D camera rotation

---

## Wireless ADB Setup
1. Enable **Developer Options** on your Android phone
2. Enable **Wireless Debugging**
3. Run: `adb connect <phone-ip>:<port>`
4. Update `config/devices.json` with your phone's `IP:PORT` as `adb_serial`

---

## File Structure
```
Jarvis/
├── jarvis.py
├── requirements.txt
├── README.md
├── .env
├── config/
│   └── devices.json
├── core/
│   ├── brain.py
│   ├── voice.py
│   ├── gesture.py
│   ├── router.py
│   ├── device_registry.py
│   ├── phone_control.py
│   └── pc_control.py
├── server/
│   ├── app.py
│   └── websocket_manager.py
├── ui/
│   ├── index.html
│   └── style.css
└── screenshots/
```
