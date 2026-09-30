"""
JARVIS Skill: Phone Control (Wireless ADB & Scrcpy)
Handles wireless ADB multi-device control: unlock, app launch, WhatsApp messaging, SMS, calls, battery level, notifications.
"""

from core.base_skill import BaseSkill
from typing import Dict, Any


class PhoneControlSkill(BaseSkill):
    name = "phone_control_skill"
    intents = [
        "unlock_phone",
        "whatsapp",
        "battery",
        "notifications",
        "music_control",
        "open_app"
    ]
    description = "Controls wireless Android smartphones over ADB: unlock, open apps, send WhatsApp messages, check battery, control music."

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        phone = self.providers.get("phone")
        if not phone:
            return {"success": False, "message": "Phone Controller provider not available"}

        target = params.get("target", "phone_1")
        action = params.get("action")
        app_name = params.get("app_name")
        query = params.get("query")

        # Discover devices right before routing ADB commands
        if hasattr(phone, "registry") and phone.registry:
            await phone.registry.discover()

        if intent == "open_app":
            if target in ["phone_1", "phone_2", "phone_3", "all_phones"]:
                if target == "all_phones":
                    return phone.open_app_all_phones(app_name)
                else:
                    return phone.open_app(target, app_name)
            else:
                pc = self.providers.get("pc")
                if pc and hasattr(pc, "open_app") and app_name:
                    return pc.open_app(app_name)
                return {"success": False, "message": f"Could not open '{app_name}' on laptop."}

        elif intent == "unlock_phone":
            if target == "all_phones":
                return phone.unlock_all_phones()
            else:
                return phone.unlock_phone(target)

        elif intent == "whatsapp":
            target_dev = target if (target and target != "null" and target != "laptop") else "phone_1"
            contact = query or ""
            message = action or ""

            if not contact:
                return phone.open_app(target_dev, "whatsapp")
            elif not message:
                return phone.open_whatsapp_contact(target_dev, contact)
            else:
                return phone.send_whatsapp_message(target_dev, contact, message)

        elif intent == "battery":
            if target == "all_phones" or not target or target == "null":
                return phone.get_all_batteries()
            else:
                return phone.get_battery_level(target)

        elif intent == "notifications":
            dev_id = target if (target and target != "null" and target != "laptop") else "phone_1"
            return phone.get_notifications(dev_id)

        elif intent == "music_control":
            action_str = str(action or "play_pause").lower()
            song_name = query or ""
            app = str(app_name or "spotify").lower()
            target_dev = target if (target and target != "null" and target != "laptop") else "phone_1"

            if target == "all_phones":
                return phone.music_all_phones(action_str)
            elif action_str == "play" and song_name:
                if "youtube" in app:
                    return phone.play_song_youtube(target_dev, song_name)
                else:
                    return phone.play_song_spotify(target_dev, song_name)
            elif action_str == "next":
                return phone.music_next(target_dev)
            elif action_str in ["previous", "prev"]:
                return phone.music_previous(target_dev)
            elif action_str in ["play_pause", "pause", "resume", "stop"]:
                return phone.music_play_pause(target_dev)

        return {"success": False, "message": f"Unhandled Phone intent '{intent}'"}
