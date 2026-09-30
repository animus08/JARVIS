"""
JARVIS AI System - Command Router
Routes parsed AI brain intents to registered plug-and-play skills via SkillManager.
Broadcasts execution results to the UI over WebSocket.
"""

from typing import Dict, Any, Optional
from core.skill_manager import SkillManager
from core.agent_executor import AGENTIC_INTENTS


class CommandRouter:
    """Routes commands from Brain to SkillManager and reports results to UI."""

    def __init__(
        self,
        phone_controller=None,
        pc_controller=None,
        ws_manager=None,
        reminder_engine=None,
        utilities_engine=None,
        doc_helper=None,
        brain=None,
        agent_executor=None,
        memory_engine=None
    ):
        self.phone = phone_controller
        self.pc = pc_controller
        self.ws_manager = ws_manager
        self.reminder_engine = reminder_engine
        self.utilities = utilities_engine
        self.doc_helper = doc_helper
        self.brain = brain
        self.agent_executor = agent_executor
        self.memory = memory_engine

        # Initialize SkillManager with system providers
        self.context_providers = {
            "phone": self.phone,
            "pc": self.pc,
            "reminders": self.reminder_engine,
            "utilities": self.utilities,
            "doc_helper": self.doc_helper,
            "brain": self.brain,
            "ws_manager": self.ws_manager,
            "memory": self.memory
        }

        self.skill_manager = SkillManager(context_providers=self.context_providers)
        self.skill_manager.auto_discover_skills()

    async def route(self, brain_result: dict) -> dict:
        """Processes structured intent and executes the corresponding skill action."""
        intent = brain_result.get("intent")

        # ── Agent Gate: Delegate agentic intents to the LangGraph agent executor ──
        if intent in AGENTIC_INTENTS and self.agent_executor:
            goal = brain_result.get("raw_text") or brain_result.get("query") or brain_result.get("response_text") or ""
            return await self.agent_executor.execute_goal(goal=goal, brain_result=brain_result)

        target = brain_result.get("target")
        action = brain_result.get("action")
        app_name = brain_result.get("app_name")
        query = brain_result.get("query")

        # Fallback target: Default to laptop if target is unspecified/null for PC commands
        if not target or target in ["null", "None"]:
            if intent in ["web_search", "pc_control", "screenshot", "volume_control", "read_screen"]:
                target = "laptop"
            elif intent == "open_app":
                phone_apps = ["whatsapp", "instagram", "camera", "gallery"]
                if app_name and app_name.lower().strip() not in phone_apps:
                    target = "laptop"

        # Update brain_result with resolved target
        brain_result["target"] = target

        # 1. Try routing through SkillManager auto-discovered skills
        if intent in self.skill_manager.intent_map:
            result = await self.skill_manager.execute_intent(intent, brain_result, brain_result)
        elif intent == "general" or intent is None:
            result = {
                "success": True,
                "message": brain_result.get("response_text", "Got it!")
            }
        else:
            result = {
                "success": False,
                "message": f"Intent '{intent}' not routed to any skill"
            }

        # 2. Broadcast result telemetry to 3D UI
        if self.ws_manager:
            await self.ws_manager.broadcast({
                "type": "action_result",
                "intent": intent,
                "success": result.get("success", False),
                "message": result.get("message", ""),
                "target": target
            })

        return result
