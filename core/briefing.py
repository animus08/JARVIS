"""
JARVIS AI System - Briefing & Proactive Engine
Provides daily briefings (greetings, date, reminders, weather, news)
and contextual proactive suggestions.
"""

import random
from datetime import datetime


class BriefingEngine:
    """Manages daily briefings and proactive user suggestions."""

    def __init__(self, reminder_engine, utilities_engine, memory_engine, weather_api_key=""):
        self.reminders = reminder_engine
        self.utilities = utilities_engine
        self.memory = memory_engine
        self.weather_api_key = weather_api_key
        print("[BRIEFING] Briefing engine initialized")

    def get_greeting(self) -> str:
        hour = datetime.now().hour
        if 5 <= hour < 12:
            return "Good morning"
        elif 12 <= hour < 17:
            return "Good afternoon"
        elif 17 <= hour < 21:
            return "Good evening"
        else:
            return "Hey"

    def get_user_name(self) -> str:
        if self.memory:
            name = self.memory.get_memory("user_name")
            return name or "there"
        return "there"

    async def get_daily_briefing(self, include_weather: bool = True, include_news: bool = False, city: str = None) -> str:
        parts = []

        # Greeting
        greeting = self.get_greeting()
        name = self.get_user_name()
        parts.append(f"{greeting}, {name}!")

        # Date
        now = datetime.now()
        date_str = now.strftime("%A, %B %d")
        parts.append(f"Today is {date_str}.")

        # Reminders
        if self.reminders:
            today_reminders = self.reminders.get_all_reminders()
            if today_reminders:
                count = len(today_reminders)
                next_reminder = today_reminders[0]
                parts.append(
                    f"You have {count} reminder{'s' if count > 1 else ''} today. "
                    f"Next: {next_reminder['title']}."
                )
            else:
                parts.append("No reminders for today.")

        # Weather
        if include_weather and self.utilities and self.weather_api_key and city:
            weather = self.utilities.get_weather(city)
            if weather.get("success"):
                parts.append(weather["message"])

        # News
        if include_news and self.utilities:
            news = self.utilities.get_news_rss(max_headlines=3)
            if news.get("success") and news.get("headlines"):
                top3 = ". ".join(news["headlines"][:3])
                parts.append(f"Top news: {top3}")

        return " ".join(parts)

    def get_proactive_suggestion(self, last_intent: str) -> str:
        """Return a contextual proactive suggestion."""
        suggestions = {
            "open_app": [
                "By the way, you have {count} pending reminders.",
                "Don't forget to check your notes.",
            ],
            "web_search": [
                "Want me to save these search results as a note?",
            ],
            "screenshot": [
                "Screenshot saved! Should I open the folder?",
            ],
            "unlock_phone": [
                "Phones unlocked! Battery is at {battery}%.",
            ],
            "general": [
                "Anything else you need?",
                "Let me know if you need anything.",
            ]
        }

        intent_suggestions = suggestions.get(last_intent, suggestions["general"])
        suggestion = random.choice(intent_suggestions)

        # Fill in dynamic values
        if "{count}" in suggestion and self.reminders:
            count = len(self.reminders.get_all_reminders())
            if count == 0:
                return ""
            suggestion = suggestion.replace("{count}", str(count))

        if "{battery}" in suggestion:
            return ""  # Skip if no battery data

        return suggestion
