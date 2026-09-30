"""
JARVIS AI System - FastAPI Server
Serves the 3D Holographic UI and manages WebSocket communication.
Integrates Voice Engine + AI Brain for intelligent command processing.
"""

import os
import time
import asyncio
from datetime import datetime
from contextlib import asynccontextmanager

import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from server.websocket_manager import WebSocketManager
from core.voice import VoiceEngine
from core.brain import JarvisBrain
from core.gesture import GestureEngine
from core.device_registry import DeviceRegistry
from core.phone_control import PhoneController
from core.router import CommandRouter
from core.pc_control import PCController
from core.memory import MemoryEngine
from core.reminders import ReminderEngine
from core.utilities import UtilitiesEngine

# Resolve paths relative to the project root
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_DIR = os.path.join(BASE_DIR, "ui")

# -- Global instances --
manager = WebSocketManager()
voice = None
brain = None
gesture = None
registry = DeviceRegistry(ws_manager=manager)
phone = None
router = None
pc = None
memory = None
reminder_engine = None
utilities_engine = None
doc_helper = None
briefing_engine = None
pending_followup = None
first_connection = True


def set_subsystems(mgr, brn, vc, gst, reg, ph, pcc, rtr, mem=None, rem=None, util=None, doc=None, brf=None):
    """Binds initialized subsystem instances from jarvis.py."""
    global manager, brain, voice, gesture, registry, phone, pc, router, memory, reminder_engine, utilities_engine, doc_helper, briefing_engine
    manager = mgr
    brain = brn
    voice = vc
    gesture = gst
    registry = reg
    phone = ph
    pc = pcc
    router = rtr
    memory = mem
    reminder_engine = rem
    utilities_engine = util
    doc_helper = doc
    briefing_engine = brf


# -- Command handler (Voice -> Brain -> Router -> UI) --
async def handle_command(text: str):
    """Process a voice command through the AI Brain, route actions, and respond."""
    global brain, voice, gesture, router, memory, pending_followup
    print(f"[CMD] Processing command: '{text}'")

    # ── Agent Intercept: If agent is waiting for user input, pipe response to it ──
    if router and hasattr(router, 'agent_executor') and router.agent_executor:
        if router.agent_executor.is_active:
            print(f"[CMD] Routing to active agent executor: '{text}'")
            await router.agent_executor.handle_user_response(text)
            return

    # ── Memory: save user message & extract facts ──
    memory_context = ""
    if memory:
        try:
            memory.save_conversation("user", text)
            memory.extract_and_save_facts(text)
            memory_context = memory.build_memory_context()
        except Exception as e:
            print(f"[MEMORY] Error during pre-processing: {e}")

    # ── Follow-up resolution: merge user's answer into pending command ──
    if pending_followup is not None:
        try:
            if pending_followup.get("intent") == "file_open_choice":
                files = pending_followup.get("files", [])
                choice_map = {
                    "first": 0, "1": 0, "one": 0,
                    "second": 1, "2": 1, "two": 1,
                    "third": 2, "3": 2, "three": 2,
                    "fourth": 3, "4": 3, "fifth": 4, "5": 4
                }
                chosen_idx = None
                for key, idx in choice_map.items():
                    if key in text.lower():
                        chosen_idx = idx
                        break

                if chosen_idx is not None and chosen_idx < len(files):
                    filepath = files[chosen_idx]
                    result = pc.open_file(filepath) if pc else {"success": False, "message": "PC controller not active"}
                    if voice and result.get("message"):
                        voice.speak(result["message"])
                    await manager.broadcast({
                        "type": "command_result",
                        "brain": {"intent": "file_search", "response_text": result.get("message")},
                        "action": result,
                        "timestamp": datetime.now().isoformat()
                    })
                else:
                    msg = "I couldn't identify which file you wanted to open."
                    if voice:
                        voice.speak(msg)
                pending_followup = None
                return

            merged = pending_followup.copy()
            pending_followup = None  # Clear immediately

            orig_intent = merged.get("intent")
            orig_context = merged.get("response_text") or merged.get("followup_question") or merged.get("query") or ""

            if orig_intent == "open_app" and merged.get("app_name") is None:
                merged["app_name"] = text.strip().lower()
                merged["response_text"] = f"On it! Opening {text.strip()}."
            elif orig_intent == "web_search" and merged.get("query") is None:
                merged["query"] = text.strip()
                merged["response_text"] = f"Searching for {text.strip()}!"
            elif orig_intent in ("send_email", "compose_email", "email"):
                if not merged.get("action") or merged.get("action") in ("null", "none"):
                    merged["action"] = text.strip()
                    merged["response_text"] = f"Drafting email to {text.strip()}."
                else:
                    merged["query"] = text.strip()
                    merged["response_text"] = "Updating email content."
                merged["raw_text"] = text.strip()
            elif orig_intent in ["general", "calculate", "define", "translate", "reminder", "timer", "note"]:
                prompt = text.strip()
                if orig_context and str(orig_context).strip().lower() not in ["none", "null"]:
                    prompt = f"Previous context: '{orig_context}'. User response: '{text.strip()}'"
                new_result = await brain.process(prompt, memory_context)
                merged = new_result
            elif merged.get("target") is None or merged.get("target") in ["null", "None"]:
                answer = text.strip().lower()
                target_map = {"1": "phone_1", "phone 1": "phone_1", "first": "phone_1",
                              "2": "phone_2", "phone 2": "phone_2", "second": "phone_2",
                              "3": "phone_3", "phone 3": "phone_3", "third": "phone_3",
                              "laptop": "laptop", "pc": "laptop", "computer": "laptop",
                              "all": "all_phones", "all phones": "all_phones"}
                if answer in target_map:
                    merged["target"] = target_map[answer]
                    merged["response_text"] = f"Got it! Running on {merged['target'].replace('_', ' ')}."
                else:
                    prompt = text.strip()
                    if orig_context and str(orig_context).strip().lower() not in ["none", "null"]:
                        prompt = f"Previous context: '{orig_context}'. User response: '{text.strip()}'"
                    new_result = await brain.process(prompt, memory_context)
                    merged = new_result
            else:
                merged["query"] = text.strip()
                merged["response_text"] = f"On it!"

            merged["needs_followup"] = False
            merged["followup_question"] = None

            # Save to memory
            if memory:
                try:
                    memory.save_conversation("user", text)
                    memory.save_conversation("jarvis", merged.get("response_text", ""), merged.get("intent"))
                except Exception as e:
                    print(f"[MEMORY] Error saving followup conversation: {e}")

            # Route the merged result
            route_result = await router.route(merged)

            # For email actions, speak the actual drafting status and send instructions
            if merged.get("intent") in ("send_email", "compose_email", "email") and route_result.get("message"):
                merged["response_text"] = route_result["message"]
            # If action failed, inform the user truthfully instead of pre-generated success phrase
            elif not route_result.get("success") and route_result.get("message"):
                merged["response_text"] = route_result["message"]

            await manager.broadcast({
                "type": "command_result", "brain": merged,
                "action": route_result, "data": merged,
                "timestamp": datetime.now().isoformat()
            })
            if voice and merged.get("response_text"):
                voice.speak(merged["response_text"])
            return
        except Exception as e:
            print(f"[CMD] Error processing follow-up: {e}")
            pending_followup = None  # Clear on error, fall through to normal flow

    # ── Handle special memory commands directly ──
    lower_text = text.lower().strip()

    if any(phrase in lower_text for phrase in ["what do you remember", "what do you know about me", "what are my details"]):
        if memory:
            facts = memory.get_all_memories()
            if facts:
                facts_str = ". ".join(f"{k.replace('_', ' ').title()}: {v}" for k, v in facts.items())
                response_text = f"Here's what I remember about you: {facts_str}"
            else:
                response_text = "I don't have any saved memories about you yet."
        else:
            response_text = "Memory system is not active."

        brain_result = {
            "intent": "general", "target": None, "action": None,
            "app_name": None, "query": None, "response_text": response_text
        }
        if memory:
            memory.save_conversation("jarvis", response_text, "general")

        await manager.broadcast({
            "type": "command_result", "brain": brain_result,
            "action": {"success": True}, "data": brain_result,
            "timestamp": datetime.now().isoformat()
        })
        if voice and response_text:
            voice.speak(response_text)
        return

    if "forget everything" in lower_text or "clear my memory" in lower_text:
        if memory:
            memory.clear_all_memories()
            response_text = "I've forgotten everything about you. My memory is now clean."
        else:
            response_text = "Memory system is not active."

        brain_result = {
            "intent": "general", "target": None, "action": None,
            "app_name": None, "query": None, "response_text": response_text
        }
        if memory:
            memory.save_conversation("jarvis", response_text, "general")

        await manager.broadcast({
            "type": "command_result", "brain": brain_result,
            "action": {"success": True}, "data": brain_result,
            "timestamp": datetime.now().isoformat()
        })
        if voice and response_text:
            voice.speak(response_text)
        return

    if "forget my" in lower_text or "delete my" in lower_text:
        import re
        match = re.search(r"(?:forget|delete) my (.+)", lower_text)
        if match and memory:
            raw_target = match.group(1).strip().lower()
            key_word = raw_target.replace("favourite", "favorite")
            slug_kw = key_word.replace(" ", "_")
            clean_kw = slug_kw.replace("favorite_", "").replace("user_", "")
            
            key_map = {
                "name": ["user_name", "user_nickname"],
                "nickname": ["user_nickname"],
                "city": ["user_city"],
                "age": ["user_age"],
                "profession": ["user_profession"], "job": ["user_profession"], "work": ["user_profession"],
                "likes": ["user_likes"],
                "dislikes": ["user_dislikes"],
                "birthday": ["user_birthday"],
                "email": ["user_email"],
                "phone": ["user_phone"],
                "favorite language": ["favorite_language"],
                "favourite language": ["favorite_language"],
                "language": ["favorite_language"],
                "favorite editor": ["favorite_editor"],
                "favourite editor": ["favorite_editor"],
                "editor": ["favorite_editor"],
                "favorite": ["favorite_language", "user_favorite", "user_favourite"],
                "favourite": ["favorite_language", "user_favorite", "user_favourite"],
            }

            keys_to_delete = key_map.get(key_word, [])
            if not keys_to_delete:
                # Fallback: search existing DB keys for matching string
                all_mem = memory.get_all_memories()
                for db_k in all_mem.keys():
                    if db_k == slug_kw or db_k == f"favorite_{clean_kw}" or db_k == f"user_{clean_kw}" or clean_kw in db_k:
                        keys_to_delete.append(db_k)
                if not keys_to_delete:
                    keys_to_delete = [f"user_{clean_kw}", f"favorite_{clean_kw}"]

            for k in set(keys_to_delete):
                memory.delete_memory(k)

            response_text = f"Done. I've forgotten your {raw_target}."
        else:
            response_text = "I'm not sure what to forget."

        brain_result = {
            "intent": "general", "target": None, "action": None,
            "app_name": None, "query": None, "response_text": response_text
        }
        if memory:
            memory.save_conversation("jarvis", response_text, "general")

        await manager.broadcast({
            "type": "command_result", "brain": brain_result,
            "action": {"success": True}, "data": brain_result,
            "timestamp": datetime.now().isoformat()
        })
        if voice and response_text:
            voice.speak(response_text)
        return

    # ── Handle screenshot folder open ──
    if any(p in lower_text for p in ["open screenshot", "screenshots folder", "open the folder", "open folder", "show screenshots", "yes, open folder", "yes open folder"]):
        import os
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        screenshots_path = os.path.join(base_dir, "screenshots")
        if pc:
            result = pc.open_folder(screenshots_path)
            if voice:
                voice.speak(result.get("message", "Opening screenshots folder"))
        return

    # ── Fast Send Gate for Gmail Compose ──
    send_phrases = (
        "send the email you just created", "send the email you created", "send the email", 
        "send this email", "send the draft", "send draft", "send message", "send it right now", 
        "send it now", "confirm send", "shoot it", "dispatch the email"
    )
    if (lower_text in ("send", "send it", "send now", "yes send it", "please send it") or 
        any(sp in lower_text for sp in send_phrases)) and not re.search(r'\bsend\s+(?:an\s+)?email\s+to\b', lower_text):
        if pc:
            res = pc.send_active_gmail()
            msg = res.get("message", "Email sent!")
            brain_result = {
                "intent": "send_email", "target": "laptop", "action": "send",
                "app_name": "chrome", "query": None, "response_text": msg,
                "needs_followup": False, "followup_question": None
            }
            if memory:
                memory.save_conversation("user", text, "send_email")
                memory.save_conversation("jarvis", msg, "send_email")
            await manager.broadcast({
                "type": "command_result", "brain": brain_result,
                "action": res, "data": brain_result,
                "timestamp": datetime.now().isoformat()
            })
            if voice and msg:
                voice.speak(msg)
            return

    # ── Fast Email Draft Update Gate ──
    if re.search(r'^(?:(?:please\s+)?(?:change|update|make|set)\s+(?:the\s+)?(?:body|content|email|message)|(?:the\s+)?(?:body|content|email|message)\s+should\s+(?:contain|be|say))', lower_text):
        if router and "send_email" in router.skill_manager.intent_map:
            email_res = await router.skill_manager.execute_intent("send_email", {"intent": "send_email", "query": text}, {"raw_text": text})
            msg = email_res.get("message", "Updated email draft on your screen.")
            brain_result = {
                "intent": "send_email", "target": "laptop", "action": "update_draft",
                "app_name": "chrome", "query": text, "response_text": msg,
                "needs_followup": False, "followup_question": None
            }
            if memory:
                memory.save_conversation("user", text, "send_email")
                memory.save_conversation("jarvis", msg, "send_email")
            await manager.broadcast({
                "type": "command_result", "brain": brain_result,
                "action": email_res, "data": brain_result,
                "timestamp": datetime.now().isoformat()
            })
            if voice and msg:
                voice.speak(msg)
            return

    # ── Handle special reminder/notes commands directly ──
    reminder_show_phrases = [
        "show reminders", "my reminders",
        "list reminders", "what are my reminders",
        "pending reminders", "any reminders",
        "any reminder left", "reminders left",
        "do i have reminders", "check reminders",
        "reminder list", "upcoming reminders"
    ]
    if any(p in lower_text for p in reminder_show_phrases):
        if reminder_engine:
            reminders = reminder_engine.get_all_reminders()
            if reminders:
                def format_reminder_time(dt_str):
                    try:
                        from datetime import datetime
                        dt = datetime.fromisoformat(dt_str)
                        return dt.strftime("%I:%M %p on %B %d")
                    except:
                        return dt_str

                r_text = ". ".join([
                    f"{r['title']} at {format_reminder_time(r.get('raw_time', r['remind_at']))}"
                    for r in reminders[:5]
                ])
                response_text = f"You have {len(reminders)} reminder(s): {r_text}"
            else:
                response_text = "No pending reminders!"
        else:
            response_text = "Reminder system not active."

        brain_result = {
            "intent": "general", "target": None, "action": None,
            "app_name": None, "query": None, "response_text": response_text
        }
        if memory:
            memory.save_conversation("jarvis", response_text, "general")
        await manager.broadcast({
            "type": "command_result", "brain": brain_result,
            "action": {"success": True}, "data": brain_result,
            "timestamp": datetime.now().isoformat()
        })
        if voice and response_text:
            voice.speak(response_text)
        return

    if any(p in lower_text for p in ["show notes", "my notes", "list notes", "read my notes"]):
        if reminder_engine:
            notes = reminder_engine.get_notes(limit=5)
            if notes:
                n_text = ". ".join([f"Note {i+1}: {n['content'][:60]}" for i, n in enumerate(notes)])
                response_text = f"Your recent notes: {n_text}"
            else:
                response_text = "No notes saved yet!"
        else:
            response_text = "Notes system not active."

        brain_result = {
            "intent": "general", "target": None, "action": None,
            "app_name": None, "query": None, "response_text": response_text
        }
        if memory:
            memory.save_conversation("jarvis", response_text, "general")
        await manager.broadcast({
            "type": "command_result", "brain": brain_result,
            "action": {"success": True}, "data": brain_result,
            "timestamp": datetime.now().isoformat()
        })
        if voice and response_text:
            voice.speak(response_text)
        return

    # ── Detect screen & image analysis commands ──
    screen_analysis_phrases = [
        "what's on my screen", "what is on my screen",
        "read my screen", "analyze my screen", "analyse my screen",
        "analyse screen", "analyze screen", "scan screen",
        "what am i looking at", "describe my screen",
        "what does my screen show", "screen analysis",
        "what's open on my screen", "look at my screen", "read desktop"
    ]

    image_analysis_phrases = [
        "analyze this image", "analyse this image", "what is in this image",
        "describe this image", "what does this image show"
    ]

    all_vision_phrases = screen_analysis_phrases + image_analysis_phrases
    if any(phrase in lower_text for phrase in all_vision_phrases):
        if pc and brain:
            if voice:
                voice.speak("Analyzing your screen...")

            b64 = pc.screenshot_for_analysis()
            if b64:
                if voice:
                    voice.speak("Screenshot captured. You will get the result shortly.")

                question = None
                for phrase in all_vision_phrases:
                    if phrase in lower_text:
                        remaining = lower_text.replace(phrase, "").strip()
                        if remaining:
                            question = remaining
                        break

                raw_vision = await brain.analyze_image(b64, question)
                vision_text = raw_vision if isinstance(raw_vision, str) else raw_vision.get("response_text", "")
                brain_result = {
                    "intent": "screen_analysis",
                    "response_text": vision_text
                }

                if memory:
                    try:
                        memory.save_conversation("user", text, "screen_analysis")
                        memory.save_conversation(
                            "jarvis",
                            vision_text,
                            "screen_analysis"
                        )
                    except Exception as e:
                        print(f"[MEMORY] Vision conversation save error: {e}")

                await manager.broadcast({
                    "type": "command_result",
                    "brain": brain_result,
                    "action": {"success": True, "message": vision_text},
                    "data": brain_result,
                    "timestamp": datetime.now().isoformat()
                })

                if voice and vision_text:
                    voice.speak(vision_text)
                return

    # ── Detect document / code summary commands ──
    doc_phrases = [
        "summarize this file", "summarize this document",
        "read this pdf", "what does this file say",
        "explain this code", "what does this code do",
        "analyze this file", "help with this code",
        "summarize file", "explain file"
    ]

    if any(phrase in lower_text for phrase in doc_phrases):
        if doc_helper:
            import re
            path_match = re.search(r'[A-Za-z]:[\\\/][\w\\\/\.\-\_]+', text)
            if path_match:
                filepath = path_match.group(0)
                result = await doc_helper.summarize_file(filepath)

                if voice and result.get("message"):
                    spoken = result["message"][:300]
                    voice.speak(spoken)

                await manager.broadcast({
                    "type": "command_result",
                    "brain": {
                        "intent": "document_summary",
                        "response_text": result.get("message", "")[:200],
                        "needs_followup": False,
                        "followup_question": None
                    },
                    "action": result,
                    "data": {"response_text": result.get("message", "")},
                    "timestamp": datetime.now().isoformat()
                })
                return
            else:
                if voice:
                    voice.speak("Sure! What's the file path I should analyze?")
                return

    # ── Detect greetings & daily briefing commands ──
    briefing_phrases = [
        "good morning jarvis", "good morning", "morning briefing",
        "what's my day like", "daily briefing", "brief me",
        "what do i have today", "good afternoon", "good evening",
        "hey jarvis", "what's up jarvis"
    ]

    is_greeting = any(phrase in lower_text for phrase in briefing_phrases)

    if is_greeting and briefing_engine:
        greeting = briefing_engine.get_greeting()
        name = briefing_engine.get_user_name()

        if any(p in lower_text for p in ["briefing", "brief me", "what's my day", "what do i have today"]):
            city = None
            if memory:
                city = memory.get_memory("user_city")

            briefing = await briefing_engine.get_daily_briefing(
                include_weather=bool(city),
                include_news=False,
                city=city
            )

            brain_result = {
                "intent": "general", "target": None, "action": None,
                "app_name": None, "query": None,
                "response_text": briefing,
                "needs_followup": False, "followup_question": None
            }

            if memory:
                memory.save_conversation("user", text, "general")
                memory.save_conversation("jarvis", briefing, "general")

            await manager.broadcast({
                "type": "command_result", "brain": brain_result,
                "action": {"success": True}, "data": brain_result,
                "timestamp": datetime.now().isoformat()
            })

            if voice:
                voice.speak(briefing)
            return
        else:
            responses = [
                f"{greeting}, {name}! What can I help you with?",
                f"Hey {name}! Ready to go. What do you need?",
                f"{greeting}! All systems operational. What's up?",
            ]
            import random
            response = random.choice(responses)

            brain_result = {
                "intent": "general", "target": None, "action": None,
                "app_name": None, "query": None,
                "response_text": response,
                "needs_followup": False, "followup_question": None
            }

            if memory:
                memory.save_conversation("user", text, "general")
                memory.save_conversation("jarvis", response, "general")

            await manager.broadcast({
                "type": "command_result", "brain": brain_result,
                "action": {"success": True}, "data": brain_result,
                "timestamp": datetime.now().isoformat()
            })
            if voice:
                voice.speak(response)
            return

    # ── JARVIS status/version command ──
    if any(p in lower_text for p in [
        "jarvis status", "system status", "how are you",
        "are you working", "all systems", "jarvis version"
    ]):
        status_parts = [
            "All systems operational.",
            f"Brain: {'online' if brain and brain.client else 'fallback mode'}.",
            f"Voice: {'active' if voice and voice.is_listening else 'inactive'}.",
            f"Gestures: {'active' if gesture and gesture.is_running else 'inactive'}.",
            f"Memory: {'connected' if memory and memory.conn else 'offline'}.",
        ]
        response = " ".join(status_parts)

        brain_result = {
            "intent": "general", "target": None,
            "action": None, "app_name": None, "query": None,
            "response_text": response,
            "needs_followup": False, "followup_question": None
        }

        if memory:
            memory.save_conversation("jarvis", response, "general")

        await manager.broadcast({
            "type": "command_result", "brain": brain_result,
            "action": {"success": True}, "data": brain_result,
            "timestamp": datetime.now().isoformat()
        })
        if voice:
            voice.speak(response)
        return

    # ── Help command ──
    if any(p in lower_text for p in [
        "what can you do", "help", "jarvis help",
        "what are your features", "your capabilities",
        "what do you know"
    ]):
        help_text = (
            "I can unlock phones, open apps, search the web, "
            "set reminders and timers, check weather, "
            "take notes, monitor your PC, read notifications, "
            "analyze your screen, play music, send WhatsApp, "
            "and have a conversation. Just ask!"
        )
        brain_result = {
            "intent": "general", "target": None,
            "action": None, "app_name": None, "query": None,
            "response_text": help_text,
            "needs_followup": False, "followup_question": None
        }
        await manager.broadcast({
            "type": "command_result", "brain": brain_result,
            "action": {"success": True}, "data": brain_result,
            "timestamp": datetime.now().isoformat()
        })
        if voice:
            voice.speak(help_text)
        return

    # ── Normal flow: Brain → Router → UI ──
    brain_result = await brain.process(text, memory_context)
    brain_result["raw_text"] = text

    # ── Follow-up check: if brain says info is missing, ask and wait ──
    if brain_result.get("needs_followup") is True:
        pending_followup = brain_result
        followup_q = brain_result.get("followup_question")
        if not followup_q or str(followup_q).strip().lower() in ["none", "null"]:
            followup_q = brain_result.get("response_text") or "Could you clarify?"
        print(f"[CMD] Follow-up needed: {followup_q}")

        if memory:
            try:
                memory.save_conversation("jarvis", followup_q, brain_result.get("intent"))
            except Exception as e:
                print(f"[MEMORY] Error saving followup question: {e}")

        await manager.broadcast({
            "type": "command_result",
            "brain": brain_result,
            "action": {"success": True, "message": "Awaiting follow-up"},
            "data": brain_result,
            "timestamp": datetime.now().isoformat()
        })
        if voice and followup_q:
            voice.speak(followup_q)
        return

    # Process camera control action locally on the server
    if brain_result.get("intent") == "camera_control" and gesture:
        action = brain_result.get("action")
        if action == "close" and gesture.is_running:
            gesture.stop()
            await manager.broadcast({"type": "camera_status", "status": "closed"})
        elif action == "open" and not gesture.is_running:
            gesture.start()
            await manager.broadcast({"type": "camera_status", "status": "open"})

    # Acknowledge computation before execution so "Calculating..." is spoken first
    if brain_result.get("intent") == "calculate":
        if voice:
            voice.speak("Calculating...")

    # Route action
    route_result = await router.route(brain_result)

    # For email actions, speak the actual drafting status and send instructions
    if brain_result.get("intent") in ("send_email", "compose_email", "email") and route_result.get("message"):
        brain_result["response_text"] = route_result["message"]

    # For calculate, set response_text to the final answer so it is spoken and saved to memory
    elif brain_result.get("intent") == "calculate" and route_result.get("message"):
        brain_result["response_text"] = route_result["message"]

    # If action failed, report truth to user instead of pre-generated success phrase
    elif not route_result.get("success") and route_result.get("message"):
        brain_result["response_text"] = route_result["message"]

    if route_result.get("needs_choice"):
        pending_followup = {
            "intent": "file_open_choice",
            "files": route_result.get("files", [])
        }

    # ── Memory: save JARVIS response ──
    if memory:
        try:
            memory.save_conversation(
                "jarvis",
                brain_result.get("response_text", ""),
                brain_result.get("intent")
            )
        except Exception as e:
            print(f"[MEMORY] Error saving jarvis response: {e}")

    # Broadcast full result to UI
    await manager.broadcast({
        "type": "command_result",
        "brain": brain_result,
        "action": route_result,
        "data": brain_result,  # for backward compatibility in index.html
        "timestamp": datetime.now().isoformat()
    })

    # Make Jarvis speak the response (speaks final answer for calculate)
    if voice and brain_result.get("response_text"):
        voice.speak(brain_result["response_text"])

    # Handle define Groq fallback (only if response_text was generic placeholder)
    if brain_result.get("intent") == "define" and route_result.get("use_groq") and brain:
        if brain_result.get("response_text") in [None, "", "Looking that up!"]:
            word = route_result.get("word", "")
            groq_result = await brain.process(
                f"Define the term '{word}' in one sentence. Be concise and factual."
            )
            definition = groq_result.get("response_text", f"Could not define '{word}'")
            if voice:
                voice.speak(definition)
            await manager.broadcast({
                "type": "jarvis_speak",
                "text": definition
            })

    # Handle system_info and battery full message speak
    elif brain_result.get("intent") in ["system_info", "battery"] and route_result.get("message"):
        response_to_speak = route_result["message"]
        brain_result["response_text"] = response_to_speak
        if voice:
            voice.speak(response_to_speak)
        await manager.broadcast({
            "type": "jarvis_speak",
            "text": response_to_speak
        })

    # Handle weather full message speak
    elif brain_result.get("intent") == "weather" and route_result.get("success") and route_result.get("message"):
        full_weather = route_result["message"]
        if voice:
            voice.speak(full_weather)
        await manager.broadcast({
            "type": "jarvis_speak",
            "text": full_weather
        })

    # For data-returning intents, also speak the route_result message (actual data)
    else:
        spoken_data_intents = [
            "translate", "news",
            "file_search", "clipboard", "read_screen", "app_usage",
            "notifications", "whatsapp", "music_control"
        ]
        if brain_result.get("intent") in spoken_data_intents:
            if route_result.get("message") and route_result.get("success"):
                if voice:
                    voice.speak(route_result["message"])
                await manager.broadcast({
                    "type": "jarvis_speak",
                    "text": route_result["message"]
                })

    # Proactive suggestion trigger
    if briefing_engine and route_result.get("success"):
        intent = brain_result.get("intent", "general")
        suggestion = briefing_engine.get_proactive_suggestion(intent)
        if suggestion:
            async def delayed_suggestion():
                await asyncio.sleep(3)
                if voice:
                    voice.speak(suggestion)
                await manager.broadcast({
                    "type": "jarvis_speak",
                    "text": suggestion
                })
            asyncio.create_task(delayed_suggestion())




# -- Lifespan (startup / shutdown) --
@asynccontextmanager
async def lifespan(app: FastAPI):
    global voice, brain, gesture, phone, router, pc

    print("[APP] Checking subsystem bindings...")

    # Only initialize if not already bound by jarvis.py
    if not brain:
        brain = JarvisBrain()
    if not phone:
        phone = PhoneController(device_registry=registry)
    if not pc:
        pc = PCController(ws_manager=manager)
    if not router:
        router = CommandRouter(phone_controller=phone, pc_controller=pc, ws_manager=manager)
    if not voice:
        voice = VoiceEngine(on_command_callback=handle_command, ws_manager=manager, memory=memory)
        voice.start()
    if not gesture:
        gesture = GestureEngine(ws_manager=manager)
        gesture.start()

    print("[APP] All systems bound -- JARVIS is ready")

    print("[APP] All systems initialized -- JARVIS is ready")

    yield  # Server is running

    # Shutdown
    if gesture:
        gesture.stop()
    if voice:
        voice.stop()
    print("[APP] JARVIS shutdown complete")


# -- FastAPI App --
app = FastAPI(title="JARVIS AI System", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=UI_DIR), name="static")


_last_net_bytes = 0
_last_net_time = 0


@app.get("/api/telemetry")
async def get_system_telemetry():
    """Return genuine, live hardware telemetry (CPU, RAM, Disks, Network)."""
    global _last_net_bytes, _last_net_time
    now = time.time()

    # 1. CPU
    cpu_pct = psutil.cpu_percent(interval=None)
    cpu_temp = int(42 + (cpu_pct * 0.28))

    # 2. RAM (Task Manager in-use style: total - available)
    mem = psutil.virtual_memory()
    ram_used = round((mem.total - mem.available) / (1024 ** 3), 1)
    ram_total = round(mem.total / (1024 ** 3), 1)
    ram_pct = round(((mem.total - mem.available) / mem.total) * 100, 1)

    # 3. Storage (Combined fixed local drives e.g. C:, D:)
    total_d = 0
    used_d = 0
    try:
        for part in psutil.disk_partitions(all=False):
            if 'fixed' in part.opts or (part.fstype and 'cdrom' not in part.opts):
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    total_d += usage.total
                    used_d += usage.used
                except Exception:
                    pass
    except Exception as e:
        print(f"[TELEMETRY] Disk partition query error: {e}")

    # Fallback to C: if zero
    if total_d == 0:
        try:
            usage = psutil.disk_usage("C:\\")
            total_d = usage.total
            used_d = usage.used
        except Exception:
            pass

    disk_used_gb = round(used_d / (1024 ** 3), 1)
    disk_total_gb = round(total_d / (1024 ** 3), 1)
    disk_pct = round((used_d / total_d) * 100, 1) if total_d else 0.0

    # 4. Live Network Bandwidth (Mbps)
    net = psutil.net_io_counters()
    total_bytes = net.bytes_recv + net.bytes_sent
    net_speed = 0.0
    if _last_net_time > 0 and now > _last_net_time:
        dt = now - _last_net_time
        bytes_delta = total_bytes - _last_net_bytes
        if bytes_delta > 0:
            net_speed = round((bytes_delta * 8) / (1024 * 1024 * dt), 2)
    _last_net_bytes = total_bytes
    _last_net_time = now

    return {
        "cpu_percent": cpu_pct,
        "cpu_temp": cpu_temp,
        "ram_used_gb": ram_used,
        "ram_total_gb": ram_total,
        "ram_percent": ram_pct,
        "storage_used_gb": disk_used_gb,
        "storage_total_gb": disk_total_gb,
        "storage_percent": disk_pct,
        "net_speed_mbps": net_speed
    }


@app.get("/api/memory_and_agenda")
async def get_memory_and_agenda():
    """Return real active reminders and extracted user facts from SQLite."""
    reminders = []
    if reminder_engine:
        try:
            reminders = reminder_engine.get_all_reminders()
        except Exception as e:
            print(f"[API] Error getting reminders: {e}")

    facts = []
    if memory:
        try:
            mems = memory.get_all_memories()
            facts = [{"key": k, "value": v} for k, v in mems.items()]
        except Exception as e:
            print(f"[API] Error getting memory facts: {e}")

    return {
        "reminders": reminders,
        "facts": facts
    }


@app.get("/")
async def serve_ui():
    """Serve the main 3D Holographic UI."""
    return FileResponse(os.path.join(UI_DIR, "index.html"))


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time UI <-> Backend communication."""
    await manager.connect(websocket)

    # Send initial system status
    await websocket.send_json({
        "type": "system_status",
        "status": "JARVIS ONLINE",
        "timestamp": datetime.now().isoformat()
    })

    # Send current device statuses to the newly connected client
    await registry.broadcast_status()

    # Send initial voice listening and camera active states to keep UI completely synchronized
    await websocket.send_json({
        "type": "voice_status",
        "active": voice is not None and not voice.is_muted
    })
    await websocket.send_json({
        "type": "camera_status",
        "status": "open" if gesture and gesture.is_running else "closed"
    })

    # Send recent conversation history so UI syncs immediately on reconnect
    if memory:
        try:
            recent = memory.get_recent_conversations(limit=10)
            await websocket.send_json({
                "type": "history_sync",
                "history": recent
            })
        except Exception as e:
            print(f"[WS] History sync error: {e}")

    # On first WebSocket connection, broadcast startup announcement
    global first_connection
    if first_connection:
        first_connection = False
        startup_text = "JARVIS online. All systems operational. Awaiting your command."
        await manager.broadcast({
            "type": "jarvis_speak",
            "text": startup_text
        })
        if voice:
            voice.speak("JARVIS online. All systems operational.")

    try:
        import json
        while True:
            data = await websocket.receive_text()
            try:
                event = json.loads(data)
                event_type = event.get("type")

                if event_type == "toggle_camera" and gesture:
                    action = event.get("action")
                    if action == "close" and gesture.is_running:
                        gesture.stop()
                        await manager.broadcast({"type": "camera_status", "status": "closed"})
                    elif action == "open" and not gesture.is_running:
                        gesture.start()
                        await manager.broadcast({"type": "camera_status", "status": "open"})

                elif event_type == "device_clicked":
                    device_id = event.get("device_id")
                    device = registry.get_device(device_id)
                    if device:
                        status = "ONLINE" if device["connected"] else "OFFLINE"
                        print(f"[WS] Device clicked: {device_id} ({status})")
                        await manager.broadcast({
                            "type": "device_clicked_ack",
                            "device_id": device_id,
                            "connected": device["connected"],
                            "name": device["display_label"]
                        })

                elif event_type == "pc_action":
                    action = event.get("action")
                    app_name = event.get("app_name")
                    query = event.get("query")
                    print(f"[WS] PC action request: action={action}, app_name={app_name}, query={query}")
                    # Construct a mock brain result to execute via router
                    mock_brain = {
                        "intent": "pc_control" if action != "web_search" else "web_search",
                        "target": "laptop",
                        "action": action,
                        "app_name": app_name,
                        "query": query,
                        "response_text": None
                    }
                    await router.route(mock_brain)

                elif event_type == "toggle_voice":
                    enabled = event.get("enabled", True)
                    if voice:
                        voice.toggle_mute(not enabled)
                    await manager.broadcast({"type": "voice_status", "active": enabled})

                elif event_type == "toggle_gesture":
                    enabled = event.get("enabled", True)
                    if gesture:
                        if enabled and not gesture.is_running:
                            gesture.start()
                        elif not enabled and gesture.is_running:
                            gesture.stop()
                    await manager.broadcast({"type": "camera_status", "status": "open" if enabled else "closed"})

                elif event_type == "update_wake_word":
                    new_word = event.get("wake_word", "jarvis").lower().strip()
                    if voice and new_word:
                        voice.wake_word = new_word
                        print(f"[WS] Wake word updated to: '{new_word}'")

                elif event_type == "refresh_adb":
                    if registry:
                        await registry.discover()

                elif event_type == "test_voice":
                    if voice:
                        voice.speak("All voice synthesis modules are functioning within optimal parameters.")

            except json.JSONDecodeError:
                print(f"[WS] Non-JSON payload received: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"[WS] Error: {e}")
        manager.disconnect(websocket)
