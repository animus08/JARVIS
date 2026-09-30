"""
JARVIS Skill: Reminders, Alarms, Timers & Notes
Handles creating persistent reminders, countdown timers, and SQLite saved notes.
"""

from core.base_skill import BaseSkill
from typing import Dict, Any


class RemindersSkill(BaseSkill):
    name = "reminders_skill"
    intents = [
        "reminder",
        "timer",
        "note"
    ]
    description = "Manages reminders, alarms, countdown timers, and personal notes."

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        reminders = self.providers.get("reminders")
        if not reminders:
            return {"success": False, "message": "Reminder engine provider not available"}

        action = params.get("action")
        query = params.get("query")

        if intent == "reminder":
            title = query or "Reminder"
            time_str = action or ""
            if not time_str or time_str in ["null", "None"]:
                return {"success": False, "message": "When should I remind you?"}
            return reminders.add_reminder(title, time_str)

        elif intent == "timer":
            import re
            duration = 0
            action_str = str(action or "").lower()
            label = query or "Timer"
            m = re.search(r"(\d+)\s*(minute|min|second|sec|hour|hr)", action_str)
            if m:
                num = int(m.group(1))
                unit = m.group(2)
                if "hour" in unit or "hr" in unit:
                    duration = num * 3600
                elif "min" in unit:
                    duration = num * 60
                else:
                    duration = num

            if duration > 0:
                return reminders.start_timer(duration, label)
            return {"success": False, "message": "How long should the timer be set for?"}

        elif intent == "note":
            action_str = str(action or "save").lower()
            content = query or ""

            if any(w in action_str for w in ["read", "list", "show"]):
                saved_notes = reminders.get_notes(limit=5)
                if saved_notes:
                    notes_text = ". ".join([f"{i+1}: {n['content'][:50]}" for i, n in enumerate(saved_notes)])
                    return {"success": True, "message": f"Your notes: {notes_text}"}
                return {"success": True, "message": "You have no saved notes yet."}
            elif "delete" in action_str:
                saved_notes = reminders.get_notes(limit=1)
                if saved_notes:
                    return reminders.delete_note(saved_notes[0]["id"])
                return {"success": False, "message": "No notes to delete"}
            else:
                if content:
                    return reminders.save_note(content)
                return {"success": False, "message": "What should I note down?"}

        return {"success": False, "message": f"Unhandled Reminders intent '{intent}'"}
