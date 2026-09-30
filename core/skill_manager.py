"""
JARVIS AI System - Auto-Discovery Skill Manager
Scans the skills/ directory at startup, dynamically imports skills, and routes intents.
"""

import os
import sys
import importlib
import inspect
from typing import Dict, Any, Optional
from core.base_skill import BaseSkill


class SkillManager:
    """
    Manages auto-discovery, registration, and execution of modular skills.
    """

    def __init__(self, context_providers: Optional[Dict[str, Any]] = None):
        self.providers = context_providers or {}
        self.skills: Dict[str, BaseSkill] = {}         # skill_name -> skill_instance
        self.intent_map: Dict[str, BaseSkill] = {}     # intent_name -> skill_instance

    def register_skill(self, skill_instance: BaseSkill):
        """Register a single skill instance and map its intents."""
        self.skills[skill_instance.name] = skill_instance
        for intent in skill_instance.intents:
            self.intent_map[intent] = skill_instance
            print(f"[SKILL MANAGER] Registered Intent '{intent}' -> {skill_instance.name}")

    def auto_discover_skills(self, skills_dir: Optional[str] = None):
        """
        Dynamically scans skills_dir (default: 'skills/') and imports all BaseSkill subclasses.
        """
        if not skills_dir:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            skills_dir = os.path.join(project_root, "skills")

        if not os.path.exists(skills_dir):
            os.makedirs(skills_dir, exist_ok=True)
            print(f"[SKILL MANAGER] Created skills directory at {skills_dir}")
            return

        # Ensure project root is in sys.path
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)

        print(f"[SKILL MANAGER] Scanning skills directory: {skills_dir}")

        for filename in os.listdir(skills_dir):
            if filename.endswith(".py") and not filename.startswith("__"):
                module_name = f"skills.{filename[:-3]}"
                try:
                    # Reload or import module
                    if module_name in sys.modules:
                        module = importlib.reload(sys.modules[module_name])
                    else:
                        module = importlib.import_module(module_name)

                    # Inspect classes in module
                    for cls_name, cls_obj in inspect.getmembers(module, inspect.isclass):
                        if issubclass(cls_obj, BaseSkill) and cls_obj is not BaseSkill:
                            # Instantiate skill with context providers
                            skill_instance = cls_obj(context_providers=self.providers)
                            self.register_skill(skill_instance)
                            print(f"[SKILL MANAGER] Loaded skill: {cls_name} ({skill_instance.name})")
                except Exception as e:
                    print(f"[SKILL MANAGER] ERROR loading module '{module_name}': {e}")

    async def execute_intent(self, intent: str, params: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Finds the skill responsible for `intent` and executes it.
        """
        skill = self.intent_map.get(intent)
        if not skill:
            return {
                "success": False,
                "message": f"No skill registered for intent '{intent}'",
                "intent": intent
            }

        try:
            result = await skill.execute(intent, params, context or {})
            if isinstance(result, dict):
                result.setdefault("intent", intent)
            return result
        except Exception as e:
            print(f"[SKILL MANAGER] Exception executing intent '{intent}' on skill '{skill.name}': {e}")
            return {
                "success": False,
                "message": f"Skill execution error: {e}",
                "intent": intent
            }
