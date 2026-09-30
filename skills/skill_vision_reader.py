"""
JARVIS Skill: Screen Vision AI & OCR Reader
Captures the desktop screen and uses Vision AI (OpenRouter / Groq) to analyze and explain what is visible.
"""

import os
import base64
import asyncio
from core.base_skill import BaseSkill
from typing import Dict, Any


class VisionReaderSkill(BaseSkill):
    name = "vision_reader_skill"
    intents = [
        "read_screen",
        "screen_vision",
        "explain_screen",
        "analyze_screen",
        "screen_analysis"
    ]
    description = "Captures desktop screen and uses Vision AI to explain what is currently displayed on screen."

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        pc = self.providers.get("pc")
        brain = self.providers.get("brain")
        voice = self.providers.get("voice")

        if not pc:
            return {"success": False, "message": "PC Controller provider not available"}

        # Step 1: Voice Announcement - Analyzing
        if voice:
            voice.speak("Analyzing that.")

        # Step 2: Take desktop screenshot
        screenshot_res = pc.take_screenshot()
        image_path = screenshot_res.get("filepath") or screenshot_res.get("path")
        if not screenshot_res.get("success") or not image_path:
            return {"success": False, "message": "Failed to capture desktop screenshot for vision analysis."}

        # Step 2 Voice Announcement - Screenshot Captured
        if voice:
            voice.speak("Screenshot captured and saved in screenshot folder.")

        # Step 3: Encode image as base64 for Vision API
        try:
            with open(image_path, "rb") as image_file:
                b64_image = base64.b64encode(image_file.read()).decode("utf-8")
        except Exception as e:
            print(f"[VISION SKILL] Base64 encoding error: {e}")
            b64_image = None

        # Step 3 Voice Announcement - Result Shortly
        if voice:
            voice.speak("Your results will be present shortly.")

        # Step 4: Pass base64 image to Brain Vision AI
        if b64_image and brain and hasattr(brain, "analyze_image"):
            prompt = params.get("query") or "Describe what is currently visible on this desktop screen. Mention active applications, video, or music playing if visible. Keep under 3 sentences."
            vision_result = await brain.analyze_image(b64_image, prompt)

            if isinstance(vision_result, dict):
                text_res = vision_result.get("response_text") or vision_result.get("message")
            else:
                text_res = str(vision_result)

            if text_res and not text_res.startswith("Error") and not "not available" in text_res.lower():
                # Step 4 Voice Announcement - Speak Full Result Out Loud
                if voice:
                    voice.speak(text_res)
                return {
                    "success": True,
                    "message": text_res,
                    "filepath": image_path,
                    "vision_text": text_res
                }

        # 4. Fallback to PC Tesseract OCR if Vision API is offline
        ocr_result = pc.read_screen()
        if voice and ocr_result.get("message"):
            voice.speak(ocr_result["message"])
        return ocr_result
