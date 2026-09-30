"""
JARVIS AI System - Reminders, Timers & Notes Engine
Uses SQLite (shared jarvis_memory.db) to store reminders, timers, and notes.
Background thread checks every 30 seconds for due reminders and expired timers.
"""

import re
import sqlite3
import threading
from datetime import datetime, timedelta


class ReminderEngine:
    """Manages reminders, timers, and notes with a background checker."""

    def __init__(self, voice_engine, ws_manager, db_path="jarvis_memory.db"):
        self.voice = voice_engine
        self.ws_manager = ws_manager
        self.db_path = db_path
        self.conn = None
        self.is_running = False
        self.loop = None
        self._thread = None

        try:
            self.conn = sqlite3.connect(db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self._create_tables()
            print("[REMINDERS] Reminder engine initialized")
        except Exception as e:
            print(f"[REMINDERS] Failed to initialize database: {e}")

    def _create_tables(self):
        """Create reminders, timers, and notes tables if they don't exist."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    remind_at DATETIME NOT NULL,
                    is_done INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS timers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    label TEXT,
                    duration_seconds INTEGER NOT NULL,
                    started_at DATETIME NOT NULL,
                    ends_at DATETIME NOT NULL,
                    is_done INTEGER DEFAULT 0
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    content TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            self.conn.commit()
        except Exception as e:
            print(f"[REMINDERS] Error creating tables: {e}")

    # ──────────────────────────────────────────────
    #  REMINDER METHODS
    # ──────────────────────────────────────────────

    def add_reminder(self, title: str, remind_at_str: str) -> dict:
        """Parse a human-readable time string and save a reminder."""
        if not self.conn:
            return {"success": False, "message": "Database not available"}

        try:
            remind_at = self._parse_time(remind_at_str)
            if not remind_at:
                return {"success": False, "message": f"Couldn't parse time: {remind_at_str}"}

            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO reminders (title, remind_at, created_at) VALUES (?, ?, ?)",
                (title, remind_at.isoformat(), datetime.now().isoformat()),
            )
            self.conn.commit()
            time_display = remind_at.strftime("%I:%M %p")
            print(f"[REMINDERS] Reminder set: '{title}' at {time_display}")
            return {"success": True, "message": f"Reminder set: {title} at {time_display}"}
        except Exception as e:
            print(f"[REMINDERS] Error adding reminder: {e}")
            return {"success": False, "message": f"Error setting reminder: {e}"}

    def _parse_time(self, time_str: str) -> datetime:
        """Parse flexible time formats into a datetime object."""
        now = datetime.now()
        lower = time_str.lower().strip()

        # "in X minutes" / "in X minute"
        match = re.search(r"in\s+(\d+)\s*(?:minute|min|minutes|mins)", lower)
        if match:
            return now + timedelta(minutes=int(match.group(1)))

        # "in X hours" / "in X hour"
        match = re.search(r"in\s+(\d+)\s*(?:hour|hr|hours|hrs)", lower)
        if match:
            return now + timedelta(hours=int(match.group(1)))

        # "in X seconds"
        match = re.search(r"in\s+(\d+)\s*(?:second|sec|seconds|secs)", lower)
        if match:
            return now + timedelta(seconds=int(match.group(1)))

        # "tomorrow X AM/PM"
        match = re.search(r"tomorrow\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)", lower)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2) or 0)
            period = match.group(3)
            if period == "pm" and hour != 12:
                hour += 12
            elif period == "am" and hour == 12:
                hour = 0
            tomorrow = now + timedelta(days=1)
            return tomorrow.replace(hour=hour, minute=minute, second=0, microsecond=0)

        # "6 PM", "6:30 PM", "18:00"
        match = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", lower)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2) or 0)
            period = match.group(3)
            if period == "pm" and hour != 12:
                hour += 12
            elif period == "am" and hour == 12:
                hour = 0
            result = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if result <= now:
                result += timedelta(days=1)  # If time already passed today, set for tomorrow
            return result

        # 24-hour format "18:00"
        match = re.search(r"(\d{1,2}):(\d{2})", lower)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2))
            result = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if result <= now:
                result += timedelta(days=1)
            return result

        return None

    def get_pending_reminders(self) -> list:
        """Return all due/overdue reminders (is_done=0 and remind_at <= now)."""
        if not self.conn:
            return []
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT id, title, remind_at FROM reminders WHERE is_done = 0 AND remind_at <= ?",
                (datetime.now().isoformat(),),
            )
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"[REMINDERS] Error fetching pending reminders: {e}")
            return []

    def get_all_reminders(self) -> list:
        if not self.conn:
            return []
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT id, title, remind_at, is_done 
                FROM reminders 
                WHERE is_done=0 AND remind_at > datetime('now')
                ORDER BY remind_at ASC
            """)
            rows = cursor.fetchall()
            result = []
            for row in rows:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(row["remind_at"])
                    formatted = dt.strftime("%I:%M %p, %B %d")
                except:
                    formatted = row["remind_at"]
                result.append({
                    "id": row["id"],
                    "title": row["title"],
                    "remind_at": formatted,
                    "raw_time": row["remind_at"]
                })
            return result
        except Exception as e:
            print(f"[REMINDERS] Error fetching: {e}")
            return []

    def mark_reminder_done(self, reminder_id: int):
        """Mark a reminder as done."""
        if not self.conn:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("UPDATE reminders SET is_done = 1 WHERE id = ?", (reminder_id,))
            self.conn.commit()
        except Exception as e:
            print(f"[REMINDERS] Error marking reminder done: {e}")

    def delete_reminder(self, reminder_id: int):
        """Delete a reminder."""
        if not self.conn:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
            self.conn.commit()
        except Exception as e:
            print(f"[REMINDERS] Error deleting reminder: {e}")

    # ──────────────────────────────────────────────
    #  TIMER METHODS
    # ──────────────────────────────────────────────

    def start_timer(self, duration_seconds: int, label: str = "Timer") -> dict:
        """Start a countdown timer."""
        if not self.conn:
            return {"success": False, "message": "Database not available"}
        try:
            now = datetime.now()
            ends_at = now + timedelta(seconds=duration_seconds)
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO timers (label, duration_seconds, started_at, ends_at) VALUES (?, ?, ?, ?)",
                (label, duration_seconds, now.isoformat(), ends_at.isoformat()),
            )
            self.conn.commit()

            # Human-readable duration
            if duration_seconds >= 3600:
                display = f"{duration_seconds // 3600} hour(s)"
            elif duration_seconds >= 60:
                display = f"{duration_seconds // 60} minute(s)"
            else:
                display = f"{duration_seconds} second(s)"

            print(f"[REMINDERS] Timer set: '{label}' for {display}")
            return {"success": True, "message": f"{label} set for {display}!"}
        except Exception as e:
            print(f"[REMINDERS] Error starting timer: {e}")
            return {"success": False, "message": f"Error setting timer: {e}"}

    def get_active_timers(self) -> list:
        """Return timers that have expired (is_done=0 and ends_at <= now)."""
        if not self.conn:
            return []
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT id, label, duration_seconds, ends_at FROM timers WHERE is_done = 0 AND ends_at <= ?",
                (datetime.now().isoformat(),),
            )
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"[REMINDERS] Error fetching active timers: {e}")
            return []

    def mark_timer_done(self, timer_id: int):
        """Mark a timer as done."""
        if not self.conn:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("UPDATE timers SET is_done = 1 WHERE id = ?", (timer_id,))
            self.conn.commit()
        except Exception as e:
            print(f"[REMINDERS] Error marking timer done: {e}")

    # ──────────────────────────────────────────────
    #  NOTES METHODS
    # ──────────────────────────────────────────────

    def save_note(self, content: str, title: str = None) -> dict:
        """Save a new note."""
        if not self.conn:
            return {"success": False, "message": "Database not available"}
        try:
            if not title:
                title = f"Note {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            now = datetime.now().isoformat()
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO notes (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (title, content, now, now),
            )
            self.conn.commit()
            print(f"[REMINDERS] Note saved: '{title}'")
            return {"success": True, "message": f"Note saved: {title}"}
        except Exception as e:
            print(f"[REMINDERS] Error saving note: {e}")
            return {"success": False, "message": f"Error saving note: {e}"}

    def get_notes(self, limit: int = 5) -> list:
        """Return the last N notes."""
        if not self.conn:
            return []
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT id, title, content, created_at FROM notes ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"[REMINDERS] Error fetching notes: {e}")
            return []

    def get_note_by_id(self, note_id: int) -> dict:
        """Return a specific note by ID."""
        if not self.conn:
            return None
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT id, title, content, created_at FROM notes WHERE id = ?", (note_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"[REMINDERS] Error fetching note: {e}")
            return None

    def delete_note(self, note_id: int) -> dict:
        """Delete a note by ID."""
        if not self.conn:
            return {"success": False, "message": "Database not available"}
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            self.conn.commit()
            print(f"[REMINDERS] Note deleted: id={note_id}")
            return {"success": True, "message": "Note deleted"}
        except Exception as e:
            print(f"[REMINDERS] Error deleting note: {e}")
            return {"success": False, "message": f"Error deleting note: {e}"}

    def search_notes(self, query: str) -> list:
        """Search notes by content (case-insensitive LIKE)."""
        if not self.conn:
            return []
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT id, title, content, created_at FROM notes WHERE content LIKE ? ORDER BY created_at DESC",
                (f"%{query}%",),
            )
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"[REMINDERS] Error searching notes: {e}")
            return []

    # ──────────────────────────────────────────────
    #  BACKGROUND CHECKER
    # ──────────────────────────────────────────────

    def start(self, loop):
        """Start the background reminder/timer checker thread."""
        self.loop = loop
        self.is_running = True
        self._thread = threading.Thread(target=self._check_loop, daemon=True)
        self._thread.start()
        print("[REMINDERS] Background checker started (30s interval)")

    def _check_loop(self):
        """Background loop: checks for due reminders and expired timers every 30 seconds."""
        import time
        import asyncio

        while self.is_running:
            try:
                time.sleep(30)

                # Check due reminders
                pending = self.get_pending_reminders()
                for r in pending:
                    self.mark_reminder_done(r["id"])
                    alert_text = f"Reminder: {r['title']}"
                    print(f"[REMINDERS] ALERT — {alert_text}")

                    if self.voice:
                        self.voice.speak(alert_text)

                    if self.ws_manager and self.loop:
                        asyncio.run_coroutine_threadsafe(
                            self.ws_manager.broadcast({
                                "type": "reminder_alert",
                                "title": r["title"],
                                "message": alert_text
                            }),
                            self.loop,
                        )

                # Check expired timers
                expired = self.get_active_timers()
                for t in expired:
                    self.mark_timer_done(t["id"])
                    label = t.get("label", "Timer")
                    alert_text = f"{label} complete!"
                    print(f"[REMINDERS] ALERT — {alert_text}")

                    if self.voice:
                        self.voice.speak(alert_text)

                    if self.ws_manager and self.loop:
                        asyncio.run_coroutine_threadsafe(
                            self.ws_manager.broadcast({
                                "type": "timer_alert",
                                "label": label,
                                "message": alert_text
                            }),
                            self.loop,
                        )

            except Exception as e:
                print(f"[REMINDERS] Background check error: {e}")

    def check_missed_on_startup(self) -> list:
        """Check for missed reminders from previous sessions and mark them done."""
        if not self.conn:
            return []
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT id, title FROM reminders WHERE is_done = 0 AND remind_at < ?",
                (datetime.now().isoformat(),),
            )
            missed = [dict(row) for row in cursor.fetchall()]
            for r in missed:
                self.mark_reminder_done(r["id"])
            if missed:
                titles = [r["title"] for r in missed]
                print(f"[REMINDERS] Missed reminders from previous session: {titles}")
            return [r["title"] for r in missed]
        except Exception as e:
            print(f"[REMINDERS] Error checking missed reminders: {e}")
            return []

    def stop(self):
        """Stop the background checker."""
        self.is_running = False
        print("[REMINDERS] Background checker stopped")
