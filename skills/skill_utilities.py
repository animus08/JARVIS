"""
JARVIS Skill: Utilities & Info Retrieval
Handles weather forecasts, news updates, math calculations, dictionary definitions, language translation, and web search.
"""

from core.base_skill import BaseSkill
from typing import Dict, Any


class UtilitiesSkill(BaseSkill):
    name = "utilities_skill"
    intents = [
        "weather",
        "news",
        "calculate",
        "define",
        "translate",
        "web_search"
    ]
    description = "Handles weather, news, math calculations, definitions, translations, and web searches."

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        utilities = self.providers.get("utilities")
        pc = self.providers.get("pc")
        phone = self.providers.get("phone")

        target = params.get("target", "laptop")
        action = params.get("action")
        query = params.get("query")

        if intent == "weather":
            if utilities:
                city = query or "your city"
                return utilities.get_weather(city)
            return {"success": False, "message": "Utilities engine not active"}

        elif intent == "news":
            if utilities:
                return utilities.get_news()
            return {"success": False, "message": "Utilities engine not active"}

        elif intent == "calculate":
            if utilities:
                expression = query or action or ""
                return utilities.calculate(expression)
            return {"success": False, "message": "Utilities engine not active"}

        elif intent == "define":
            if utilities:
                word = query or ""
                return utilities.define_word(word)
            return {"success": False, "message": "Utilities engine not active"}

        elif intent == "translate":
            if utilities:
                text = query or ""
                lang = action or "hindi"
                return utilities.translate_text(text, lang)
            return {"success": False, "message": "Utilities engine not active"}

        elif intent == "web_search":
            import urllib.parse
            query_str = query.lower() if query else ""

            if "youtube" in query_str:
                clean_query = query_str.replace("youtube", "").replace("search", "").replace("for", "").replace("open", "").replace("play", "").replace("on", "").strip()
                url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(clean_query if clean_query else query_str)}"
                is_youtube = True
            else:
                url = f"https://www.google.com/search?q={urllib.parse.quote(query_str)}"
                is_youtube = False

            if target == "laptop" or not target or target == "null":
                if pc:
                    return pc.open_youtube_search(query_str) if is_youtube else pc.web_search(query_str)
                return {"success": False, "message": "PC controller not available"}
            elif target in ["phone_1", "phone_2", "phone_3", "all_phones"] and phone:
                return phone.open_url_all_phones(url) if target == "all_phones" else phone.open_url(target, url)
            else:
                if pc:
                    return pc.open_youtube_search(query_str) if is_youtube else pc.web_search(query_str)
                return {"success": False, "message": "Search destination unavailable"}

        return {"success": False, "message": f"Unhandled Utilities intent '{intent}'"}
