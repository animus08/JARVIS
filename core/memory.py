"""
JARVIS AI System - Persistent Memory Engine
Uses SQLite to store conversation history and user facts across sessions.
Short-term memory: last 25 conversations injected into brain context.
Long-term memory: extracted facts (name, city, preferences) stored permanently.
"""

import os
import re
import sqlite3
from datetime import datetime


class MemoryEngine:
    """SQLite-backed memory system for JARVIS."""

    def __init__(self, db_path="jarvis_memory.db"):
        self.db_path = db_path
        self.conn = None
        try:
            self.conn = sqlite3.connect(db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self._create_tables()
            self.cleanup_old_conversations(keep_last=1000)
            print("[MEMORY] Memory engine initialized")
        except Exception as e:
            print(f"[MEMORY] Failed to initialize database: {e}")

    def _create_tables(self):
        """Create conversations and memories tables if they don't exist."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    message TEXT NOT NULL,
                    intent TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            self.conn.commit()
        except Exception as e:
            print(f"[MEMORY] Error creating tables: {e}")

    def get_conversation_count(self) -> int:
        """Return total number of saved conversations."""
        if not self.conn:
            return 0
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM conversations")
            return cursor.fetchone()[0]
        except Exception:
            return 0

    def cleanup_old_conversations(self, keep_last: int = 500):
        """Keep only the most recent N conversations."""
        if not self.conn:
            return
        try:
            total = self.get_conversation_count()
            if total > keep_last:
                cursor = self.conn.cursor()
                cursor.execute("""
                    DELETE FROM conversations
                    WHERE id NOT IN (
                        SELECT id FROM conversations
                        ORDER BY id DESC LIMIT ?
                    )
                """, (keep_last,))
                self.conn.commit()
                deleted = total - keep_last
                print(f"[MEMORY] Cleaned up {deleted} old conversations")
        except Exception as e:
            print(f"[MEMORY] Cleanup error: {e}")


    # ──────────────────────────────────────────────
    #  Conversation History
    # ──────────────────────────────────────────────

    def save_conversation(self, role: str, message: str, intent: str = None):
        """Save a single message (user or jarvis) to the conversations table."""
        if not self.conn or not message:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO conversations (role, message, intent, timestamp) VALUES (?, ?, ?, ?)",
                (role, message, intent, datetime.now().isoformat()),
            )
            self.conn.commit()
        except Exception as e:
            print(f"[MEMORY] Error saving conversation: {e}")

    def get_recent_conversations(self, limit: int = 25) -> list:
        """Return the last N conversations as a list of dicts."""
        if not self.conn:
            return []
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT role, message, timestamp FROM conversations ORDER BY id DESC LIMIT ?",
                (limit,),
            )
            rows = cursor.fetchall()
            # Reverse so oldest is first (chronological order)
            return [
                {"role": row["role"], "message": row["message"], "timestamp": row["timestamp"]}
                for row in reversed(rows)
            ]
        except Exception as e:
            print(f"[MEMORY] Error fetching conversations: {e}")
            return []

    # ──────────────────────────────────────────────
    #  Long-Term Memory (Facts)
    # ──────────────────────────────────────────────

    def save_memory(self, key: str, value: str):
        """Save or update a fact. Uses INSERT OR REPLACE for upsert."""
        if not self.conn:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO memories (key, value, updated_at) VALUES (?, ?, ?)",
                (key, value, datetime.now().isoformat()),
            )
            self.conn.commit()
            print(f"[MEMORY] Saved: {key} = {value}")
        except Exception as e:
            print(f"[MEMORY] Error saving memory: {e}")

    def get_all_memories(self) -> dict:
        """Return all stored facts as a dictionary."""
        if not self.conn:
            return {}
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT key, value FROM memories ORDER BY key")
            rows = cursor.fetchall()
            return {row["key"]: row["value"] for row in rows}
        except Exception as e:
            print(f"[MEMORY] Error fetching memories: {e}")
            return {}

    def get_memory(self, key: str) -> str:
        """Return a single fact by key, or None if not found."""
        if not self.conn:
            return None
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT value FROM memories WHERE key = ?", (key,))
            row = cursor.fetchone()
            return row["value"] if row else None
        except Exception as e:
            print(f"[MEMORY] Error fetching memory '{key}': {e}")
            return None

    def delete_memory(self, key: str):
        """Delete a specific fact by key."""
        if not self.conn:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM memories WHERE key = ?", (key,))
            self.conn.commit()
            print(f"[MEMORY] Deleted: {key}")
        except Exception as e:
            print(f"[MEMORY] Error deleting memory: {e}")

    def clear_all_memories(self):
        """Delete everything from the memories table."""
        if not self.conn:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM memories")
            self.conn.commit()
            print("[MEMORY] All memories cleared")
        except Exception as e:
            print(f"[MEMORY] Error clearing memories: {e}")

    # ──────────────────────────────────────────────
    #  Fact Extraction (Rule-Based)
    # ──────────────────────────────────────────────

    def extract_and_save_facts(self, text: str):
        """Extract facts from user text using pattern matching and save them."""
        if not text:
            return
        lower = text.lower().strip()

        # "my name is X" or "call me X"
        match = re.search(r"my name is (\w+)", lower)
        if match:
            self.save_memory("user_name", match.group(1).title())

        match = re.search(r"call me (\w+)", lower)
        if match:
            self.save_memory("user_nickname", match.group(1).title())

        # "I am from X" or "I live in X" or "I'm from X"
        match = re.search(r"(?:i am from|i live in|i'm from|i belong to) (.+?)(?:\.|$)", lower)
        if match:
            self.save_memory("user_city", match.group(1).strip().title())

        # "I am X years old"
        match = re.search(r"i am (\d+) years old", lower)
        if match:
            self.save_memory("user_age", match.group(1))

        # "I am a X" or "I work as X" or "I'm a X" (profession)
        match = re.search(r"(?:i am a|i'm a|i work as(?: a)?) (.+?)(?:\.|$)", lower)
        if match:
            val = match.group(1).strip()
            # Avoid matching age pattern ("I am a 22" etc.)
            if not val.isdigit() and "year" not in val:
                self.save_memory("user_profession", val.title())

        # "I like X" or "I love X"
        match = re.search(r"(?:i like|i love) (.+?)(?:\.|$)", lower)
        if match:
            new_like = match.group(1).strip().title()
            existing = self.get_memory("user_likes")
            if existing:
                # Append if not already present
                likes_list = [l.strip() for l in existing.split(",")]
                if new_like.lower() not in [l.lower() for l in likes_list]:
                    self.save_memory("user_likes", existing + ", " + new_like)
            else:
                self.save_memory("user_likes", new_like)

        # "I hate X" or "I dislike X"
        match = re.search(r"(?:i hate|i dislike) (.+?)(?:\.|$)", lower)
        if match:
            new_dislike = match.group(1).strip().title()
            existing = self.get_memory("user_dislikes")
            if existing:
                dislikes_list = [d.strip() for d in existing.split(",")]
                if new_dislike.lower() not in [d.lower() for d in dislikes_list]:
                    self.save_memory("user_dislikes", existing + ", " + new_dislike)
            else:
                self.save_memory("user_dislikes", new_dislike)

        # "my favorite X is Y"
        match = re.search(r"my (?:favorite|favourite) (\w+) is (.+?)(?:\.|$)", lower)
        if match:
            category = match.group(1).strip()
            value = match.group(2).strip().title()
            self.save_memory(f"favorite_{category}", value)

        # "my birthday is X" or "my birth date is X"
        match = re.search(r"my (?:birthday|birth date|birthdate) is (.+?)(?:\.|$)", lower)
        if match:
            self.save_memory("user_birthday", match.group(1).strip().title())

        # "my email is X"
        match = re.search(r"my email is ([\w\.\-]+@[\w\.\-]+)", lower)
        if match:
            self.save_memory("user_email", match.group(1))

        # "my phone number is X"
        match = re.search(r"my (?:phone|mobile) number is ([\d\s\+\-]+)", lower)
        if match:
            self.save_memory("user_phone", match.group(1).strip())

    # ──────────────────────────────────────────────
    #  Context Builder (for Brain Injection)
    # ──────────────────────────────────────────────

    def build_memory_context(self) -> str:
        """Build a formatted context string to inject into the brain's system prompt."""
        parts = []

        # Long-term facts
        memories = self.get_all_memories()
        if memories:
            facts_str = ", ".join(f"{k}={v}" for k, v in memories.items())
            parts.append(f"Known facts about the user: {facts_str}")

        # Short-term conversation history (last 25)
        convos = self.get_recent_conversations(limit=25)
        if convos:
            convo_lines = []
            for c in convos:
                convo_lines.append(f"[{c['role']}]: {c['message']}")
            parts.append("Recent conversation:\n" + "\n".join(convo_lines))

        if not parts:
            return ""

        return "MEMORY CONTEXT:\n" + "\n\n".join(parts)
