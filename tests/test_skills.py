"""
JARVIS Test Suite - Dynamic Skill Discovery & Testing
Automatically discovers every skill in the skills/ directory,
inspects their intents, and validates their execute() method.
"""

import os
import sys
import inspect
import importlib
from unittest.mock import MagicMock, AsyncMock

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.base_skill import BaseSkill


# ═══════════════════════════════════════════════════════════════════════════════
#  Dynamic Skill Discovery Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _discover_skill_classes():
    """Scan skills/ directory and return list of (module_name, class_name, class_obj) tuples."""
    skills_dir = os.path.join(PROJECT_ROOT, "skills")
    discovered = []

    for filename in sorted(os.listdir(skills_dir)):
        if not filename.endswith(".py") or filename.startswith("__"):
            continue
        module_name = f"skills.{filename[:-3]}"
        try:
            mod = importlib.import_module(module_name)
            for cls_name, cls_obj in inspect.getmembers(mod, inspect.isclass):
                if issubclass(cls_obj, BaseSkill) and cls_obj is not BaseSkill:
                    discovered.append((module_name, cls_name, cls_obj))
        except Exception as e:
            print(f"[SKILL TEST] WARNING: Could not import {module_name}: {e}")

    return discovered


SKILL_CLASSES = _discover_skill_classes()


# ═══════════════════════════════════════════════════════════════════════════════
#  Test Class
# ═══════════════════════════════════════════════════════════════════════════════

class TestSkillDiscovery:
    """Tests that all skills in skills/ are valid BaseSkill subclasses."""

    def test_skills_discovered(self):
        """At least one skill should be found in skills/ directory."""
        assert len(SKILL_CLASSES) > 0, "No skills discovered in skills/ directory"
        print(f"\n  Discovered {len(SKILL_CLASSES)} skill classes:")
        for mod, cls_name, cls_obj in SKILL_CLASSES:
            print(f"    • {cls_name} from {mod}")

    @pytest.mark.parametrize(
        "mod_name, cls_name, cls_obj",
        SKILL_CLASSES,
        ids=[c[1] for c in SKILL_CLASSES]
    )
    def test_skill_has_name(self, mod_name, cls_name, cls_obj):
        """Every skill must have a non-empty 'name' attribute."""
        assert hasattr(cls_obj, "name"), f"{cls_name} missing 'name'"
        assert cls_obj.name and cls_obj.name != "base_skill", f"{cls_name} has default/empty name"

    @pytest.mark.parametrize(
        "mod_name, cls_name, cls_obj",
        SKILL_CLASSES,
        ids=[c[1] for c in SKILL_CLASSES]
    )
    def test_skill_has_intents(self, mod_name, cls_name, cls_obj):
        """Every skill must declare at least one intent."""
        assert hasattr(cls_obj, "intents"), f"{cls_name} missing 'intents'"
        assert len(cls_obj.intents) > 0, f"{cls_name} has no intents"

    @pytest.mark.parametrize(
        "mod_name, cls_name, cls_obj",
        SKILL_CLASSES,
        ids=[c[1] for c in SKILL_CLASSES]
    )
    def test_skill_has_execute(self, mod_name, cls_name, cls_obj):
        """Every skill must implement an execute() method."""
        assert hasattr(cls_obj, "execute"), f"{cls_name} missing 'execute' method"
        assert callable(getattr(cls_obj, "execute")), f"{cls_name}.execute is not callable"

    @pytest.mark.parametrize(
        "mod_name, cls_name, cls_obj",
        SKILL_CLASSES,
        ids=[c[1] for c in SKILL_CLASSES]
    )
    def test_skill_instantiates_with_providers(self, mod_name, cls_name, cls_obj):
        """Skill should instantiate cleanly with mock context providers."""
        providers = {
            "pc": MagicMock(),
            "phone": MagicMock(),
            "reminders": MagicMock(),
            "utilities": MagicMock(),
            "brain": MagicMock(),
            "ws_manager": MagicMock(),
            "doc_helper": MagicMock(),
        }
        try:
            instance = cls_obj(context_providers=providers)
            assert instance is not None
            assert instance.name == cls_obj.name
        except Exception as e:
            pytest.fail(f"{cls_name} failed to instantiate: {e}")

    @pytest.mark.parametrize(
        "mod_name, cls_name, cls_obj",
        SKILL_CLASSES,
        ids=[c[1] for c in SKILL_CLASSES]
    )
    def test_skill_repr(self, mod_name, cls_name, cls_obj):
        """Skill __repr__ should be meaningful."""
        instance = cls_obj(context_providers={})
        r = repr(instance)
        assert cls_obj.name in r


class TestSkillExecution:
    """Tests that each skill handles its declared intents without crashing."""

    @pytest.fixture
    def mock_providers(self):
        """Provide mock providers that return safe default dicts."""
        mock_utils = MagicMock()
        mock_utils.calculate.return_value = {"success": True, "message": "13", "result": 13}
        mock_utils.get_weather.return_value = {"success": False, "message": "No API key"}
        mock_utils.get_news.return_value = {"success": True, "message": "Top headlines", "headlines": ["News 1"]}
        mock_utils.define_word.return_value = {"success": True, "message": "python: a snake"}
        mock_utils.translate_text.return_value = {"success": True, "message": "Translation: hola"}

        mock_pc = MagicMock()
        mock_pc.open_app.return_value = {"success": True, "message": "Opened app"}
        mock_pc.open_file_by_name.return_value = {"success": True, "message": "Opened file"}
        mock_pc.open_folder.return_value = {"success": True, "message": "Opened folder"}
        mock_pc.web_search.return_value = {"success": True, "message": "Searching"}
        mock_pc.open_youtube_search.return_value = {"success": True, "message": "Searching YouTube"}
        mock_pc.take_screenshot.return_value = {"success": True, "message": "Screenshot taken"}
        mock_pc.volume_up.return_value = {"success": True, "message": "Volume up"}
        mock_pc.volume_down.return_value = {"success": True, "message": "Volume down"}
        mock_pc.volume_mute.return_value = {"success": True, "message": "Muted"}
        mock_pc.volume_max.return_value = {"success": True, "message": "Volume max"}
        mock_pc.set_volume_level.return_value = {"success": True, "message": "Volume set"}
        mock_pc.lock_pc.return_value = {"success": True, "message": "Locked"}
        mock_pc.get_system_info.return_value = {"success": True, "message": "CPU 25%", "data": {}}
        mock_pc.read_screen.return_value = {"success": True, "message": "Screen text"}
        mock_pc.get_clipboard.return_value = {"success": True, "message": "Clipboard text"}
        mock_pc.set_clipboard.return_value = {"success": True, "message": "Clipboard set"}
        mock_pc.copy_selected.return_value = {"success": True, "message": "Copied"}
        mock_pc.paste_text.return_value = {"success": True, "message": "Pasted"}
        mock_pc.get_running_processes.return_value = {"success": True, "message": "Processes", "data": []}
        mock_pc.get_app_usage_summary.return_value = {"success": True, "message": "Usage", "data": {}}
        mock_pc.search_files.return_value = {"success": True, "message": "Found file", "files": ["test.txt"]}
        mock_pc.screenshot_for_analysis.return_value = "base64data"

        mock_phone = MagicMock()
        mock_phone.registry = MagicMock()
        mock_phone.registry.discover = AsyncMock(return_value=[])
        mock_phone.unlock_phone.return_value = {"success": True, "message": "Unlocked"}
        mock_phone.unlock_all_phones.return_value = {"success": True, "message": "All unlocked"}
        mock_phone.open_app.return_value = {"success": True, "message": "App opened"}
        mock_phone.open_app_all_phones.return_value = {"success": True, "message": "All opened"}
        mock_phone.open_whatsapp_contact.return_value = {"success": True, "message": "WhatsApp contact opened"}
        mock_phone.send_whatsapp_message.return_value = {"success": True, "message": "WhatsApp sent"}
        mock_phone.get_all_batteries.return_value = {"success": True, "message": "Batteries: 80%"}
        mock_phone.get_battery_level.return_value = {"success": True, "message": "80%", "level": 80}
        mock_phone.get_battery.return_value = {"success": True, "message": "80%", "level": 80}
        mock_phone.get_notifications.return_value = {"success": True, "message": "No notifications"}
        mock_phone.music_all_phones.return_value = {"success": True, "message": "Music all"}
        mock_phone.play_song_youtube.return_value = {"success": True, "message": "Playing YouTube"}
        mock_phone.play_song_spotify.return_value = {"success": True, "message": "Playing Spotify"}
        mock_phone.music_next.return_value = {"success": True, "message": "Next track"}
        mock_phone.music_previous.return_value = {"success": True, "message": "Previous track"}
        mock_phone.music_play_pause.return_value = {"success": True, "message": "Play/Pause"}
        mock_phone.set_volume.return_value = {"success": True, "message": "Volume set"}
        mock_phone.take_screenshot.return_value = {"success": True, "message": "Screenshot"}

        mock_reminders = MagicMock()
        mock_reminders.add_reminder.return_value = {"success": True, "message": "Reminder set"}
        mock_reminders.start_timer.return_value = {"success": True, "message": "Timer set"}
        mock_reminders.save_note.return_value = {"success": True, "message": "Note saved"}
        mock_reminders.get_notes.return_value = [{"id": 1, "title": "Test", "content": "Content"}]

        mock_brain = MagicMock()
        mock_brain.analyze_image = AsyncMock(return_value="Screen shows a browser")

        return {
            "pc": mock_pc,
            "phone": mock_phone,
            "reminders": mock_reminders,
            "utilities": mock_utils,
            "brain": mock_brain,
            "ws_manager": MagicMock(),
            "doc_helper": MagicMock(),
        }

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "mod_name, cls_name, cls_obj",
        SKILL_CLASSES,
        ids=[c[1] for c in SKILL_CLASSES]
    )
    async def test_execute_each_intent(self, mod_name, cls_name, cls_obj, mock_providers):
        """
        For each skill, call execute() with each of its declared intents.
        We expect either a valid result dict or a graceful failure — never an unhandled crash.
        """
        instance = cls_obj(context_providers=mock_providers)

        for intent in cls_obj.intents:
            params = {
                "intent": intent,
                "target": "laptop",
                "action": "test_action",
                "app_name": "notepad",
                "query": "test query",
                "response_text": "Test response",
            }

            try:
                result = await instance.execute(intent, params, context=params)
                assert isinstance(result, dict), f"{cls_name}.execute({intent}) should return a dict"
                assert "success" in result or "message" in result, \
                    f"{cls_name}.execute({intent}) dict missing 'success' or 'message'"
            except Exception as e:
                pytest.fail(f"{cls_name}.execute({intent}) raised: {e}")


class TestEmailSkillSpecific:
    """Dedicated tests for EmailSkill Chrome profile detection, contact resolution, and send flow."""

    @pytest.mark.asyncio
    async def test_email_skill_resolves_contact_and_profile(self):
        from skills.skill_email import EmailSkill

        mock_pc = MagicMock()
        mock_pc.compose_gmail.return_value = {"success": True, "message": "Drafted"}
        mock_pc.send_active_gmail.return_value = {"success": True, "message": "Sent"}

        mock_memory = MagicMock()
        mock_memory.get_memory.return_value = None

        providers = {
            "pc": mock_pc,
            "memory": mock_memory
        }

        skill = EmailSkill(context_providers=providers)

        # 1. Test draft creation with 'college' and 'Poorvi'
        context = {"raw_text": "Jarvis send an email to Poorvi from my college account regarding presentation"}
        params = {"intent": "send_email", "action": "Poorvi", "query": "presentation"}

        res = await skill.execute("send_email", params, context=context)
        assert res["success"] is True
        mock_pc.compose_gmail.assert_called_once()
        args, kwargs = mock_pc.compose_gmail.call_args
        assert kwargs["recipient"] == "poorvi0606@gmail.com"
        assert kwargs["profile_name"] == "college"
        assert "Presentation" in kwargs["subject"]

        # 2. Test send confirmation
        send_context = {"raw_text": "send it"}
        res_send = await skill.execute("send_email", {}, context=send_context)
        assert res_send["success"] is True
        mock_pc.send_active_gmail.assert_called_once()

