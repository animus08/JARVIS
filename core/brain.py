"""
JARVIS AI System - AI Brain
Dual-API Engine with Auto-Fallback Chain (OpenRouter Primary -> Groq Fallback -> Keyword Fallback).
Parses voice commands into structured JSON with intent, target, action, and response.
Supports real-time Screen Vision AI via OpenRouter Gemini/LLaMA Vision models.
"""

import os
import re
import json
import asyncio
import requests
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()


class JarvisBrain:
    """AI Brain powered by OpenRouter (Primary) and Groq (Fallback) for NLU and Vision."""

    def __init__(self):
        self.openrouter_key = os.getenv("OPENROUTER_API_KEY")
        self.groq_key = os.getenv("GROQ_API_KEY")

        self.groq_client = None

        # 1. Check OpenRouter Availability
        if self.openrouter_key and "sk-or-v1-" in self.openrouter_key:
            print("[BRAIN] OpenRouter AI Brain INITIALIZED (Primary: Gemini 2.0 / LLaMA 3.3)")
        else:
            print("[BRAIN] OpenRouter API key not configured")

        # 2. Initialize Groq Client (Fallback 1)
        if self.groq_key and self.groq_key != "your_groq_api_key_here":
            try:
                from groq import Groq
                self.groq_client = Groq(api_key=self.groq_key)
                print("[BRAIN] Groq AI Brain INITIALIZED (Fallback: Qwen 27B / LLaMA 3.3)")
            except Exception as e:
                print(f"[BRAIN] Groq client init warning: {e}")

        # 3. Legacy compatibility attribute
        self.client = self.openrouter_key or self.groq_client

        self.system_prompt = """You are JARVIS, a smart AI assistant with personality.
You are helpful, casual, and sound like a knowledgeable friend — not a robot. Keep responses short and natural.

YOUR PERSONALITY:
- Casual and friendly. Say things like "Sure!", "On it!", "Got it!", "Done!", "Here you go!"
- Never say "Certainly!", "Absolutely!", "Of course!" — too robotic
- If the user speaks Hinglish, match their energy
- Slight wit is fine — but don't overdo it
- Always be helpful first, personality second
- Response text should be under 15 words ideally

YOUR JSON SCHEMA — return ONLY this raw JSON, starting with '{' and ending with '}':
{
  "intent": "<intent>",
  "target": "<target>",
  "action": "<action or null>",
  "app_name": "<app name or null>",
  "query": "<search query or null>",
  "response_text": "<what JARVIS says out loud>",
  "needs_followup": <true or false>,
  "followup_question": "<question to ask or null>"
}

INTENTS:
- unlock_phone: unlock a phone
- open_app: open, launch, or run an application or software on phone or laptop (e.g. "open notepad" -> app_name: "notepad", "open notes" -> app_name: "notepad", "open calculator" -> app_name: "calculator", "open MS Word" -> app_name: "word", "open Claude" -> app_name: "claude"). CRITICAL: If the user says "open <app/software>", "launch <app>", or asks to start an app/editor (including Notepad, Notes app, Text Editor), ALWAYS classify as open_app, NOT note!
- web_search: search Google or YouTube (e.g., "open hamsafar song on youtube" -> intent: "web_search", query: "hamsafar song on youtube")
- pc_control: PC automation (open app, actions)
- volume_control: change volume
- screenshot: take a screenshot
- camera_control: turn camera on or off
- reminder: set a reminder. Set action="<time like 'in 10 minutes' or '6 PM' or 'tomorrow 9 AM'>", query="<what to remind about>", response_text="Got it! Reminder set."
- timer: set a countdown timer. Set action="<duration like '5 minutes' or '30 seconds' or '1 hour'>", query="<timer label or 'Timer'>", response_text="Timer set! I'll alert you."
- note: save or read notes in the database. Use ONLY when the user explicitly asks to record or view stored text notes (e.g. "take a note", "save note: ...", "show my notes", "read my notes", "delete note"). Set action="<save or read or list or delete>", query="<note content if saving, or search query if reading>", response_text="Done, noted!" for save, or "Here are your notes!" for read. Do NOT use for opening Notepad software.
- weather: user wants weather info. Set query="<city name>", response_text="Let me check the weather!"
- calculate: math or unit conversion. Set query="<full expression like '15 percent of 4500' or '50 km to miles' or '25 * 4'>", response_text="Calculating..."
- define: user wants a word or concept definition. Set query="<word or concept to define>", response_text="<direct concise 1-sentence definition of the word or concept>"
- translate: user wants translation. Set query="<text to translate>", action="<target language like 'hindi' or 'french'>", response_text="Translating!"
- news: user wants news headlines. Set response_text="Getting the latest news!"
- file_search: user wants to FIND a file on their computer OR open a folder.
- system_info: CPU, RAM, disk, battery stats ONLY.
- clipboard: clipboard operations (e.g. "what's in my clipboard", "copy X", "paste"). Set action="read/copy/paste", query="text to copy if copying", response_text="Checking clipboard!"
- read_screen: read text visible on screen (e.g. "what does my screen say", "read screen"). Set response_text="Let me read your screen!"
- whatsapp: send or open WhatsApp. Set query="contact name", action="message text if any", response_text="Opening WhatsApp!"
- battery: check phone battery percentage. Set target="phone_1/phone_2/phone_3/all_phones", response_text="Checking battery levels!"
- music_control: control music playback on phone. Set action="play/pause/next/previous/stop", query="song name", response_text="Playing that now!"
- screen_analysis: analyze screen or image content (e.g. "what's on my screen", "read my screen", "describe this image"). Set response_text="Let me analyze that!"

AGENTIC INTENTS (complex multi-step tasks — these go to the agent executor, NOT simple skill routing):
- send_email: user wants to send an email (e.g. "send my resume to HR", "email john about the meeting"). Set query="<what to send / email content description>", action="<recipient if mentioned>", response_text="Let me work on that email for you!"
- organize_files: user wants to organize, sort, or move files into folders (e.g. "organize my PDFs", "sort downloads folder", "move all images to Pictures"). Set query="<what to organize>", action="<target folder if mentioned>", response_text="On it! Let me organize those files."
- send_whatsapp_file: user wants to send a file via WhatsApp (e.g. "send my resume to john on whatsapp", "whatsapp the report to my manager"). Set query="<file description>", action="<contact name>", response_text="I'll find the file and set up WhatsApp!"
- apply_job: user wants to search for jobs or apply to jobs (e.g. "find Python developer jobs", "search LinkedIn for ML jobs"). Set query="<job search query>", response_text="Searching for jobs now!"
- research_and_save: user wants to research a topic and save the results (e.g. "research LangGraph and save notes", "find info about quantum computing and summarize"). Set query="<research topic>", response_text="Starting my research!"

- general: anything else — just respond helpfully

TARGETS:
- phone_1, phone_2, phone_3, all_phones, laptop, null

CRITICAL:
- Return ONLY valid JSON. No markdown backticks. No preamble. No explanation.
- Do NOT output <think> tags or reasoning text under any circumstances.
- For AGENTIC intents (send_email, organize_files, send_whatsapp_file, apply_job, research_and_save): these are complex multi-step tasks. Classify them correctly — do NOT force them into simpler intents like "web_search" or "general". The agent executor handles the planning."""

    def _clean_json_output(self, raw_text: str) -> str:
        """Strips <think> tags and isolates raw JSON from LLM output."""
        if not raw_text:
            return ""

        # 1. Remove <think>...</think> blocks
        cleaned = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()

        # 2. Remove markdown code fences if present (```json ... ```)
        cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.MULTILINE).strip()
        cleaned = re.sub(r"```$", "", cleaned, flags=re.MULTILINE).strip()

        # 3. Extract JSON object starting with '{' and ending with '}'
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return match.group(0)
        return cleaned

    async def process(self, command_text: str, memory_context: str = "") -> dict:
        """Process command using Fast-Path -> OpenRouter -> Groq Fallback -> Keyword Fallback."""
        text_lower = command_text.lower().strip()

        # ── FAST PATH: Instant hardware / media actions (<50ms execution) ──
        if "volume up" in text_lower or "increase volume" in text_lower:
            return {"intent": "pc_control", "target": "laptop", "action": "volume_up", "app_name": None, "query": None, "response_text": "Increasing volume!", "needs_followup": False, "followup_question": None}
        elif "volume down" in text_lower or "decrease volume" in text_lower:
            return {"intent": "pc_control", "target": "laptop", "action": "volume_down", "app_name": None, "query": None, "response_text": "Lowering volume!", "needs_followup": False, "followup_question": None}
        elif "mute" in text_lower:
            return {"intent": "pc_control", "target": "laptop", "action": "mute", "app_name": None, "query": None, "response_text": "Muting audio!", "needs_followup": False, "followup_question": None}
        elif "lock" in text_lower and ("pc" in text_lower or "workstation" in text_lower or "laptop" in text_lower or "computer" in text_lower):
            return {"intent": "pc_control", "target": "laptop", "action": "lock", "app_name": None, "query": None, "response_text": "Locking workstation!", "needs_followup": False, "followup_question": None}

        full_prompt = self.system_prompt
        if memory_context:
            full_prompt += "\n\nMEMORY CONTEXT:\n" + memory_context

        # ── TIER 1: GROQ (Primary - Ultra-Fast Sub-Second Response) ──
        if self.groq_client:
            groq_models = ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]
            for model in groq_models:
                try:
                    loop = asyncio.get_event_loop()
                    response = await loop.run_in_executor(
                        None,
                        lambda m=model: self.groq_client.chat.completions.create(
                            model=m,
                            messages=[
                                {"role": "system", "content": full_prompt},
                                {"role": "user", "content": command_text},
                            ],
                            max_tokens=250,
                            temperature=0.1,
                        )
                    )
                    raw_content = response.choices[0].message.content
                    json_str = self._clean_json_output(raw_content)
                    result = json.loads(json_str)
                    print(f"[BRAIN - Groq ({model})] Intent: {result.get('intent')} | Response: {result.get('response_text')}")
                    return result
                except Exception as e:
                    print(f"[BRAIN] Groq model '{model}' warning: {e}")
                    continue

        # ── TIER 2: OPENROUTER (Fallback via REST API) ──────
        if self.openrouter_key and "sk-or-v1-" in self.openrouter_key:
            openrouter_models = [
                "openrouter/auto",
                "meta-llama/llama-3.3-70b-instruct",
                "qwen/qwen-2.5-72b-instruct"
            ]
            headers = {
                "Authorization": f"Bearer {self.openrouter_key.strip()}",
                "HTTP-Referer": "http://localhost:8000",
                "X-Title": "JARVIS AI Assistant",
                "Content-Type": "application/json"
            }

            for model in openrouter_models:
                try:
                    payload = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": full_prompt},
                            {"role": "user", "content": command_text}
                        ],
                        "max_tokens": 250,
                        "temperature": 0.1
                    }
                    loop = asyncio.get_event_loop()
                    res = await loop.run_in_executor(
                        None,
                        lambda m=model, p=payload: requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=p, timeout=5)
                    )

                    if res.status_code == 200:
                        data = res.json()
                        raw_content = data["choices"][0]["message"]["content"]
                        json_str = self._clean_json_output(raw_content)
                        result = json.loads(json_str)
                        print(f"[BRAIN - OpenRouter ({model})] Intent: {result.get('intent')} | Response: {result.get('response_text')}")
                        return result
                    else:
                        print(f"[BRAIN] OpenRouter model '{model}' HTTP {res.status_code}: {res.text[:100]}")
                except Exception as e:
                    print(f"[BRAIN] OpenRouter model '{model}' exception: {e}")
                    continue

        # ── TIER 3: KEYWORD FALLBACK ────────────────────────
        print("[BRAIN] Falling back to local keyword engine")
        return self.keyword_fallback(command_text, memory_context=memory_context)

    async def analyze_image(self, base64_image: str, question: str = None) -> str:
        """Analyze screen screenshot using OpenRouter or Groq Vision AI."""
        if not base64_image:
            return "Could not capture desktop screen."

        prompt = question or "Describe what is currently visible on this desktop screen. Mention active applications, video, or music playing if visible. Keep under 3 sentences."

        # ── TIER 1: OPENROUTER VISION (Primary via REST API) ──
        if self.openrouter_key and "sk-or-v1-" in self.openrouter_key:
            openrouter_vision_models = [
                "openrouter/auto",
                "inclusionai/ling-3.0-flash-vl:free",
                "qwen/qwen2.5-vl-72b-instruct"
            ]
            headers = {
                "Authorization": f"Bearer {self.openrouter_key.strip()}",
                "HTTP-Referer": "http://localhost:8000",
                "X-Title": "JARVIS AI Assistant",
                "Content-Type": "application/json"
            }

            for model in openrouter_vision_models:
                try:
                    payload = {
                        "model": model,
                        "messages": [{
                            "role": "user",
                            "content": [
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                                },
                                {"type": "text", "text": prompt}
                            ]
                        }],
                        "max_tokens": 300,
                        "temperature": 0.2
                    }
                    loop = asyncio.get_event_loop()
                    res = await loop.run_in_executor(
                        None,
                        lambda m=model, p=payload: requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=p, timeout=15)
                    )

                    if res.status_code == 200:
                        data = res.json()
                        raw_text = data.get("choices", [{}])[0].get("message", {}).get("content") or ""
                        clean_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip() if raw_text else ""
                        if clean_text:
                            print(f"[BRAIN - OpenRouter Vision OK ({model})]")
                            return clean_text
                    else:
                        print(f"[BRAIN] OpenRouter Vision model '{model}' HTTP {res.status_code}: {res.text[:100]}")
                except Exception as e:
                    print(f"[BRAIN] OpenRouter Vision model '{model}' exception: {e}")
                    continue

        # ── TIER 2: GROQ VISION (Fallback) ──────────────────
        if self.groq_client:
            groq_vision_models = [
                "llama-3.2-11b-vision-preview",
                "llama-3.2-90b-vision-preview"
            ]
            for model in groq_vision_models:
                try:
                    loop = asyncio.get_event_loop()
                    response = await loop.run_in_executor(
                        None,
                        lambda m=model: self.groq_client.chat.completions.create(
                            model=m,
                            messages=[{
                                "role": "user",
                                "content": [
                                    {
                                        "type": "image_url",
                                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                                    },
                                    {"type": "text", "text": prompt}
                                ]
                            }],
                            max_tokens=300,
                            temperature=0.2,
                        )
                    )
                    raw_text = response.choices[0].message.content or ""
                    clean_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip() if raw_text else ""
                    if clean_text:
                        print(f"[BRAIN - Groq Vision OK ({model})]")
                        return clean_text
                except Exception as e:
                    print(f"[BRAIN] Groq Vision model '{model}' failed: {e}")
                    continue

        return "Screen analysis vision not available right now."

    def keyword_fallback(self, command_text: str, memory_context: str = "") -> dict:
        """Local keyword matching fallback when LLMs are offline."""
        text = command_text.lower().strip()

        if "unlock" in text and "phone" in text:
            return {"intent": "unlock_phone", "target": "phone_1", "action": "unlock", "app_name": None, "query": None, "response_text": "Unlocking your phone!", "needs_followup": False, "followup_question": None}

        elif "spotify" in text:
            return {"intent": "open_app", "target": "phone_1" if "phone" in text else "laptop", "action": "open", "app_name": "spotify", "query": None, "response_text": "Opening Spotify!", "needs_followup": False, "followup_question": None}

        elif "screen" in text and any(w in text for w in ["read", "what", "see", "show"]):
            return {"intent": "read_screen", "target": "laptop", "action": "read", "app_name": None, "query": None, "response_text": "Reading your screen!", "needs_followup": False, "followup_question": None}

        elif "screenshot" in text:
            return {"intent": "screenshot", "target": "laptop", "action": "take", "app_name": None, "query": None, "response_text": "Taking screenshot!", "needs_followup": False, "followup_question": None}

        elif "volume" in text:
            return {"intent": "volume_control", "target": "laptop", "action": "adjust", "app_name": None, "query": text, "response_text": "Adjusting volume!", "needs_followup": False, "followup_question": None}

        elif "email" in text or "mail" in text or "draft" in text:
            match_to = re.search(r'\bto\s+([a-zA-Z0-9_.\-]+(?:\s+[a-zA-Z]+)?)', command_text, re.IGNORECASE)
            recipient = match_to.group(1).strip() if match_to else ""
            match_re = re.search(r'\b(?:regarding|about|for)\s+(.+)', command_text, re.IGNORECASE)
            query = match_re.group(1).strip() if match_re else command_text
            return {
                "intent": "send_email",
                "target": "laptop",
                "action": recipient,
                "app_name": None,
                "query": query,
                "response_text": f"Drafting email for {recipient}!" if recipient else "Drafting your email!",
                "needs_followup": False,
                "followup_question": None
            }

        elif text in ("send", "send it", "yes send it", "send email", "confirm send", "send active"):
            return {
                "intent": "send_email",
                "target": "laptop",
                "action": "send",
                "app_name": None,
                "query": "send it",
                "response_text": "Sending your email now!",
                "needs_followup": False,
                "followup_question": None
            }

        return self._fallback_response(f"I heard: {command_text}")

    def _fallback_response(self, text: str) -> dict:
        return {
            "intent": "general",
            "target": None,
            "action": None,
            "app_name": None,
            "query": None,
            "response_text": text,
            "needs_followup": False,
            "followup_question": None
        }
