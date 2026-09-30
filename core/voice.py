"""
JARVIS AI System - Voice Engine
Handles speech-to-text input (SpeechRecognition) and text-to-speech output (edge-tts / pyttsx3).
Wake word: "Jarvis" -- only processes commands when wake word is detected.
"""

import re
import threading
import asyncio
import queue
import time
import speech_recognition as sr


WAKE_WORD_VARIANTS = [
    "jarvis", "javis", "jarvi",
    "jarbis", "jarves", "jahvis",
    "jardevis", "jotovis", "jarvis clues",
    "good job ris", "charlie", "travis", "service",
    "jarv", "star wars", "hey jarvis", "ok jarvis",
    "hi jarvis", "hello jarvis"
]


class VoiceEngine:
    """Voice engine with wake word detection, STT, and TTS capabilities."""

    def __init__(self, on_command_callback, ws_manager, memory=None):
        self.recognizer = sr.Recognizer()
        self.on_command_callback = on_command_callback
        self.ws_manager = ws_manager
        self.memory = memory
        self.wake_word = "jarvis"
        self.is_listening = False
        self.is_muted = False
        self.is_speaking = False  # True while TTS audio is playing
        self.is_interrupted = False
        self.continuous_mode = False
        self._last_command_time = 0
        self.loop = None
        self.thread = None
        self.speech_queue = queue.Queue()
        self.speech_thread = None

        # Dedicated event loop for TTS — created once, never touches the main Uvicorn loop
        self._tts_loop = asyncio.new_event_loop()
        self._tts_loop_thread = threading.Thread(target=self._tts_loop.run_forever, daemon=True)
        self._tts_loop_thread.start()

        # Load Faster Whisper Model - prefer small.en for superior accent recognition, fallback to base.en
        self.whisper_model = None
        for model_size in ["small.en", "base.en"]:
            try:
                from faster_whisper import WhisperModel
                print(f"[VOICE] Loading Whisper AI model ({model_size}) on GPU...")
                self.whisper_model = WhisperModel(model_size, device="cuda", compute_type="float16")
                print(f"[VOICE] Whisper AI model ({model_size}) loaded successfully on GPU!")
                break
            except Exception as e:
                print(f"[VOICE] GPU not available for {model_size} ({e}). Trying CPU...")
                try:
                    from faster_whisper import WhisperModel
                    self.whisper_model = WhisperModel(model_size, device="cpu", compute_type="int8")
                    print(f"[VOICE] Whisper AI model ({model_size}) loaded successfully on CPU!")
                    break
                except Exception as cpu_err:
                    print(f"[VOICE] Error loading {model_size} on CPU: {cpu_err}")
                    continue

        if not self.whisper_model:
            print("[VOICE] Falling back to Google Web Speech API.")

        # Recognizer tuning for natural speech rhythm and zero premature cutoffs
        self.recognizer.pause_threshold = 2.2        # 2.2 seconds of silence before cutting off
        self.recognizer.non_speaking_duration = 0.8   # minimum silence before phrase end
        self.recognizer.dynamic_energy_threshold = True

    def _get_dynamic_initial_prompt(self) -> str:
        """Dynamically generates acoustic vocabulary context from local memory with zero hardcoding."""
        parts = ["JARVIS AI assistant"]
        if getattr(self, "memory", None):
            try:
                user_name = self.memory.get_memory("user_name") or self.memory.get_memory("name")
                if user_name:
                    parts.append(f"User: {user_name}")
                all_mem = self.memory.get_all_memories()
                contacts = [k.replace("contact_", "").replace("_", " ").title() for k in all_mem.keys() if k.startswith("contact_")]
                if contacts:
                    parts.append(f"Contacts: {', '.join(contacts)}")
            except Exception:
                pass
        return ". ".join(parts) + "."

    def stop_speaking(self):
        """Immediately aborts any active speech playback and clears speech queue."""
        while not self.speech_queue.empty():
            try:
                self.speech_queue.get_nowait()
            except Exception:
                break
        try:
            import pygame
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
        except Exception:
            pass
        self.is_speaking = False

        # Test microphone availability
        try:
            with sr.Microphone() as source:
                print("[VOICE] Microphone detected successfully")
        except Exception as e:
            print(f"[VOICE] WARNING: Microphone not available -- {e}")
            print("[VOICE] Voice commands will be disabled.")

    def start(self):
        """Start the voice engine in a background daemon thread."""
        if self.thread and self.thread.is_alive():
            self.is_listening = True
            self.is_muted = False
            print("[VOICE] Voice Engine already active")
            return

        self.is_listening = True
        self.is_muted = False
        try:
            self.loop = asyncio.get_running_loop()
        except RuntimeError:
            self.loop = asyncio.get_event_loop()

        self.thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.thread.start()
        print("[VOICE] Voice Engine ACTIVE -- listening for wake word 'Jarvis'")

    def toggle_mute(self, is_muted: bool):
        """Instant software mute toggle without closing physical mic handle."""
        self.is_muted = is_muted
        if is_muted:
            self.continuous_mode = False
            print("[VOICE] Voice MUTED -- audio discarded locally")
        else:
            print("[VOICE] Voice UNMUTED -- listening active")

    def _listen_loop(self):
        """Main listening loop -- keeps mic handle open & drops audio if muted or speaking."""
        try:
            with sr.Microphone() as source:
                # Ambient noise calibration with stable noise floor
                self.recognizer.adjust_for_ambient_noise(source, duration=1.2)
                if self.recognizer.energy_threshold < 400:
                    self.recognizer.energy_threshold = 400
                self.recognizer.dynamic_energy_threshold = True
                self.recognizer.dynamic_energy_adjustment_damping = 0.15
                self.recognizer.pause_threshold = 2.2  # 2.2s natural pause threshold
                print(f"[VOICE] Ambient noise calibrated (threshold: {self.recognizer.energy_threshold:.1f})")

                while self.is_listening:
                    try:
                        audio = self.recognizer.listen(
                            source, timeout=3, phrase_time_limit=25
                        )

                        # Software Mute Check: Discard audio immediately if muted
                        if self.is_muted:
                            continue

                        text = ""
                        if self.whisper_model:
                            import numpy as np
                            audio_data = audio.get_raw_data(convert_rate=16000, convert_width=2)
                            audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

                            # Silero VAD filters out breathing, mic hiss & background fan noise
                            segments, _ = self.whisper_model.transcribe(
                                audio_np,
                                beam_size=5,
                                language="en",
                                condition_on_previous_text=False,
                                vad_filter=True,
                                vad_parameters=dict(min_silence_duration_ms=500),
                                initial_prompt=self._get_dynamic_initial_prompt()
                            )
                            text = "".join([segment.text for segment in segments]).strip()
                        else:
                            text = self.recognizer.recognize_google(audio).strip()

                        if not text or not text.strip():
                            continue

                        # Barge-In: Check for interrupts if JARVIS is currently speaking
                        if self.is_speaking:
                            lower_t = text.lower()
                            clean_t = re.sub(r'[^\w\s]', '', lower_t).strip()
                            interrupt_words = {"stop", "wait", "cancel", "hold on", "shut up", "be quiet", "quiet", "pause"}
                            if any(w in lower_t for w in interrupt_words) or any(w in clean_t.split() for w in interrupt_words):
                                print(f"[VOICE] Barge-in interrupt detected: '{text}' -- stopping speech immediately")
                                self.stop_speaking()
                                self.is_interrupted = True
                                if self.loop and self.ws_manager:
                                    asyncio.run_coroutine_threadsafe(
                                        self.ws_manager.broadcast({"type": "command_cancelled", "text": "Cancelled"}),
                                        self.loop
                                    )
                                # Check if user also gave a new command along with the interruption (e.g. "wait, find anuj modani resume")
                                clean_new_cmd = lower_t
                                for w in ["wait", "stop", "cancel", "hold on", "shut up", "no"]:
                                    clean_new_cmd = re.sub(rf'\b{w}\b', '', clean_new_cmd).strip()
                                clean_new_cmd = clean_new_cmd.lstrip(" ,.-")
                                if clean_new_cmd and len(clean_new_cmd) > 3:
                                    print(f"[VOICE] Routing corrected command after interrupt: '{clean_new_cmd}'")
                                    if self.loop:
                                        asyncio.run_coroutine_threadsafe(
                                            self.on_command_callback(clean_new_cmd), self.loop
                                        )
                            continue

                        if not text or not text.strip():
                            continue

                        print(f"[VOICE] Heard: {text}")

                        lower_text = text.lower().strip()
                        clean_lower = re.sub(r'[^\w\s]', ' ', lower_text).strip()
                        clean_words = set(clean_lower.split())

                        if self.continuous_mode:
                            # Robust exit phrases check with punctuation stripping & single-word matching
                            exit_phrases = [
                                "jarvis close", "stop listening",
                                "jarvis stop", "exit conversation",
                                "turn off listening", "close jarvis",
                                "jarvis exit", "stop jarvis",
                                "deactivate jarvis", "shut down", "shutdown",
                                "jarvis shut down", "stop", "be quiet",
                                "quiet", "silence", "sleep", "cancel",
                                "never mind", "nevermind", "that's all",
                                "bye", "goodbye", "close", "dismiss"
                            ]
                            is_exit = any(p in lower_text or p in clean_lower for p in exit_phrases) or bool(
                                clean_words.intersection({"stop", "shutdown", "quiet", "silence", "cancel", "bye", "dismiss"})
                            )

                            if is_exit:
                                self.continuous_mode = False
                                print(f"[VOICE] Exit phrase detected in '{text}' -- Exiting continuous mode")
                                asyncio.run_coroutine_threadsafe(
                                    self.ws_manager.broadcast(
                                        {"type": "user_spoke", "text": text}
                                    ),
                                    self.loop,
                                )
                                asyncio.run_coroutine_threadsafe(
                                    self.ws_manager.broadcast(
                                        {"type": "continuous_mode_status", "active": False}
                                    ),
                                    self.loop,
                                )
                                self.speak("Standing by.")
                                continue

                            # Update activity timestamp on valid command
                            self._last_command_time = time.time()

                            # Process text directly as a command
                            if self.loop and text.strip():
                                asyncio.run_coroutine_threadsafe(
                                    self.on_command_callback(text), self.loop
                                )
                                asyncio.run_coroutine_threadsafe(
                                    self.ws_manager.broadcast(
                                        {"type": "user_spoke", "text": text}
                                    ),
                                    self.loop,
                                )
                        else:
                            # Look for wake word variants in raw and cleaned text
                            wake_detected = any(
                                variant in lower_text or variant in clean_lower
                                for variant in WAKE_WORD_VARIANTS
                            )
                            if wake_detected:
                                command = lower_text
                                for variant in WAKE_WORD_VARIANTS:
                                    if variant in command:
                                        command = command.replace(variant, "").strip()
                                        break
                                command = " ".join(command.split())
                                clean_cmd = re.sub(r'[^\w\s]', '', command).strip()

                                # If command was an exit phrase like "stop", stay asleep
                                if clean_cmd in ["stop", "shutdown", "shut down", "close", "be quiet", "quiet", "cancel", "sleep", "exit", "never mind"]:
                                    self.continuous_mode = False
                                    self.speak("Standing by.")
                                    continue

                                # Enter continuous mode
                                self.continuous_mode = True
                                self._last_command_time = time.time()
                                print("[VOICE] Entering continuous conversation mode")
                                
                                asyncio.run_coroutine_threadsafe(
                                    self.ws_manager.broadcast(
                                        {"type": "continuous_mode_status", "active": True}
                                    ),
                                    self.loop,
                                )
                                
                                if self.loop and command:
                                    # Wake word + command: process command
                                    asyncio.run_coroutine_threadsafe(
                                        self.on_command_callback(command), self.loop
                                    )
                                    asyncio.run_coroutine_threadsafe(
                                        self.ws_manager.broadcast(
                                            {"type": "user_spoke", "text": text}
                                        ),
                                        self.loop,
                                    )
                                elif self.loop:
                                    # Just wake word: acknowledge and enter continuous mode
                                    asyncio.run_coroutine_threadsafe(
                                        self.ws_manager.broadcast(
                                            {"type": "user_spoke", "text": text}
                                        ),
                                        self.loop,
                                    )
                                    self.speak("Yes? I am listening.")

                    except sr.WaitTimeoutError:
                        continue
                    except sr.UnknownValueError:
                        continue
                    except sr.RequestError as e:
                        print(f"[VOICE] Google STT request error: {e}")
                    except Exception as e:
                        print(f"[VOICE] Unexpected error: {e}")
                        continue
        except Exception as e:
            print(f"[VOICE] Microphone initialization error: {e}")
            self.is_listening = False

    def speak(self, text):
        """Queue text for speech and broadcast the event to the UI."""
        print(f"[VOICE] Speaking: {text}")

        if self.loop and self.ws_manager:
            asyncio.run_coroutine_threadsafe(
                self.ws_manager.broadcast({"type": "ultron_speak", "text": text}),
                self.loop,
            )

        self.speech_queue.put(text)

        # Start worker thread if not already running
        if self.speech_thread is None or not self.speech_thread.is_alive():
            self.speech_thread = threading.Thread(target=self._speech_worker, daemon=True)
            self.speech_thread.start()

    def _speech_worker(self):
        """Process speech queue sequentially using edge-tts for human voice, fallback to pyttsx3."""
        while not self.speech_queue.empty():
            try:
                text = self.speech_queue.get(timeout=1)
            except Exception:
                break

            # Mute mic input while speaking to prevent self-hearing feedback
            self.is_speaking = True
            spoken_success = False

            # 1. Try Microsoft Azure Neural Voice via edge-tts (human-like voice)
            try:
                import edge_tts
                import tempfile
                import os
                import pygame

                voice = "en-US-ChristopherNeural"
                temp_mp3 = os.path.join(tempfile.gettempdir(), "jarvis_speech.mp3")

                async def _gen_tts():
                    communicate = edge_tts.Communicate(text, voice)
                    await communicate.save(temp_mp3)

                # Run TTS generation on the dedicated TTS loop — NOT the main Uvicorn loop
                future = asyncio.run_coroutine_threadsafe(_gen_tts(), self._tts_loop)
                future.result(timeout=15)  # Wait up to 15s for TTS file generation

                if os.path.exists(temp_mp3):
                    if not pygame.mixer.get_init():
                        pygame.mixer.init()
                    pygame.mixer.music.load(temp_mp3)
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy() and self.is_speaking:
                        pygame.time.Clock().tick(10)
                    pygame.mixer.music.unload()
                    try:
                        os.remove(temp_mp3)
                    except Exception:
                        pass
                    spoken_success = True
            except Exception as e:
                print(f"[VOICE] Neural TTS warning (falling back to pyttsx3): {e}")

            # 2. Fallback to pyttsx3 if edge-tts is unavailable or offline
            if not spoken_success:
                try:
                    import pyttsx3
                    engine = pyttsx3.init()
                    engine.setProperty("rate", 160)
                    engine.setProperty("volume", 1.0)
                    voices = engine.getProperty("voices")
                    if voices and len(voices) > 1:
                        engine.setProperty("voice", voices[1].id)
                    engine.say(text)
                    engine.runAndWait()
                    engine.stop()
                except Exception as e:
                    print(f"[VOICE] Local TTS error: {e}")

            # Re-enable mic after speech finishes + small buffer for speaker echo decay
            time.sleep(0.3)
            self.is_speaking = False

    def stop(self):
        """Stop the voice engine."""
        self.is_listening = False
        # Shut down dedicated TTS event loop
        try:
            self._tts_loop.call_soon_threadsafe(self._tts_loop.stop)
        except Exception:
            pass
        print("[VOICE] Voice Engine stopped")
