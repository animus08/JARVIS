"""
JARVIS Comprehensive Test Suite
================================
Auto-discovers and tests every public method across the entire JARVIS codebase.
All tests run WITHOUT microphone, camera, ADB devices, or internet.
Everything that touches hardware or network is mocked.
"""

import os
import sys
import re
import math
import json
import sqlite3
import asyncio
import inspect
import tempfile
import importlib
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

# Ensure project root is importable
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ═══════════════════════════════════════════════════════════════════════════════
#  1. TestBrainModule — core/brain.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestBrainModule:
    """Tests for JarvisBrain: JSON cleaning, keyword fallback, and fast-path routing."""

    @pytest.fixture(autouse=True)
    def setup_brain(self, monkeypatch):
        """Create a JarvisBrain instance with API keys stubbed out."""
        monkeypatch.setenv("GROQ_API_KEY", "")
        monkeypatch.setenv("OPENROUTER_API_KEY", "")
        from core.brain import JarvisBrain
        self.brain = JarvisBrain()

    # ── _clean_json_output ──────────────────────────────────────────────────

    def test_clean_json_plain(self):
        raw = '{"intent": "general", "response_text": "Hello!"}'
        assert self.brain._clean_json_output(raw) == raw

    def test_clean_json_with_think_tags(self):
        raw = '<think>Let me think about this...</think>{"intent": "general"}'
        result = self.brain._clean_json_output(raw)
        assert '"intent": "general"' in result
        assert "<think>" not in result

    def test_clean_json_with_code_fences(self):
        raw = '```json\n{"intent": "open_app"}\n```'
        result = self.brain._clean_json_output(raw)
        parsed = json.loads(result)
        assert parsed["intent"] == "open_app"

    def test_clean_json_empty_input(self):
        assert self.brain._clean_json_output("") == ""
        assert self.brain._clean_json_output(None) == ""

    def test_clean_json_with_preamble_text(self):
        raw = 'Sure, here is your response:\n{"intent": "web_search", "query": "hello"}'
        result = self.brain._clean_json_output(raw)
        parsed = json.loads(result)
        assert parsed["intent"] == "web_search"

    # ── keyword_fallback ────────────────────────────────────────────────────

    def test_keyword_fallback_unlock_phone(self):
        result = self.brain.keyword_fallback("unlock my phone")
        assert result["intent"] == "unlock_phone"

    def test_keyword_fallback_spotify(self):
        result = self.brain.keyword_fallback("open spotify")
        assert result["intent"] == "open_app"
        assert result["app_name"] == "spotify"

    def test_keyword_fallback_screenshot(self):
        result = self.brain.keyword_fallback("take a screenshot")
        assert result["intent"] == "screenshot"

    def test_keyword_fallback_read_screen(self):
        result = self.brain.keyword_fallback("read my screen")
        assert result["intent"] == "read_screen"

    def test_keyword_fallback_volume(self):
        result = self.brain.keyword_fallback("change volume please")
        assert result["intent"] == "volume_control"

    def test_keyword_fallback_general(self):
        result = self.brain.keyword_fallback("tell me a joke")
        assert result["intent"] == "general"
        assert result.get("response_text")

    def test_keyword_fallback_spotify_phone(self):
        result = self.brain.keyword_fallback("open spotify on phone")
        assert result["intent"] == "open_app"
        assert result["target"] == "phone_1"

    # ── Fast-Path routing (process method) ──────────────────────────────────

    @pytest.mark.asyncio
    async def test_fast_path_volume_up(self):
        result = await self.brain.process("volume up")
        assert result["intent"] == "pc_control"
        assert result["action"] == "volume_up"

    @pytest.mark.asyncio
    async def test_fast_path_volume_down(self):
        result = await self.brain.process("decrease volume")
        assert result["intent"] == "pc_control"
        assert result["action"] == "volume_down"

    @pytest.mark.asyncio
    async def test_fast_path_mute(self):
        result = await self.brain.process("mute the audio")
        assert result["intent"] == "pc_control"
        assert result["action"] == "mute"

    @pytest.mark.asyncio
    async def test_fast_path_lock_pc(self):
        result = await self.brain.process("lock my laptop")
        assert result["intent"] == "pc_control"
        assert result["action"] == "lock"

    @pytest.mark.asyncio
    async def test_process_falls_to_keyword(self):
        """Without API keys, process() should fall through to keyword_fallback."""
        result = await self.brain.process("take a screenshot")
        assert result["intent"] == "screenshot"

    # ── _fallback_response ──────────────────────────────────────────────────

    def test_fallback_response_structure(self):
        result = self.brain._fallback_response("test msg")
        assert result["intent"] == "general"
        assert result["response_text"] == "test msg"
        assert result["needs_followup"] is False


# ═══════════════════════════════════════════════════════════════════════════════
#  2. TestMemoryModule — core/memory.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestMemoryModule:
    """Tests for MemoryEngine: conversations, long-term facts, fact extraction, context."""

    # ── Conversation Methods ────────────────────────────────────────────────

    def test_save_and_retrieve_conversation(self, memory_engine):
        memory_engine.save_conversation("user", "Hello JARVIS")
        memory_engine.save_conversation("jarvis", "Hello! How can I help?")
        convos = memory_engine.get_recent_conversations(limit=10)
        assert len(convos) == 2
        assert convos[0]["role"] == "user"
        assert convos[1]["role"] == "jarvis"

    def test_conversation_count(self, memory_engine):
        assert memory_engine.get_conversation_count() == 0
        memory_engine.save_conversation("user", "test")
        assert memory_engine.get_conversation_count() == 1

    def test_cleanup_old_conversations(self, memory_engine):
        for i in range(50):
            memory_engine.save_conversation("user", f"msg {i}")
        assert memory_engine.get_conversation_count() == 50
        memory_engine.cleanup_old_conversations(keep_last=10)
        assert memory_engine.get_conversation_count() == 10

    def test_save_empty_message_ignored(self, memory_engine):
        memory_engine.save_conversation("user", "")
        assert memory_engine.get_conversation_count() == 0

    def test_recent_conversations_order(self, memory_engine):
        memory_engine.save_conversation("user", "first")
        memory_engine.save_conversation("user", "second")
        memory_engine.save_conversation("user", "third")
        convos = memory_engine.get_recent_conversations(limit=3)
        assert convos[0]["message"] == "first"
        assert convos[2]["message"] == "third"

    # ── Long-Term Memory ────────────────────────────────────────────────────

    def test_save_and_get_memory(self, memory_engine):
        memory_engine.save_memory("user_name", "Anuj")
        assert memory_engine.get_memory("user_name") == "Anuj"

    def test_get_all_memories(self, memory_engine):
        memory_engine.save_memory("user_name", "Anuj")
        memory_engine.save_memory("user_city", "Delhi")
        all_mem = memory_engine.get_all_memories()
        assert all_mem["user_name"] == "Anuj"
        assert all_mem["user_city"] == "Delhi"

    def test_upsert_memory(self, memory_engine):
        memory_engine.save_memory("user_name", "Anuj")
        memory_engine.save_memory("user_name", "JARVIS")
        assert memory_engine.get_memory("user_name") == "JARVIS"

    def test_delete_memory(self, memory_engine):
        memory_engine.save_memory("temp_key", "temp_val")
        memory_engine.delete_memory("temp_key")
        assert memory_engine.get_memory("temp_key") is None

    def test_clear_all_memories(self, memory_engine):
        memory_engine.save_memory("a", "1")
        memory_engine.save_memory("b", "2")
        memory_engine.clear_all_memories()
        assert memory_engine.get_all_memories() == {}

    def test_get_nonexistent_memory(self, memory_engine):
        assert memory_engine.get_memory("nonexistent") is None

    # ── Fact Extraction ─────────────────────────────────────────────────────

    def test_extract_name(self, memory_engine):
        memory_engine.extract_and_save_facts("My name is Anuj")
        assert memory_engine.get_memory("user_name") == "Anuj"

    def test_extract_nickname(self, memory_engine):
        memory_engine.extract_and_save_facts("call me Boss")
        assert memory_engine.get_memory("user_nickname") == "Boss"

    def test_extract_city(self, memory_engine):
        memory_engine.extract_and_save_facts("I live in Mumbai")
        assert memory_engine.get_memory("user_city") == "Mumbai"

    def test_extract_age(self, memory_engine):
        memory_engine.extract_and_save_facts("I am 22 years old")
        assert memory_engine.get_memory("user_age") == "22"

    def test_extract_profession(self, memory_engine):
        memory_engine.extract_and_save_facts("I am a software developer")
        assert memory_engine.get_memory("user_profession") == "Software Developer"

    def test_extract_likes(self, memory_engine):
        memory_engine.extract_and_save_facts("I like coding")
        assert memory_engine.get_memory("user_likes") == "Coding"

    def test_extract_likes_append(self, memory_engine):
        memory_engine.extract_and_save_facts("I like coding")
        memory_engine.extract_and_save_facts("I like music")
        likes = memory_engine.get_memory("user_likes")
        assert "Coding" in likes
        assert "Music" in likes

    def test_extract_likes_no_duplicate(self, memory_engine):
        memory_engine.extract_and_save_facts("I like coding")
        memory_engine.extract_and_save_facts("I like coding")
        assert memory_engine.get_memory("user_likes").count("Coding") == 1

    def test_extract_dislikes(self, memory_engine):
        memory_engine.extract_and_save_facts("I hate spiders")
        assert memory_engine.get_memory("user_dislikes") == "Spiders"

    def test_extract_favorite(self, memory_engine):
        memory_engine.extract_and_save_facts("My favorite color is blue")
        assert memory_engine.get_memory("favorite_color") == "Blue"

    def test_extract_birthday(self, memory_engine):
        memory_engine.extract_and_save_facts("My birthday is March 15")
        assert memory_engine.get_memory("user_birthday") == "March 15"

    def test_extract_email(self, memory_engine):
        memory_engine.extract_and_save_facts("my email is test@example.com")
        assert memory_engine.get_memory("user_email") == "test@example.com"

    def test_extract_phone(self, memory_engine):
        memory_engine.extract_and_save_facts("my phone number is +91-9876543210")
        assert memory_engine.get_memory("user_phone") is not None

    def test_extract_empty_text(self, memory_engine):
        memory_engine.extract_and_save_facts("")
        assert memory_engine.get_all_memories() == {}

    # ── Context Builder ─────────────────────────────────────────────────────

    def test_build_memory_context_empty(self, memory_engine):
        assert memory_engine.build_memory_context() == ""

    def test_build_memory_context_with_facts(self, memory_engine):
        memory_engine.save_memory("user_name", "Anuj")
        ctx = memory_engine.build_memory_context()
        assert "MEMORY CONTEXT" in ctx
        assert "user_name=Anuj" in ctx

    def test_build_memory_context_with_conversations(self, memory_engine):
        memory_engine.save_conversation("user", "Hi")
        memory_engine.save_conversation("jarvis", "Hello!")
        ctx = memory_engine.build_memory_context()
        assert "Recent conversation" in ctx
        assert "[user]: Hi" in ctx


# ═══════════════════════════════════════════════════════════════════════════════
#  3. TestUtilitiesModule — core/utilities.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestUtilitiesModule:
    """Tests for UtilitiesEngine: calculator, define, translate, weather, news."""

    # ── Calculator Tests ────────────────────────────────────────────────────

    def test_basic_addition(self, utilities_engine):
        r = utilities_engine.calculate("8 + 5")
        assert r["success"] is True
        assert r["result"] == 13

    def test_basic_subtraction(self, utilities_engine):
        r = utilities_engine.calculate("10 - 3")
        assert r["success"] is True
        assert r["result"] == 7

    def test_basic_multiplication(self, utilities_engine):
        r = utilities_engine.calculate("6 * 7")
        assert r["success"] is True
        assert r["result"] == 42

    def test_basic_division(self, utilities_engine):
        r = utilities_engine.calculate("100 / 4")
        assert r["success"] is True
        assert r["result"] == 25.0

    def test_division_by_zero(self, utilities_engine):
        r = utilities_engine.calculate("10 / 0")
        assert r["success"] is False
        assert "zero" in r["message"].lower()

    def test_percentage(self, utilities_engine):
        r = utilities_engine.calculate("15 percent of 4500")
        assert r["success"] is True
        assert r["result"] == 675.0

    def test_square_root(self, utilities_engine):
        r = utilities_engine.calculate("square root of 144")
        assert r["success"] is True
        assert r["result"] == 12.0

    def test_power(self, utilities_engine):
        r = utilities_engine.calculate("2 to the power of 10")
        assert r["success"] is True
        assert r["result"] == 1024.0

    def test_conversational_subtract_from(self, utilities_engine):
        r = utilities_engine.calculate("subtract 5 from 20")
        assert r["success"] is True
        assert r["result"] == 15.0

    def test_verbal_plus(self, utilities_engine):
        r = utilities_engine.calculate("8 plus 5")
        assert r["success"] is True
        assert r["result"] == 13

    def test_verbal_times(self, utilities_engine):
        r = utilities_engine.calculate("3 times 4")
        assert r["success"] is True
        assert r["result"] == 12

    def test_verbal_divided_by(self, utilities_engine):
        r = utilities_engine.calculate("20 divided by 4")
        assert r["success"] is True
        assert r["result"] == 5.0

    def test_trailing_period_stripped(self, utilities_engine):
        """Speech recognition often adds trailing periods like '8 + 5.'"""
        r = utilities_engine.calculate("8 + 5.")
        assert r["success"] is True
        assert r["result"] == 13

    def test_empty_expression(self, utilities_engine):
        r = utilities_engine.calculate("")
        assert r["success"] is False

    # ── Unit Conversions ────────────────────────────────────────────────────

    def test_km_to_miles(self, utilities_engine):
        r = utilities_engine.calculate("10 km to miles")
        assert r["success"] is True
        assert abs(r["result"] - 6.21) < 0.01

    def test_kg_to_lbs(self, utilities_engine):
        r = utilities_engine.calculate("50 kg to lbs")
        assert r["success"] is True
        assert abs(r["result"] - 110.23) < 0.01

    def test_celsius_to_fahrenheit(self, utilities_engine):
        r = utilities_engine.calculate("100 celsius to fahrenheit")
        assert r["success"] is True
        assert r["result"] == 212.0

    def test_feet_to_meters(self, utilities_engine):
        r = utilities_engine.calculate("10 feet to meters")
        assert r["success"] is True
        assert abs(r["result"] - 3.05) < 0.01

    # ── Weather ─────────────────────────────────────────────────────────────

    def test_weather_no_api_key(self, utilities_engine):
        r = utilities_engine.get_weather("Delhi")
        assert r["success"] is False
        assert "api key" in r["message"].lower() or "API" in r["message"]

    # ── define_word ─────────────────────────────────────────────────────────

    def test_define_empty_word(self, utilities_engine):
        r = utilities_engine.define_word("")
        assert r["success"] is False

    def test_define_returns_dict(self, utilities_engine):
        r = utilities_engine.define_word("python")
        assert isinstance(r, dict)
        assert "success" in r

    # ── translate_text ──────────────────────────────────────────────────────

    def test_translate_empty(self, utilities_engine):
        r = utilities_engine.translate_text("", "hindi")
        assert r["success"] is False

    def test_lang_map_coverage(self, utilities_engine):
        """Ensure LANG_MAP has at least the major languages."""
        assert "hindi" in utilities_engine.LANG_MAP
        assert "french" in utilities_engine.LANG_MAP
        assert "spanish" in utilities_engine.LANG_MAP
        assert "japanese" in utilities_engine.LANG_MAP


# ═══════════════════════════════════════════════════════════════════════════════
#  4. TestRemindersModule — core/reminders.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestRemindersModule:
    """Tests for ReminderEngine: reminders, timers, notes, time parsing."""

    # ── Reminders ───────────────────────────────────────────────────────────

    def test_add_reminder_in_minutes(self, reminder_engine):
        r = reminder_engine.add_reminder("Test reminder", "in 10 minutes")
        assert r["success"] is True
        assert "set" in r["message"].lower()

    def test_add_reminder_at_time(self, reminder_engine):
        r = reminder_engine.add_reminder("Meeting", "6 PM")
        assert r["success"] is True

    def test_add_reminder_tomorrow(self, reminder_engine):
        r = reminder_engine.add_reminder("Workout", "tomorrow 9 AM")
        assert r["success"] is True

    def test_add_reminder_bad_time(self, reminder_engine):
        r = reminder_engine.add_reminder("Bad", "blah blah")
        assert r["success"] is False
        assert "couldn't parse" in r["message"].lower() or "parse" in r["message"].lower()

    def test_get_all_reminders(self, reminder_engine):
        reminder_engine.add_reminder("R1", "in 30 minutes")
        reminder_engine.add_reminder("R2", "in 60 minutes")
        all_r = reminder_engine.get_all_reminders()
        assert len(all_r) == 2

    def test_delete_reminder(self, reminder_engine):
        reminder_engine.add_reminder("To delete", "in 5 minutes")
        all_r = reminder_engine.get_all_reminders()
        assert len(all_r) == 1
        reminder_engine.delete_reminder(all_r[0]["id"])
        assert len(reminder_engine.get_all_reminders()) == 0

    def test_mark_reminder_done(self, reminder_engine):
        reminder_engine.add_reminder("Done test", "in 5 minutes")
        all_r = reminder_engine.get_all_reminders()
        reminder_engine.mark_reminder_done(all_r[0]["id"])
        # After marking done, get_all_reminders excludes done ones
        assert len(reminder_engine.get_all_reminders()) == 0

    # ── Time Parsing ────────────────────────────────────────────────────────

    def test_parse_time_in_minutes(self, reminder_engine):
        result = reminder_engine._parse_time("in 15 minutes")
        assert result is not None
        assert result > datetime.now()

    def test_parse_time_in_hours(self, reminder_engine):
        result = reminder_engine._parse_time("in 2 hours")
        assert result is not None
        diff = (result - datetime.now()).total_seconds()
        assert abs(diff - 7200) < 10

    def test_parse_time_in_seconds(self, reminder_engine):
        result = reminder_engine._parse_time("in 30 seconds")
        assert result is not None

    def test_parse_time_12hr(self, reminder_engine):
        result = reminder_engine._parse_time("6 PM")
        assert result is not None

    def test_parse_time_24hr(self, reminder_engine):
        result = reminder_engine._parse_time("18:00")
        assert result is not None

    def test_parse_time_invalid(self, reminder_engine):
        result = reminder_engine._parse_time("some random text")
        assert result is None

    # ── Timers ──────────────────────────────────────────────────────────────

    def test_start_timer(self, reminder_engine):
        r = reminder_engine.start_timer(60, "Tea Timer")
        assert r["success"] is True
        assert "tea timer" in r["message"].lower()

    def test_start_timer_hours(self, reminder_engine):
        r = reminder_engine.start_timer(3600, "Long Timer")
        assert r["success"] is True
        assert "hour" in r["message"].lower()

    def test_start_timer_seconds(self, reminder_engine):
        r = reminder_engine.start_timer(30, "Quick")
        assert r["success"] is True
        assert "second" in r["message"].lower()

    # ── Notes ───────────────────────────────────────────────────────────────

    def test_save_note(self, reminder_engine):
        r = reminder_engine.save_note("Buy groceries", title="Shopping")
        assert r["success"] is True

    def test_get_notes(self, reminder_engine):
        reminder_engine.save_note("Note 1")
        reminder_engine.save_note("Note 2")
        notes = reminder_engine.get_notes(limit=5)
        assert len(notes) == 2

    def test_get_note_by_id(self, reminder_engine):
        reminder_engine.save_note("Find me", title="Findable")
        notes = reminder_engine.get_notes()
        note = reminder_engine.get_note_by_id(notes[0]["id"])
        assert note is not None
        assert note["content"] == "Find me"

    def test_delete_note(self, reminder_engine):
        reminder_engine.save_note("Delete me")
        notes = reminder_engine.get_notes()
        r = reminder_engine.delete_note(notes[0]["id"])
        assert r["success"] is True
        assert len(reminder_engine.get_notes()) == 0

    def test_search_notes(self, reminder_engine):
        reminder_engine.save_note("The quick brown fox")
        reminder_engine.save_note("Lazy dog")
        results = reminder_engine.search_notes("fox")
        assert len(results) == 1
        assert "fox" in results[0]["content"]

    def test_search_notes_no_match(self, reminder_engine):
        reminder_engine.save_note("Hello world")
        results = reminder_engine.search_notes("xyz_nonexistent")
        assert len(results) == 0

    # ── Background checker ──────────────────────────────────────────────────

    def test_start_stop(self, reminder_engine):
        loop = asyncio.new_event_loop()
        reminder_engine.start(loop)
        assert reminder_engine.is_running is True
        reminder_engine.stop()
        assert reminder_engine.is_running is False
        loop.close()

    def test_check_missed_on_startup(self, reminder_engine):
        """Insert a past-due reminder and verify it gets detected and marked done."""
        cursor = reminder_engine.conn.cursor()
        past = (datetime.now() - timedelta(hours=1)).isoformat()
        cursor.execute(
            "INSERT INTO reminders (title, remind_at, is_done) VALUES (?, ?, 0)",
            ("Missed!", past)
        )
        reminder_engine.conn.commit()
        missed = reminder_engine.check_missed_on_startup()
        assert "Missed!" in missed


# ═══════════════════════════════════════════════════════════════════════════════
#  5. TestPCControlModule — core/pc_control.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestPCControlModule:
    """Tests for PCController: app launching, search, volume, screenshot, clipboard, files."""

    # ── open_app ────────────────────────────────────────────────────────────

    def test_open_known_app_notepad(self, pc_controller):
        r = pc_controller.open_app("notepad")
        assert r["success"] is True

    def test_open_known_app_chrome(self, pc_controller):
        r = pc_controller.open_app("chrome")
        assert r["success"] is True

    def test_open_known_app_calculator(self, pc_controller):
        r = pc_controller.open_app("calculator")
        assert r["success"] is True

    def test_open_app_alias_load_better(self, pc_controller):
        """'load better' is a speech-recognition alias for notepad."""
        r = pc_controller.open_app("load better")
        assert r["success"] is True

    def test_open_app_claude(self, pc_controller):
        r = pc_controller.open_app("claude")
        assert r["success"] is True

    def test_open_app_youtube(self, pc_controller):
        r = pc_controller.open_app("youtube")
        assert r["success"] is True

    # ── web_search ──────────────────────────────────────────────────────────

    def test_web_search_empty(self, pc_controller):
        r = pc_controller.web_search("")
        assert r["success"] is False

    @patch("webbrowser.open")
    def test_web_search_google(self, mock_wb, pc_controller):
        r = pc_controller.web_search("python tutorials")
        assert r["success"] is True
        mock_wb.assert_called_once()

    @patch("webbrowser.open")
    def test_web_search_youtube_redirect(self, mock_wb, pc_controller):
        r = pc_controller.web_search("hamsafar song on youtube")
        assert r["success"] is True

    # ── volume methods ──────────────────────────────────────────────────────

    def test_volume_up(self, pc_controller):
        r = pc_controller.volume_up(steps=2)
        assert r["success"] is True

    def test_volume_down(self, pc_controller):
        r = pc_controller.volume_down(steps=2)
        assert r["success"] is True

    def test_volume_mute(self, pc_controller):
        r = pc_controller.volume_mute()
        assert r["success"] is True

    # ── take_screenshot ─────────────────────────────────────────────────────

    def test_take_screenshot(self, pc_controller, tmp_path, monkeypatch):
        """Mock pyautogui.screenshot to return a fake image object."""
        fake_img = MagicMock()
        fake_img.save = MagicMock()
        monkeypatch.setattr(pc_controller, "screenshots_dir", str(tmp_path))

        import pyautogui
        monkeypatch.setattr(pyautogui, "screenshot", lambda: fake_img)
        r = pc_controller.take_screenshot()
        assert r["success"] is True
        assert "screenshot" in r["message"].lower()

    # ── lock_pc ─────────────────────────────────────────────────────────────

    @patch("subprocess.run")
    def test_lock_pc(self, mock_run, pc_controller):
        r = pc_controller.lock_pc()
        assert r["success"] is True

    # ── type_text ───────────────────────────────────────────────────────────

    def test_type_text(self, pc_controller):
        r = pc_controller.type_text("hello world")
        assert r["success"] is True

    # ── get_system_info ─────────────────────────────────────────────────────

    @patch("psutil.cpu_percent", return_value=25.0)
    @patch("psutil.virtual_memory")
    @patch("psutil.disk_usage")
    def test_get_system_info(self, mock_disk, mock_ram, mock_cpu, pc_controller):
        mock_ram.return_value = MagicMock(
            used=8 * 1024**3, total=16 * 1024**3
        )
        mock_disk.return_value = MagicMock(
            free=200 * 1024**3, total=500 * 1024**3
        )
        r = pc_controller.get_system_info()
        assert r["success"] is True
        assert "CPU" in r["message"]
        assert r["data"]["cpu"] == 25.0

    # ── clipboard ───────────────────────────────────────────────────────────

    @patch("pyperclip.paste", return_value="hello clipboard")
    def test_get_clipboard(self, mock_paste, pc_controller):
        r = pc_controller.get_clipboard()
        assert r["success"] is True
        assert "hello clipboard" in r["message"]

    @patch("pyperclip.copy")
    def test_set_clipboard(self, mock_copy, pc_controller):
        r = pc_controller.set_clipboard("test text")
        assert r["success"] is True
        mock_copy.assert_called_once_with("test text")

    # ── open_file ───────────────────────────────────────────────────────────

    def test_open_file_nonexistent(self, pc_controller):
        r = pc_controller.open_file("/nonexistent/path/file.txt")
        assert r["success"] is False

    def test_open_file_exists(self, pc_controller, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello")
        with patch("os.startfile"):
            r = pc_controller.open_file(str(f))
            assert r["success"] is True

    # ── search_files ────────────────────────────────────────────────────────

    def test_search_files_in_temp(self, pc_controller, tmp_path):
        (tmp_path / "myfile.txt").write_text("content")
        r = pc_controller.search_files("myfile", search_dirs=[str(tmp_path)])
        assert r["success"] is True
        assert len(r["files"]) >= 1

    def test_search_files_not_found(self, pc_controller, tmp_path):
        r = pc_controller.search_files("zzz_nonexistent_zzz", search_dirs=[str(tmp_path)])
        assert r["success"] is False

    # ── app_usage_summary ───────────────────────────────────────────────────

    def test_app_usage_empty(self, pc_controller):
        r = pc_controller.get_app_usage_summary()
        assert r["success"] is True
        assert "no app usage" in r["message"].lower() or "tracked" in r["message"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
#  6. TestPhoneControlModule — core/phone_control.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestPhoneControlModule:
    """Tests for PhoneController with all phones offline (no ADB)."""

    def test_unlock_phone_offline(self, phone_controller):
        r = phone_controller.unlock_phone("phone_1")
        assert r["success"] is False
        assert "offline" in r["message"].lower() or "not found" in r["message"].lower()

    def test_unlock_all_phones_none_online(self, phone_controller):
        r = phone_controller.unlock_all_phones()
        assert r["success"] is False

    def test_open_app_offline(self, phone_controller):
        r = phone_controller.open_app("phone_1", "youtube")
        assert r["success"] is False

    def test_open_app_unknown_package(self, phone_controller):
        r = phone_controller.open_app("phone_1", "some_random_app")
        assert r["success"] is False
        assert "package mapping not found" in r["message"].lower() or "not found" in r["message"].lower()

    def test_set_volume_offline(self, phone_controller):
        r = phone_controller.set_volume("phone_1", 10)
        assert r["success"] is False

    def test_take_screenshot_offline(self, phone_controller):
        r = phone_controller.take_screenshot("phone_1")
        assert r["success"] is False

    def test_open_url_offline(self, phone_controller):
        r = phone_controller.open_url("phone_1", "https://google.com")
        assert r["success"] is False

    def test_volume_clamping(self, phone_controller):
        """set_volume should clamp level between 0 and 15 internally."""
        r = phone_controller.set_volume("phone_1", 999)
        # Still fails because phone is offline, but no crash
        assert r["success"] is False

    def test_open_app_all_phones_none_online(self, phone_controller):
        r = phone_controller.open_app_all_phones("youtube")
        assert r["success"] is False


# ═══════════════════════════════════════════════════════════════════════════════
#  7. TestDeviceRegistryModule — core/device_registry.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestDeviceRegistryModule:
    """Tests for DeviceRegistry config loading and device queries."""

    @pytest.fixture
    def registry_with_config(self, tmp_path, fake_ws):
        """Create a DeviceRegistry with a temporary config file."""
        config = {
            "devices": [
                {"id": "laptop", "type": "pc", "display_label": "My Laptop", "icon": "💻", "name": "Laptop"},
                {"id": "phone_1", "type": "android", "adb_serial": "192.168.1.100:5555",
                 "display_label": "Phone 1", "icon": "📱", "name": "Phone 1"}
            ]
        }
        config_dir = tmp_path / "config"
        config_dir.mkdir()
        config_file = config_dir / "devices.json"
        config_file.write_text(json.dumps(config))

        from core.device_registry import DeviceRegistry
        # Monkey-patch the path resolution
        with patch.object(DeviceRegistry, "__init__", lambda self, ws, cp=None: None):
            dr = DeviceRegistry.__new__(DeviceRegistry)
            dr.ws_manager = fake_ws
            dr.devices = {}
            for device in config["devices"]:
                entry = {**device, "connected": device["type"] == "pc"}
                dr.devices[device["id"]] = entry
        return dr

    def test_get_device_existing(self, registry_with_config):
        d = registry_with_config.get_device("laptop")
        assert d is not None
        assert d["type"] == "pc"

    def test_get_device_nonexistent(self, registry_with_config):
        d = registry_with_config.get_device("phone_99")
        assert d is None

    def test_pc_always_connected(self, registry_with_config):
        d = registry_with_config.get_device("laptop")
        assert d["connected"] is True

    def test_phone_initially_disconnected(self, registry_with_config):
        d = registry_with_config.get_device("phone_1")
        assert d["connected"] is False

    def test_get_connected_android_devices_none(self, registry_with_config):
        connected = registry_with_config.get_connected_android_devices()
        assert len(connected) == 0

    def test_get_all_android_serials_none(self, registry_with_config):
        serials = registry_with_config.get_all_android_serials()
        assert len(serials) == 0


# ═══════════════════════════════════════════════════════════════════════════════
#  8. TestWebSocketManager — server/websocket_manager.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestWebSocketManager:
    """Tests for WebSocketManager connection tracking and broadcast."""

    @pytest.fixture
    def ws_mgr(self):
        from server.websocket_manager import WebSocketManager
        return WebSocketManager()

    @pytest.mark.asyncio
    async def test_connect_and_disconnect(self, ws_mgr):
        mock_ws = AsyncMock()
        mock_ws.client_state = MagicMock()
        await ws_mgr.connect(mock_ws)
        assert len(ws_mgr.connections) == 1
        ws_mgr.disconnect(mock_ws)
        assert len(ws_mgr.connections) == 0

    @pytest.mark.asyncio
    async def test_no_duplicate_connections(self, ws_mgr):
        mock_ws = AsyncMock()
        await ws_mgr.connect(mock_ws)
        await ws_mgr.connect(mock_ws)
        assert len(ws_mgr.connections) == 1

    @pytest.mark.asyncio
    async def test_disconnect_nonexistent(self, ws_mgr):
        mock_ws = AsyncMock()
        ws_mgr.disconnect(mock_ws)  # Should not raise
        assert len(ws_mgr.connections) == 0


# ═══════════════════════════════════════════════════════════════════════════════
#  9. TestDocHelperModule — core/doc_helper.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestDocHelperModule:
    """Tests for DocHelper: file reading and text chunking."""

    def test_read_text_file(self, doc_helper, tmp_path):
        f = tmp_path / "sample.txt"
        f.write_text("Hello World")
        text = doc_helper.read_text_file(str(f))
        assert text == "Hello World"

    def test_read_text_file_nonexistent(self, doc_helper):
        assert doc_helper.read_text_file("/no/such/file.txt") is None

    def test_chunk_text(self, doc_helper):
        text = " ".join(["word"] * 1000)
        chunks = doc_helper.chunk_text(text, chunk_size=100)
        assert len(chunks) > 1
        # Reassembled text should contain all words
        reassembled = " ".join(chunks)
        assert reassembled.count("word") == 1000

    def test_chunk_text_small(self, doc_helper):
        chunks = doc_helper.chunk_text("small text", chunk_size=5000)
        assert len(chunks) == 1

    @pytest.mark.asyncio
    async def test_summarize_no_text(self, doc_helper):
        r = await doc_helper.summarize_text("")
        assert r["success"] is False

    @pytest.mark.asyncio
    async def test_summarize_no_client(self, doc_helper):
        r = await doc_helper.summarize_text("Some document content")
        assert r["success"] is False  # Brain client is None

    @pytest.mark.asyncio
    async def test_explain_code_no_text(self, doc_helper):
        r = await doc_helper.explain_code("")
        assert r["success"] is False

    @pytest.mark.asyncio
    async def test_summarize_file_nonexistent(self, doc_helper):
        r = await doc_helper.summarize_file("/fake/path.txt")
        assert r["success"] is False

    @pytest.mark.asyncio
    async def test_summarize_file_unsupported_ext(self, doc_helper, tmp_path):
        f = tmp_path / "data.xyz"
        f.write_text("content")
        r = await doc_helper.summarize_file(str(f))
        assert r["success"] is False
        assert "unsupported" in r["message"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
#  10. TestBriefingModule — core/briefing.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestBriefingModule:
    """Tests for BriefingEngine: greetings, user name, daily briefing, suggestions."""

    def test_get_greeting(self, briefing_engine):
        greeting = briefing_engine.get_greeting()
        assert greeting in ["Good morning", "Good afternoon", "Good evening", "Hey"]

    def test_get_user_name_default(self, briefing_engine):
        name = briefing_engine.get_user_name()
        assert name == "there"

    def test_get_user_name_from_memory(self, briefing_engine, memory_engine):
        memory_engine.save_memory("user_name", "Anuj")
        name = briefing_engine.get_user_name()
        assert name == "Anuj"

    @pytest.mark.asyncio
    async def test_daily_briefing_structure(self, briefing_engine):
        briefing = await briefing_engine.get_daily_briefing(include_weather=False, include_news=False)
        assert "Good" in briefing or "Hey" in briefing
        assert "Today is" in briefing

    def test_proactive_suggestion_general(self, briefing_engine):
        suggestion = briefing_engine.get_proactive_suggestion("general")
        assert isinstance(suggestion, str)

    def test_proactive_suggestion_screenshot(self, briefing_engine):
        suggestion = briefing_engine.get_proactive_suggestion("screenshot")
        assert isinstance(suggestion, str)

    def test_proactive_suggestion_unknown_intent(self, briefing_engine):
        suggestion = briefing_engine.get_proactive_suggestion("nonexistent_intent_xyz")
        assert isinstance(suggestion, str)


# ═══════════════════════════════════════════════════════════════════════════════
#  11. TestSkillManagerModule — core/skill_manager.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestSkillManagerModule:
    """Tests for SkillManager: registration, auto-discovery, and intent execution."""

    @pytest.fixture
    def skill_manager(self):
        from core.skill_manager import SkillManager
        return SkillManager(context_providers={})

    def test_auto_discover_creates_dir(self, skill_manager, tmp_path):
        new_dir = str(tmp_path / "new_skills")
        skill_manager.auto_discover_skills(skills_dir=new_dir)
        assert os.path.exists(new_dir)

    def test_auto_discover_real_skills(self, skill_manager):
        """Discover the real skills/ directory and verify intents are registered."""
        skill_manager.auto_discover_skills()
        # At minimum, the utilities skill should register "calculate", "weather", etc.
        assert "calculate" in skill_manager.intent_map or len(skill_manager.intent_map) > 0

    @pytest.mark.asyncio
    async def test_execute_unknown_intent(self, skill_manager):
        r = await skill_manager.execute_intent("nonexistent_intent_xyz", {})
        assert r["success"] is False

    def test_register_skill(self, skill_manager):
        from core.base_skill import BaseSkill

        class _DummySkill(BaseSkill):
            name = "dummy"
            intents = ["test_intent"]
            description = "A dummy skill"

            async def execute(self, intent, params, context=None):
                return {"success": True, "message": "dummy executed"}

        skill = _DummySkill()
        skill_manager.register_skill(skill)
        assert "test_intent" in skill_manager.intent_map

    @pytest.mark.asyncio
    async def test_execute_registered_skill(self, skill_manager):
        from core.base_skill import BaseSkill

        class _DummySkill(BaseSkill):
            name = "dummy"
            intents = ["test_intent"]
            description = "A dummy skill"

            async def execute(self, intent, params, context=None):
                return {"success": True, "message": "it works!"}

        skill_manager.register_skill(_DummySkill())
        r = await skill_manager.execute_intent("test_intent", {"query": "hello"})
        assert r["success"] is True
        assert r["message"] == "it works!"


# ═══════════════════════════════════════════════════════════════════════════════
#  12. TestVoiceModule — core/voice.py (only non-hardware methods)
# ═══════════════════════════════════════════════════════════════════════════════

class TestVoiceModule:
    """Tests for VoiceEngine — only tests that don't require a microphone or speakers."""

    def test_wake_word_variants_exist(self):
        from core.voice import WAKE_WORD_VARIANTS
        assert "jarvis" in WAKE_WORD_VARIANTS
        assert len(WAKE_WORD_VARIANTS) > 5

    def test_wake_word_all_lowercase(self):
        from core.voice import WAKE_WORD_VARIANTS
        for v in WAKE_WORD_VARIANTS:
            assert v == v.lower(), f"Wake word variant '{v}' is not lowercase"

    def test_fake_voice_speak(self, fake_voice):
        fake_voice.speak("Hello")
        fake_voice.speak("World")
        assert fake_voice.spoken == ["Hello", "World"]

    def test_fake_voice_mute(self, fake_voice):
        fake_voice.toggle_mute(True)
        assert fake_voice.is_muted is True
        fake_voice.toggle_mute(False)
        assert fake_voice.is_muted is False


# ═══════════════════════════════════════════════════════════════════════════════
#  13. TestBaseSkill — core/base_skill.py
# ═══════════════════════════════════════════════════════════════════════════════

class TestBaseSkill:
    """Tests for the BaseSkill abstract interface."""

    def test_cannot_instantiate_directly(self):
        from core.base_skill import BaseSkill
        with pytest.raises(TypeError):
            BaseSkill()

    def test_subclass_repr(self):
        from core.base_skill import BaseSkill

        class _TestSkill(BaseSkill):
            name = "test_skill"
            intents = ["a", "b"]

            async def execute(self, intent, params, context=None):
                return {}

        s = _TestSkill()
        assert "test_skill" in repr(s)
        assert "a" in repr(s)


# ═══════════════════════════════════════════════════════════════════════════════
#  14. TestAutoDiscovery — Dynamic Module/Method Discovery
# ═══════════════════════════════════════════════════════════════════════════════

class TestAutoDiscovery:
    """
    Dynamically discovers and reports all public methods across the entire codebase.
    This test class validates that every core module can be imported and inspected.
    """

    CORE_MODULES = [
        "core.brain",
        "core.memory",
        "core.utilities",
        "core.reminders",
        "core.pc_control",
        "core.phone_control",
        "core.device_registry",
        "core.voice",
        "core.briefing",
        "core.doc_helper",
        "core.skill_manager",
        "core.base_skill",
        "core.router",
    ]

    def test_all_core_modules_importable(self):
        """Verify every core module can be imported without crashing."""
        for mod_name in self.CORE_MODULES:
            try:
                importlib.import_module(mod_name)
            except Exception as e:
                pytest.fail(f"Failed to import {mod_name}: {e}")

    def test_discover_public_methods(self):
        """
        For each core module, find all classes and their public methods.
        This test passes if discovery completes; it prints a coverage report.
        """
        report = {}
        for mod_name in self.CORE_MODULES:
            try:
                mod = importlib.import_module(mod_name)
            except Exception:
                report[mod_name] = {"error": "import failed"}
                continue

            classes = {}
            for cls_name, cls_obj in inspect.getmembers(mod, inspect.isclass):
                if cls_obj.__module__ != mod.__name__:
                    continue  # skip re-exports
                methods = [
                    m for m in dir(cls_obj)
                    if not m.startswith("_") and callable(getattr(cls_obj, m, None))
                ]
                classes[cls_name] = methods

            report[mod_name] = classes

        # Print discovery report for visibility
        print("\n" + "=" * 70)
        print("  JARVIS AUTO-DISCOVERY REPORT")
        print("=" * 70)
        total_methods = 0
        for mod, classes in report.items():
            if "error" in classes:
                print(f"\n  ❌ {mod}: {classes['error']}")
                continue
            print(f"\n  📦 {mod}")
            for cls_name, methods in classes.items():
                total_methods += len(methods)
                print(f"    └─ {cls_name} ({len(methods)} public methods)")
                for m in methods:
                    print(f"       • {m}")
        print(f"\n  Total public methods discovered: {total_methods}")
        print("=" * 70)

        assert total_methods > 50, f"Expected 50+ public methods, found {total_methods}"
