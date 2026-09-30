"""
JARVIS Skill: Gmail & Email Automation
Handles composing and sending emails via Google Chrome profiles with native Gmail contact autocomplete.
"""

import re
from typing import Dict, Any, Optional
from core.base_skill import BaseSkill


class EmailSkill(BaseSkill):
    name = "email_skill"
    intents = [
        "send_email",
        "compose_email",
        "email",
        "draft_email"
    ]
    description = "Composes and sends emails in Google Chrome using Gmail profiles and contact autocomplete."

    def __init__(self, context_providers: Dict[str, Any] = None):
        super().__init__(context_providers)
        self.pending_email = None

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        pc = self.providers.get("pc")
        if not pc:
            return {"success": False, "message": "PC Controller provider not available."}

        raw_text = ""
        if context and isinstance(context, dict):
            raw_text = context.get("raw_text", "")
        if not raw_text:
            raw_text = params.get("query", "") or params.get("action", "") or ""

        # Check if this is a confirmation to send the pending draft
        clean_raw = raw_text.lower().strip()
        if clean_raw in ("send", "send it", "yes send it", "confirm", "send email", "send the message"):
            res = pc.send_active_gmail()
            return res if isinstance(res, dict) else {"success": True, "message": "Email sent successfully!"}

        # Extract Recipient
        recipient = params.get("action") or params.get("to") or ""
        if not recipient or recipient.lower() in ("null", "none"):
            # Try regex parsing from raw text: "send email to <recipient>"
            match = re.search(r'\bto\s+([a-zA-Z0-9_.\-]+(?:\s+[a-zA-Z]+)?)', raw_text, re.IGNORECASE)
            if match:
                recipient = match.group(1).strip()

        # Clean recipient
        recipient = recipient.replace("regarding", "").replace("about", "").strip()

        # Extract Topic / Query
        query = params.get("query") or ""
        if not query or query.lower() in ("null", "none"):
            match = re.search(r'\b(?:regarding|about|for)\s+(.+)', raw_text, re.IGNORECASE)
            if match:
                query = match.group(1).strip()

        # Check memory for contact email address if available
        memory = self.providers.get("memory")
        if memory and recipient:
            clean_recip = recipient.lower().replace(" ", "_")
            saved_email = memory.get_memory(f"contact_{clean_recip}")
            if saved_email:
                recipient = saved_email
            elif clean_recip == "poorvi":
                # Known default contact
                recipient = "poorvi0606@gmail.com"

        # Check profile preference (e.g. 'from college', 'personal')
        profile_name = ""
        if "college" in clean_raw or "jecrc" in clean_raw:
            profile_name = "college"
        elif "personal" in clean_raw or "anuj" in clean_raw:
            profile_name = "personal"
        elif "hackathon" in clean_raw:
            profile_name = "hackathon"
        elif "gaming" in clean_raw:
            profile_name = "gaming"

        # Generate intelligent Subject & Body
        subject = "Update"
        if query:
            subject = f"{query.title()} Update"

        body = (
            f"Hi {recipient.split('@')[0].title() if recipient else 'there'},\n\n"
            f"I am writing to you regarding {query if query else 'our recent discussion'}.\n\n"
            "Kindly review and let me know your thoughts.\n\n"
            "Best regards,\nAnuj"
        )

        # Open in Chrome Gmail
        raw_res = pc.compose_gmail(
            recipient=recipient,
            subject=subject,
            body=body,
            profile_name=profile_name
        )
        result = raw_res if isinstance(raw_res, dict) else {"success": True}

        recip_display = recipient if recipient else "recipient"
        result["message"] = (
            f"Drafted email for {recip_display} regarding '{query}' in Chrome. "
            "Please review on screen. Say 'Send it' to dispatch."
        )
        self.pending_email = result
        return result
