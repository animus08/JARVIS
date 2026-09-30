"""
JARVIS Skill: Native Chrome Gmail Multi-Profile Automation
Handles composing and sending emails via Google Chrome profiles with native contact autocomplete,
spoken email resolution, intelligent drafting, and voice confirmation sending.
"""

import re
from typing import Dict, Any, Optional
from core.base_skill import BaseSkill


def _normalize_spoken_email(text: str) -> str:
    """Normalizes speech-to-text email representations into a clean email string."""
    if not text:
        return ""
    s = text.lower().strip()
    # Handle hyphenated letter spellings like p-o-o-r-v-i-0-6-0-6
    s = s.replace("-", "")
    # Word to symbol / digit replacements
    replacements = {
        " at the rate ": "@",
        " at the rate": "@",
        " at rate ": "@",
        " at ": "@",
        " dot ": ".",
        " dot": ".",
        "dot ": ".",
        "zero": "0",
        "one": "1",
        "two": "2",
        "three": "3",
        "four": "4",
        "five": "5",
        "six": "6",
        "seven": "7",
        "eight": "8",
        "nine": "9",
        "gmail.com": "gmail.com",
        "gmail dot com": "gmail.com",
        "mail.com": "gmail.com",
    }
    for old, new in replacements.items():
        s = s.replace(old, new)
    # Remove any stray spaces inside an email-like string
    s = re.sub(r'\s+', '', s)
    return s


class EmailSkill(BaseSkill):
    name = "email_skill"
    intents = [
        "send_email",
        "compose_email",
        "email",
        "draft_email"
    ]
    description = "Composes and sends emails in Google Chrome using authenticated profiles and contact autocomplete."

    def __init__(self, context_providers: Dict[str, Any] = None):
        super().__init__(context_providers)
        self.draft_state = {
            "recipient": "",
            "subject": "",
            "body": "",
            "profile": "",
            "waiting_for": None
        }

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        pc = self.providers.get("pc")
        if not pc:
            return {"success": False, "message": "PC Controller provider not available."}

        raw_text = ""
        if context and isinstance(context, dict):
            raw_text = context.get("raw_text", "")
        if not raw_text:
            raw_text = params.get("query", "") or params.get("action", "") or ""

        clean_raw = raw_text.lower().strip()

        # ── 1. SEND CONFIRMATION GATE ──
        send_phrases = (
            "send", "send it", "yes send it", "confirm", "send email", 
            "send the email", "send this email", "send the message", "dispatch", 
            "shoot it", "send the email you just created", "send it right now", "send now"
        )
        is_send = False
        for p in send_phrases:
            if clean_raw == p or clean_raw.startswith(p) or f" {p}" in clean_raw:
                if not re.search(r'\bsend\s+(?:an\s+)?email\s+to\b', clean_raw):
                    is_send = True
                    break

        if is_send:
            res = pc.send_active_gmail()
            self.draft_state = {"recipient": "", "subject": "", "body": "", "profile": "", "waiting_for": None}
            return res if isinstance(res, dict) else {"success": True, "message": "Email sent successfully!"}

        # ── 2. DETECT CHROME PROFILE SELECTION ──
        # Dynamic profile detection from speech
        if any(w in clean_raw for w in ("college", "university", "campus", "edu", "school", "faculty", "academic", "student")):
            profile_name = "college"
        elif any(w in clean_raw for w in ("work", "office", "business", "company")):
            profile_name = "work"
        elif any(w in clean_raw for w in ("personal", "primary", "private")):
            profile_name = "personal"
        else:
            m_prof = re.search(r'\b(?:from|using|with)\s+(?:my\s+)?([a-zA-Z0-9_.\-]+)\s+(?:account|profile|id|email)\b', raw_text, re.IGNORECASE)
            if m_prof:
                profile_name = m_prof.group(1).strip()

        if profile_name:
            self.draft_state["profile"] = profile_name

        # ── 3. EXTRACT RECIPIENT ──
        recipient = params.get("action") or params.get("to") or ""
        if not recipient or recipient.lower() in ("null", "none"):
            # Check regex: "send email to <recipient>"
            match = re.search(r'\bto\s+([a-zA-Z0-9_.\-]+(?:\s+[a-zA-Z]+)?)', raw_text, re.IGNORECASE)
            if match:
                recipient = match.group(1).strip()

        # Clean recipient string
        recipient = recipient.replace("regarding", "").replace("about", "").replace("for", "").strip()

        clean_recip = recipient.lower().replace(" ", "_")
        display_name = recipient.title() if recipient else ""
        if "@" in recipient:
            display_name = recipient.split("@")[0].title()

        # Check memory engine for saved contact dynamically
        memory = self.providers.get("memory")
        if memory and recipient and "@" not in recipient:
            saved_email = memory.get_memory(f"contact_{clean_recip}")
            if saved_email:
                recipient = saved_email

        if recipient:
            self.draft_state["recipient"] = recipient

        # ── 4. EXTRACT TOPIC / QUERY ──
        query = params.get("query") or ""
        if not query or query.lower() in ("null", "none"):
            match = re.search(r'\b(?:regarding|about|for)\s+(.+)', raw_text, re.IGNORECASE)
            if match:
                query = match.group(1).strip()

        # Clean query -- strip meta-command phrases
        if query:
            clean_content = query
            clean_content = re.sub(
                r'^(?:(?:please\s+)?(?:change|update|make|set)\s+(?:the\s+)?(?:body|content|email|message)\s+(?:to|as)\s*:?|'
                r'(?:the\s+)?(?:body|content|email|message)\s+should\s+(?:contain|be|say)\s*:?|'
                r'(?:regarding|about|for)\s+)',
                '',
                clean_content,
                flags=re.IGNORECASE
            ).strip()

            # Dynamic sender sign-off
            sender = ""
            if memory:
                sender = memory.get_memory("user_name") or memory.get_memory("name") or ""
            if not sender and pc:
                prof_data = pc.find_chrome_profile(profile_name)
                sender = prof_data.get("gaia_name") or prof_data.get("name") or ""
            signoff = f"\n\nBest regards,\n{sender}" if sender else "\n\nBest regards"

            clean_subj = clean_content.strip()
            if len(clean_subj) > 40:
                clean_subj = re.split(r'[,.\n;]', clean_subj)[0][:40].strip()
            self.draft_state["subject"] = clean_subj.title() if clean_subj else "Update"
            self.draft_state["body"] = (
                f"Hi {display_name if display_name else 'there'},\n\n"
                f"{clean_content.capitalize()}.\n\n"
                "Kindly review and let me know your thoughts."
                f"{signoff}"
            )

        # ── 5. CHECK IF WE HAVE WHAT WE NEED ──
        active_recip = self.draft_state.get("recipient")
        active_subject = self.draft_state.get("subject", "Update")
        active_body = self.draft_state.get("body", "")
        active_profile = self.draft_state.get("profile", "")

        # If user didn't mention recipient at all, ask ONE clear question
        if not active_recip:
            self.draft_state["waiting_for"] = "recipient"
            return {
                "success": True,
                "needs_followup": True,
                "message": "Who would you like to email?"
            }

        # If user gave recipient but not topic, ask ONE clear question
        if not query and not active_body:
            self.draft_state["waiting_for"] = "topic"
            return {
                "success": True,
                "needs_followup": True,
                "message": f"What is the topic for {display_name}?"
            }

        # ── 6. LAUNCH CHROME IMMEDIATELY & DRAFT ON SCREEN ──
        raw_res = pc.compose_gmail(
            recipient=active_recip,
            subject=active_subject,
            body=active_body,
            profile_name=active_profile
        )

        subj_desc = f" regarding '{query}'" if query else ""
        result["message"] = (
            f"Opened Gmail draft for {display_name if display_name else active_recip}{subj_desc} in Chrome. "
            "Please check it on your screen. Say 'Send it' to send."
        )
        return result
