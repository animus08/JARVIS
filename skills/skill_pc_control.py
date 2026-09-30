"""
JARVIS Skill: PC Automation & Control
Handles Windows volume, brightness, process management, app launching, screenshot, shutdown, clipboard, app usage.
"""

from core.base_skill import BaseSkill
from typing import Dict, Any


class PcControlSkill(BaseSkill):
    name = "pc_control_skill"
    intents = [
        "pc_control",
        "open_app",
        "volume_control",
        "screenshot",
        "file_search",
        "clipboard",
        "system_info",
        "app_usage"
    ]
    description = "Controls Windows PC OS, volume, apps, process management, clipboard, and screenshots."

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        pc = self.providers.get("pc")
        if not pc:
            return {"success": False, "message": "PC Controller provider not available"}

        target = params.get("target", "laptop")
        action = params.get("action")
        app_name = params.get("app_name")
        query = params.get("query")

        # Route PC Actions
        if intent == "screenshot":
            return pc.take_screenshot()

        elif intent == "open_app":
            if target == "laptop" or not target or target == "null":
                if app_name:
                    return pc.open_app(app_name)
                return {"success": False, "message": "What application should I open?"}

        elif intent == "volume_control":
            if target == "laptop" or target is None or target == "null":
                action_str = str(action or "").lower()
                query_str = str(query or "").lower()
                combined = action_str + " " + query_str

                import re
                level_match = re.search(r'\b(\d+)\b', combined)

                if "max" in combined or "maximum" in combined:
                    return pc.volume_max()
                elif "mute" in combined or "silent" in combined:
                    return pc.volume_mute()
                elif "min" in combined or "zero" in combined:
                    return pc.set_volume_level(0)
                elif level_match:
                    level = int(level_match.group(1))
                    return pc.set_volume_level(level)
                elif "up" in combined or "increase" in combined or "louder" in combined or "higher" in combined:
                    return pc.volume_up(steps=5)
                elif "down" in combined or "decrease" in combined or "lower" in combined or "quieter" in combined:
                    return pc.volume_down(steps=5)
                else:
                    return pc.volume_up(steps=5)

        elif intent == "pc_control":
            if action == "screenshot":
                return pc.take_screenshot()
            elif action == "volume_up":
                return pc.volume_up()
            elif action == "volume_down":
                return pc.volume_down()
            elif action == "mute":
                return pc.volume_mute()
            elif action == "lock":
                return pc.lock_pc()
            elif app_name:
                return pc.open_app(app_name)
            else:
                return {"success": False, "message": f"PC Action '{action}' processed"}

        elif intent == "file_search":
            raw_query = (query or app_name or action or "").strip()
            action_str = str(action or "").lower()
            query_str = str(query or "").lower()
            app_str = str(app_name or "").lower()
            combined = f"{action_str} {query_str} {app_str}".strip().lower()

            # Determine if user wants a FOLDER or a FILE
            is_folder_request = any(w in combined for w in ["folder", "directory", "dir"])

            # Clean the search term — strip command words
            clean_target = raw_query.lower()
            for strip in ["open ", "find ", "show ", "launch ", "search ", "go to ",
                          " folder", " directory", " dir", " file", " please"]:
                clean_target = clean_target.replace(strip, "")
            clean_target = clean_target.strip()

            if not clean_target:
                clean_target = raw_query.strip()

            if is_folder_request:
                return pc.open_folder(clean_target)
            elif clean_target:
                # Try to open by name (searches all drives, auto-opens if single result)
                res = pc.open_file_by_name(clean_target)
                return res
            else:
                return {"success": False, "message": "What file should I search for?"}

        elif intent == "clipboard":
            action_str = str(action or "read").lower()
            if any(w in action_str for w in ["read", "what", "show"]):
                return pc.get_clipboard()
            elif "copy" in action_str:
                content = query or ""
                return pc.set_clipboard(content) if content else pc.copy_selected()
            elif "paste" in action_str:
                return pc.paste_text()
            else:
                return pc.get_clipboard()

        elif intent == "system_info":
            raw_text = str(query or action or "").lower()
            if "process" in raw_text:
                return pc.get_running_processes()
            else:
                return pc.get_system_info()

        elif intent == "app_usage":
            return pc.get_app_usage_summary()

        return {"success": False, "message": f"Unhandled PC intent '{intent}'"}
