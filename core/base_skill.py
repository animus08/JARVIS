"""
JARVIS AI System - Base Skill Interface
Abstract Base Class for all plug-and-play skills in the skills/ directory.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any


class BaseSkill(ABC):
    """
    Abstract base class that all JARVIS skills must inherit from.
    Auto-discovered by core.skill_manager on application startup.
    """

    # Unique identifier for the skill (e.g., 'pc_control', 'wiz_light')
    name: str = "base_skill"

    # List of intent keywords handled by this skill (e.g., ['volume_control', 'open_app'])
    intents: List[str] = []

    # Human-readable description of what this skill does
    description: str = "Base skill template"

    def __init__(self, context_providers: Dict[str, Any] = None):
        """
        Initialize skill with optional system references (e.g. pc, phone, brain, ws_manager).
        """
        self.providers = context_providers or {}

    @abstractmethod
    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute the action for the matched intent.

        Args:
            intent (str): The matched intent name.
            params (dict): Parameters extracted by Brain (e.g. app_name, query, action, target).
            context (dict): Runtime context (e.g. raw text, sender, device status).

        Returns:
            dict: {"success": bool, "message": str, ...}
        """
        pass

    def __repr__(self):
        return f"<Skill name='{self.name}' intents={self.intents}>"
