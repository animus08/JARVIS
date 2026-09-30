"""
JARVIS AI System - Utilities Engine
Provides weather, calculator, dictionary, translation, and news capabilities.
Uses free APIs where possible — only weather requires an optional API key.
"""

import re
import math


class UtilitiesEngine:
    """Multi-purpose utility engine for JARVIS."""

    def __init__(self, weather_api_key: str = ""):
        self.weather_api_key = weather_api_key
        self.session = None
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update({"User-Agent": "JARVIS-AI/1.0"})
            print("[UTILITIES] Utilities engine initialized")
        except ImportError:
            print("[UTILITIES] WARNING: requests not installed. Run: pip install requests")

    # ──────────────────────────────────────────────
    #  WEATHER (OpenWeatherMap — free tier)
    # ──────────────────────────────────────────────

    def get_weather(self, city: str) -> dict:
        """Fetch current weather for a city using OpenWeatherMap API."""
        if not self.weather_api_key or self.weather_api_key == "your_openweathermap_api_key_here":
            return {"success": False, "message": "Weather API key not configured. Add WEATHER_API_KEY to your .env file. Get a free key at openweathermap.org"}
        if not self.session:
            return {"success": False, "message": "HTTP client not available"}
        try:
            url = "http://api.openweathermap.org/data/2.5/weather"
            params = {"q": city, "appid": self.weather_api_key, "units": "metric"}
            resp = self.session.get(url, params=params, timeout=10)
            data = resp.json()

            if resp.status_code != 200:
                msg = data.get("message", "City not found")
                return {"success": False, "message": f"Weather error: {msg}"}

            temp = data["main"]["temp"]
            feels_like = data["main"]["feels_like"]
            description = data["weather"][0]["description"]
            humidity = data["main"]["humidity"]
            wind_speed = data["wind"]["speed"]

            message = f"{city.title()}: {temp}°C, {description}. Feels like {feels_like}°C. Humidity {humidity}%"
            print(f"[UTILITIES] Weather fetched: {message}")
            return {
                "success": True,
                "message": message,
                "data": {
                    "city": city, "temp": temp, "feels_like": feels_like,
                    "description": description, "humidity": humidity,
                    "wind_speed": wind_speed
                }
            }
        except Exception as e:
            print(f"[UTILITIES] Weather error: {e}")
            return {"success": False, "message": f"Couldn't fetch weather: {e}"}

    # ──────────────────────────────────────────────
    #  CALCULATOR
    # ──────────────────────────────────────────────

    def calculate(self, expression: str) -> dict:
        """Evaluate a math expression or unit conversion."""
        if not expression:
            return {"success": False, "message": "No expression provided"}

        expr = expression.strip().lower()

        try:
            # Unit conversions
            conversions = {
                r"([\d.]+)\s*km\s*to\s*miles?": lambda m: float(m.group(1)) * 0.621371,
                r"([\d.]+)\s*miles?\s*to\s*km": lambda m: float(m.group(1)) * 1.60934,
                r"([\d.]+)\s*kg\s*to\s*(?:lbs?|pounds?)": lambda m: float(m.group(1)) * 2.20462,
                r"([\d.]+)\s*(?:lbs?|pounds?)\s*to\s*kg": lambda m: float(m.group(1)) * 0.453592,
                r"([\d.]+)\s*(?:celsius|c)\s*to\s*(?:fahrenheit|f)": lambda m: (float(m.group(1)) * 9/5) + 32,
                r"([\d.]+)\s*(?:fahrenheit|f)\s*to\s*(?:celsius|c)": lambda m: (float(m.group(1)) - 32) * 5/9,
                r"([\d.]+)\s*(?:meters?|m)\s*to\s*(?:feet|ft)": lambda m: float(m.group(1)) * 3.28084,
                r"([\d.]+)\s*(?:feet|ft)\s*to\s*(?:meters?|m)": lambda m: float(m.group(1)) * 0.3048,
                r"([\d.]+)\s*(?:liters?|l)\s*to\s*(?:gallons?)": lambda m: float(m.group(1)) * 0.264172,
                r"([\d.]+)\s*(?:gallons?)\s*to\s*(?:liters?|l)": lambda m: float(m.group(1)) * 3.78541,
                r"([\d.]+)\s*(?:inches?|in)\s*to\s*cm": lambda m: float(m.group(1)) * 2.54,
                r"([\d.]+)\s*cm\s*to\s*(?:inches?|in)": lambda m: float(m.group(1)) / 2.54,
            }

            for pattern, calc_fn in conversions.items():
                match = re.search(pattern, expr)
                if match:
                    result = calc_fn(match)
                    result = round(result, 2)
                    print(f"[UTILITIES] Conversion: {expression} = {result}")
                    return {"success": True, "message": f"The answer is {result}", "result": result}

            # Percentage: "X percent of Y"
            match = re.search(r"([\d.]+)\s*(?:percent|%)\s*of\s*([\d.]+)", expr)
            if match:
                x = float(match.group(1))
                y = float(match.group(2))
                result = round(y * x / 100, 2)
                print(f"[UTILITIES] Percentage: {x}% of {y} = {result}")
                return {"success": True, "message": f"The answer is {result}", "result": result}

            # Square root: "square root of X" or "sqrt X"
            match = re.search(r"(?:square root of|sqrt)\s*([\d.]+)", expr)
            if match:
                result = round(math.sqrt(float(match.group(1))), 4)
                return {"success": True, "message": f"The answer is {result}", "result": result}

            # Power: "X to the power of Y" or "X power Y"
            match = re.search(r"([\d.]+)\s*(?:to the power of|power|\^|\*\*)\s*([\d.]+)", expr)
            if match:
                result = round(float(match.group(1)) ** float(match.group(2)), 4)
                return {"success": True, "message": f"The answer is {result}", "result": result}

            # Conversational subtraction: "subtract X from Y" -> "Y - X"
            sub_match = re.search(r"subtract\s+([\d.]+)\s+from\s+([\d.]+)", expr)
            if sub_match:
                x_val = float(sub_match.group(1))
                y_val = float(sub_match.group(2))
                result = round(y_val - x_val, 4)
                print(f"[UTILITIES] Subtraction: {y_val} - {x_val} = {result}")
                return {"success": True, "message": f"The answer is {result}", "result": result}

            # Conversational math: strip leading command verbs
            cleaned_math = re.sub(
                r"^(?:add|calculate|compute|solve|what(?:\s*is|\'s)|how\s+much\s+is)\s+",
                "",
                expr
            )

            # Map verbal words to standard math operators
            math_word_map = [
                (r"\bplus\b", "+"),
                (r"\band\b", "+"),
                (r"\badded to\b", "+"),
                (r"\bminus\b", "-"),
                (r"\bsubtracted by\b", "-"),
                (r"\bsubtract\b", "-"),
                (r"\bmultiplied by\b", "*"),
                (r"\bmultiply by\b", "*"),
                (r"\btimes\b", "*"),
                (r"\binto\b", "*"),
                (r"\bdivided by\b", "/"),
                (r"\bdivide by\b", "/"),
                (r"\bover\b", "/"),
                (r"\bmodulo\b", "%"),
                (r"\bmod\b", "%"),
            ]
            for pat, sym in math_word_map:
                cleaned_math = re.sub(pat, sym, cleaned_math)

            # Remove conversational filler phrases
            fillers = [
                r"\bin this calculator\b", r"\bin calculator\b", r"\bwith calculator\b",
                r"\busing calculator\b", r"\bequals?\b", r"\bplease\b", r"\bfor me\b"
            ]
            for f in fillers:
                cleaned_math = re.sub(f, "", cleaned_math)

            # Only allow valid math characters
            sanitized = re.sub(r"[^0-9+\-*/().%\s]", "", cleaned_math)

            # Clean trailing/standalone dots (speech recognition often adds trailing periods like '8 + 5.')
            sanitized = re.sub(r"(?<!\d)\.|\.(?!\d)", "", sanitized).strip()

            # Clean accidental leading operators (e.g. "+ 8 + 5" -> "8 + 5")
            sanitized = re.sub(r"^[+*/%]+", "", sanitized).strip()

            if not sanitized:
                return {"success": False, "message": "Couldn't parse that expression"}

            # Safe restricted eval
            safe_scope = {
                "__builtins__": None,
                "abs": abs, "round": round, "min": min, "max": max,
                "math": math
            }
            result = eval(sanitized, safe_scope)
            result = round(result, 4) if isinstance(result, float) else result
            print(f"[UTILITIES] Calculated: {expression} ({sanitized}) = {result}")
            return {"success": True, "message": f"The answer is {result}", "result": result}

        except ZeroDivisionError:
            return {"success": False, "message": "Can't divide by zero!"}
        except Exception as e:
            print(f"[UTILITIES] Calculation error: {e}")
            return {"success": False, "message": f"Couldn't calculate that: {e}"}

    # ──────────────────────────────────────────────
    #  DICTIONARY (Free Dictionary API — no key)
    # ──────────────────────────────────────────────

    def define_word(self, word: str) -> dict:
        if not word or not word.strip():
            return {"success": False, "message": "No word provided to define"}

        word = word.strip()

        # First try Free Dictionary API (fast 1.5s timeout for standard English words)
        try:
            import urllib.request
            import urllib.parse
            import json

            url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{urllib.parse.quote(word)}"
            req = urllib.request.Request(url, headers={"User-Agent": "JARVIS/1.0"})
            with urllib.request.urlopen(req, timeout=1.5) as r:
                data = json.loads(r.read())

            if data and isinstance(data, list):
                meanings = data[0].get("meanings", [])
                if meanings:
                    defs = meanings[0].get("definitions", [])
                    if defs:
                        definition = defs[0].get("definition", "")
                        return {
                            "success": True,
                            "message": f"{word}: {definition}",
                            "definition": definition
                        }
        except Exception:
            pass

        # Return success so AI Brain's direct definition is used seamlessly
        return {
            "success": True,
            "message": f"Defined '{word}'",
            "word": word
        }

    # ──────────────────────────────────────────────
    #  TRANSLATION (MyMemory API — free, no key)
    # ──────────────────────────────────────────────

    LANG_MAP = {
        "hindi": "hi", "french": "fr", "spanish": "es", "german": "de",
        "japanese": "ja", "arabic": "ar", "chinese": "zh-CN", "portuguese": "pt",
        "russian": "ru", "italian": "it", "korean": "ko", "urdu": "ur",
        "bengali": "bn", "tamil": "ta", "telugu": "te", "marathi": "mr",
        "gujarati": "gu", "punjabi": "pa", "dutch": "nl", "turkish": "tr",
        "thai": "th", "vietnamese": "vi", "polish": "pl", "swedish": "sv",
    }

    def translate_text(self, text: str, target_lang: str) -> dict:
        """Translate text using MyMemory free translation API."""
        if not text:
            return {"success": False, "message": "No text to translate"}
        if not self.session:
            return {"success": False, "message": "HTTP client not available"}
        try:
            lang_code = self.LANG_MAP.get(target_lang.lower().strip(), target_lang.lower().strip())
            url = "https://api.mymemory.translated.net/get"
            params = {"q": text, "langpair": f"en|{lang_code}"}
            resp = self.session.get(url, params=params, timeout=10)
            data = resp.json()

            translated = data.get("responseData", {}).get("translatedText", "")
            if translated and translated.upper() != text.upper():
                print(f"[UTILITIES] Translated '{text}' to {target_lang}: {translated}")
                return {
                    "success": True,
                    "message": f"Translation: {translated}",
                    "translation": translated
                }
            else:
                return {"success": False, "message": f"Couldn't translate to {target_lang}"}
        except Exception as e:
            print(f"[UTILITIES] Translation error: {e}")
            return {"success": False, "message": f"Translation failed: {e}"}

    # ──────────────────────────────────────────────
    #  NEWS (BBC RSS feed — free, no key)
    # ──────────────────────────────────────────────

    def get_news(self, category: str = "general", country: str = "in") -> dict:
        """Fetch top news headlines from BBC RSS feed (no API key needed)."""
        if not self.session:
            return {"success": False, "message": "HTTP client not available"}
        try:
            # Use BBC RSS feed — always available, no API key
            url = "https://feeds.bbci.co.uk/news/rss.xml"
            resp = self.session.get(url, timeout=10)

            if resp.status_code != 200:
                return {"success": False, "message": "Couldn't fetch news"}

            # Simple XML parsing — extract <title> tags from <item> elements
            import xml.etree.ElementTree as ET
            root = ET.fromstring(resp.text)
            headlines = []
            for item in root.findall(".//item"):
                title = item.find("title")
                if title is not None and title.text:
                    headlines.append(title.text)
                if len(headlines) >= 5:
                    break

            if headlines:
                numbered = ". ".join([f"{i+1}. {h}" for i, h in enumerate(headlines)])
                print(f"[UTILITIES] Fetched {len(headlines)} news headlines")
                return {
                    "success": True,
                    "message": f"Top headlines: {numbered}",
                    "headlines": headlines
                }
            else:
                return {"success": False, "message": "No headlines found"}
        except Exception as e:
            print(f"[UTILITIES] News error: {e}")
            return {"success": False, "message": f"Couldn't fetch news: {e}"}

    def get_news_rss(self, max_headlines: int = 5) -> dict:
        """Fetch top headlines via BBC RSS feed using urllib."""
        try:
            import urllib.request
            import xml.etree.ElementTree as ET

            url = "https://feeds.bbci.co.uk/news/world/rss.xml"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as r:
                content = r.read()

            root = ET.fromstring(content)
            channel = root.find('channel')

            headlines = []
            if channel is not None:
                for item in channel.findall('item')[:max_headlines]:
                    title = item.find('title')
                    if title is not None and title.text:
                        headlines.append(title.text.strip())

            if headlines:
                numbered = ". ".join([f"{i+1}. {h}" for i, h in enumerate(headlines)])
                return {
                    "success": True,
                    "message": f"Top headlines: {numbered}",
                    "headlines": headlines
                }
            else:
                return {"success": False, "message": "Could not fetch headlines"}
        except Exception as e:
            print(f"[UTILITIES] RSS news fetch error: {e}")
            return {"success": False, "message": f"News fetch failed: {e}"}

