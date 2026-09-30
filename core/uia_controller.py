"""
JARVIS AI System - Windows UI Automation Controller
Resolution-independent PC control using the Windows Accessibility tree.
Finds buttons, text fields, and menus by name — not pixel coordinates.
"""
from __future__ import annotations

import platform
import time
import threading
from datetime import datetime
from typing import Optional, List


class UIAController:
    """
    Windows UI Automation controller using the uiautomation library.
    All methods are synchronous. Wrap in run_in_executor() for async usage.
    Gracefully returns error dicts if not on Windows or library not installed.
    """

    UIA_TIMEOUT = 5  # Max seconds per UIA operation

    def __init__(self, ws_manager=None):
        self.ws_manager = ws_manager
        self._is_windows = platform.system() == "Windows"
        self._uia_available = False

        if self._is_windows:
            try:
                import uiautomation
                self._uia_available = True
                print("[UIA] Windows UI Automation controller INITIALIZED")
            except ImportError:
                print("[UIA] uiautomation library not installed -- UIA controller disabled")
                print("[UIA] Install with: pip install uiautomation")
        else:
            print(f"[UIA] Not on Windows (platform={platform.system()}) -- UIA controller disabled")

    # ------------------------------------------------------------------ #
    #  Internal Helpers
    # ------------------------------------------------------------------ #

    def _not_available(self, reason: str = None) -> dict:
        """Standard unavailable response."""
        if not self._is_windows:
            msg = "UIA controller only works on Windows."
        elif not self._uia_available:
            msg = "uiautomation library not installed. Run: pip install uiautomation"
        else:
            msg = reason or "UIA controller not available."
        return {"success": False, "message": msg}

    def _check_available(self) -> Optional[dict]:
        """Returns None if UIA is ready, or an error dict if not."""
        if not self._is_windows or not self._uia_available:
            return self._not_available()
        return None

    def _run_with_timeout(self, func, *args, timeout: int = None):
        """Run a function with a timeout guard. Returns (result, timed_out)."""
        timeout = timeout or self.UIA_TIMEOUT
        result_holder = [None]
        error_holder = [None]

        def _worker():
            try:
                result_holder[0] = func(*args)
            except Exception as e:
                error_holder[0] = e

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()
        thread.join(timeout=timeout)

        if thread.is_alive():
            return None, True  # timed out
        if error_holder[0]:
            raise error_holder[0]
        return result_holder[0], False

    def _log(self, action: str):
        """Log UIA action to console."""
        print(f"[UIA] {action}")

    def _broadcast_sync(self, status: str, message: str):
        """Broadcast status synchronously (best-effort, non-blocking)."""
        if not self.ws_manager:
            return
        try:
            import asyncio
            payload = {
                "type": "agent_status",
                "status": status,
                "message": message,
                "timestamp": datetime.now().isoformat(),
            }
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(self.ws_manager.broadcast(payload))
            else:
                loop.run_until_complete(self.ws_manager.broadcast(payload))
        except Exception:
            pass  # Never let broadcast errors break UIA operations

    # ------------------------------------------------------------------ #
    #  PUBLIC API
    # ------------------------------------------------------------------ #

    def find_window(self, title_contains: str) -> dict:
        """Search all open windows for one whose title contains the given string (case-insensitive)."""
        check = self._check_available()
        if check:
            return check

        self._log(f"Finding window containing: '{title_contains}'")
        self._broadcast_sync("executing", f"Looking for window: '{title_contains}'...")

        try:
            import uiautomation as uia

            def _find():
                search = title_contains.lower()
                # Search top-level windows
                window = uia.WindowControl(searchDepth=1, RegexName=f"(?i).*{search}.*")
                if window.Exists(maxSearchSeconds=3):
                    return window
                return None

            window, timed_out = self._run_with_timeout(_find)

            if timed_out:
                return {"success": False, "found": False, "message": f"Timeout searching for window '{title_contains}'"}

            if window:
                actual_title = window.Name
                self._log(f"Found window: '{actual_title}'")
                return {"success": True, "found": True, "window_title": actual_title}
            else:
                self._log(f"Window not found: '{title_contains}'")
                return {"success": False, "found": False, "message": f"No window found containing '{title_contains}'"}

        except Exception as e:
            self._log(f"Error finding window: {e}")
            return {"success": False, "found": False, "message": f"Error finding window: {e}"}

    def click_button(self, window_title_contains: str, button_name: str) -> dict:
        """Find a window, search its UI tree for a button matching button_name, click it."""
        check = self._check_available()
        if check:
            return check

        self._log(f"Clicking button '{button_name}' in window '{window_title_contains}'")
        self._broadcast_sync("executing", f"Clicking '{button_name}' in {window_title_contains}...")

        try:
            import uiautomation as uia

            def _click():
                search = window_title_contains.lower()
                window = uia.WindowControl(searchDepth=1, RegexName=f"(?i).*{search}.*")
                if not window.Exists(maxSearchSeconds=3):
                    return {"success": False, "message": f"Window '{window_title_contains}' not found"}

                window.SetTopmost(True)
                window.SetTopmost(False)

                btn_search = button_name.lower()
                # Search for Button, MenuItem, or any clickable control
                for control_type in [uia.ButtonControl, uia.MenuItemControl, uia.HyperlinkControl]:
                    try:
                        ctrl = control_type(searchFromControl=window, RegexName=f"(?i).*{btn_search}.*")
                        if ctrl.Exists(maxSearchSeconds=2):
                            ctrl.Click()
                            return {"success": True, "message": f"Clicked '{ctrl.Name}' in '{window.Name}'"}
                    except Exception:
                        continue

                return {"success": False, "message": f"Button '{button_name}' not found in '{window.Name}'"}

            result, timed_out = self._run_with_timeout(_click)

            if timed_out:
                return {"success": False, "message": f"Timeout clicking button '{button_name}'"}

            self._broadcast_sync("complete", f"Clicked '{button_name}'")
            return result or {"success": False, "message": "Unknown error clicking button"}

        except Exception as e:
            self._log(f"Error clicking button: {e}")
            return {"success": False, "message": f"Error clicking button: {e}"}

    def type_into_field(self, window_title_contains: str, field_hint: str, text: str) -> dict:
        """Find a window, find an edit/text control by name/hint, clear and type text."""
        check = self._check_available()
        if check:
            return check

        self._log(f"Typing into field '{field_hint}' in '{window_title_contains}': '{text[:50]}'")
        self._broadcast_sync("executing", f"Typing into '{field_hint}' in {window_title_contains}...")

        try:
            import uiautomation as uia

            def _type():
                search = window_title_contains.lower()
                window = uia.WindowControl(searchDepth=1, RegexName=f"(?i).*{search}.*")
                if not window.Exists(maxSearchSeconds=3):
                    return {"success": False, "message": f"Window '{window_title_contains}' not found"}

                window.SetTopmost(True)
                window.SetTopmost(False)

                hint_lower = field_hint.lower()

                # Strategy 1: Search by name/automation ID
                for control_type in [uia.EditControl, uia.DocumentControl]:
                    try:
                        ctrl = control_type(searchFromControl=window, RegexName=f"(?i).*{hint_lower}.*")
                        if ctrl.Exists(maxSearchSeconds=2):
                            ctrl.Click()
                            # Try to use ValuePattern to set text
                            try:
                                pattern = ctrl.GetValuePattern()
                                if pattern:
                                    pattern.SetValue(text)
                                    return {"success": True, "message": f"Typed into '{ctrl.Name}' in '{window.Name}'"}
                            except Exception:
                                pass
                            # Fallback: select all and type
                            ctrl.SendKeys("{Ctrl}a")
                            ctrl.SendKeys(text, interval=0.02)
                            return {"success": True, "message": f"Typed into '{ctrl.Name}' in '{window.Name}'"}
                    except Exception:
                        continue

                # Strategy 2: If hint is empty or generic, find the first edit control
                if not field_hint or field_hint.lower() in ("text", "content", "body", "main", ""):
                    try:
                        edit = uia.EditControl(searchFromControl=window)
                        if not edit.Exists(maxSearchSeconds=2):
                            edit = uia.DocumentControl(searchFromControl=window)
                        if edit.Exists(maxSearchSeconds=2):
                            edit.Click()
                            try:
                                pattern = edit.GetValuePattern()
                                if pattern:
                                    pattern.SetValue(text)
                                    return {"success": True, "message": f"Typed into text field in '{window.Name}'"}
                            except Exception:
                                pass
                            edit.SendKeys("{Ctrl}a")
                            edit.SendKeys(text, interval=0.02)
                            return {"success": True, "message": f"Typed into text field in '{window.Name}'"}
                    except Exception:
                        pass

                return {"success": False, "message": f"No text field matching '{field_hint}' found in '{window.Name}'"}

            result, timed_out = self._run_with_timeout(_type)

            if timed_out:
                return {"success": False, "message": f"Timeout typing into '{field_hint}'"}

            self._broadcast_sync("complete", f"Typed into '{field_hint}'")
            return result or {"success": False, "message": "Unknown error typing into field"}

        except Exception as e:
            self._log(f"Error typing into field: {e}")
            return {"success": False, "message": f"Error typing into field: {e}"}

    def get_window_text(self, window_title_contains: str) -> dict:
        """Get all visible text content from a window."""
        check = self._check_available()
        if check:
            return check

        self._log(f"Reading text from window: '{window_title_contains}'")
        self._broadcast_sync("executing", f"Reading content from {window_title_contains}...")

        try:
            import uiautomation as uia

            def _get_text():
                search = window_title_contains.lower()
                window = uia.WindowControl(searchDepth=1, RegexName=f"(?i).*{search}.*")
                if not window.Exists(maxSearchSeconds=3):
                    return {"success": False, "message": f"Window '{window_title_contains}' not found"}

                texts = []

                # Collect text from all text-bearing controls
                def _collect(control, depth=0):
                    if depth > 8:  # Prevent infinite recursion
                        return
                    try:
                        name = control.Name
                        if name and name.strip() and len(name.strip()) > 1:
                            texts.append(name.strip())
                    except Exception:
                        pass

                    # Try to get value from edit/document controls
                    try:
                        pattern = control.GetValuePattern()
                        if pattern:
                            value = pattern.Value
                            if value and value.strip():
                                texts.append(value.strip())
                    except Exception:
                        pass

                    try:
                        for child in control.GetChildren():
                            _collect(child, depth + 1)
                    except Exception:
                        pass

                _collect(window)

                # De-duplicate while preserving order
                seen = set()
                unique_texts = []
                for t in texts:
                    if t not in seen:
                        seen.add(t)
                        unique_texts.append(t)

                full_text = "\n".join(unique_texts)
                return {
                    "success": True,
                    "text": full_text[:5000],  # Cap at 5000 chars
                    "window_title": window.Name,
                    "message": f"Read {len(full_text)} chars from '{window.Name}'"
                }

            result, timed_out = self._run_with_timeout(_get_text)

            if timed_out:
                return {"success": False, "message": f"Timeout reading window text from '{window_title_contains}'"}

            self._broadcast_sync("complete", "Finished reading window content")
            return result or {"success": False, "message": "Unknown error reading window text"}

        except Exception as e:
            self._log(f"Error reading window text: {e}")
            return {"success": False, "message": f"Error reading window text: {e}"}

    def focus_window(self, title_contains: str) -> dict:
        """Bring a window to the foreground."""
        check = self._check_available()
        if check:
            return check

        self._log(f"Focusing window: '{title_contains}'")
        self._broadcast_sync("executing", f"Bringing {title_contains} to front...")

        try:
            import uiautomation as uia

            def _focus():
                search = title_contains.lower()
                window = uia.WindowControl(searchDepth=1, RegexName=f"(?i).*{search}.*")
                if not window.Exists(maxSearchSeconds=3):
                    return {"success": False, "message": f"Window '{title_contains}' not found"}

                window.SetTopmost(True)
                window.SetTopmost(False)
                window.SetActive()

                return {"success": True, "message": f"Focused window: '{window.Name}'", "window_title": window.Name}

            result, timed_out = self._run_with_timeout(_focus)

            if timed_out:
                return {"success": False, "message": f"Timeout focusing window '{title_contains}'"}

            return result or {"success": False, "message": "Unknown error focusing window"}

        except Exception as e:
            self._log(f"Error focusing window: {e}")
            return {"success": False, "message": f"Error focusing window: {e}"}

    def list_open_windows(self) -> dict:
        """Return a list of all currently open top-level window titles."""
        check = self._check_available()
        if check:
            return check

        self._log("Listing all open windows")

        try:
            import uiautomation as uia

            def _list():
                windows = []
                # Get desktop and iterate top-level windows
                desktop = uia.GetRootControl()
                for child in desktop.GetChildren():
                    try:
                        name = child.Name
                        if name and name.strip() and len(name.strip()) > 1:
                            # Filter out system/invisible windows
                            if child.ClassName not in ("Progman", "WorkerW", "Shell_TrayWnd",
                                                       "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow"):
                                windows.append(name.strip())
                    except Exception:
                        continue
                return windows

            windows, timed_out = self._run_with_timeout(_list)

            if timed_out:
                return {"success": False, "message": "Timeout listing windows"}

            windows = windows or []
            self._log(f"Found {len(windows)} open windows")
            return {
                "success": True,
                "windows": windows,
                "count": len(windows),
                "message": f"Found {len(windows)} open windows: {', '.join(windows[:8])}" + ("..." if len(windows) > 8 else "")
            }

        except Exception as e:
            self._log(f"Error listing windows: {e}")
            return {"success": False, "message": f"Error listing windows: {e}"}

    def click_menu_item(self, window_title_contains: str, menu_path: list) -> dict:
        """Navigate and click through a menu hierarchy. Example: ["File", "Save As"]."""
        check = self._check_available()
        if check:
            return check

        if not menu_path:
            return {"success": False, "message": "No menu path provided"}

        path_str = " → ".join(menu_path)
        self._log(f"Clicking menu path '{path_str}' in '{window_title_contains}'")
        self._broadcast_sync("executing", f"Navigating menu: {path_str}...")

        try:
            import uiautomation as uia

            def _click_menu():
                search = window_title_contains.lower()
                window = uia.WindowControl(searchDepth=1, RegexName=f"(?i).*{search}.*")
                if not window.Exists(maxSearchSeconds=3):
                    return {"success": False, "message": f"Window '{window_title_contains}' not found"}

                window.SetTopmost(True)
                window.SetTopmost(False)

                current = window
                for i, item_name in enumerate(menu_path):
                    item_lower = item_name.lower()
                    found = False

                    for control_type in [uia.MenuItemControl, uia.MenuControl, uia.ButtonControl]:
                        try:
                            ctrl = control_type(searchFromControl=current, RegexName=f"(?i).*{item_lower}.*")
                            if ctrl.Exists(maxSearchSeconds=2):
                                ctrl.Click()
                                time.sleep(0.3)  # Wait for submenu to appear
                                found = True
                                if i < len(menu_path) - 1:
                                    current = window  # Reset search root for next level
                                break
                        except Exception:
                            continue

                    if not found:
                        return {"success": False, "message": f"Menu item '{item_name}' not found at step {i+1} of path '{path_str}'"}

                return {"success": True, "message": f"Clicked menu path: {path_str}"}

            result, timed_out = self._run_with_timeout(_click_menu)

            if timed_out:
                return {"success": False, "message": f"Timeout navigating menu '{path_str}'"}

            self._broadcast_sync("complete", f"Menu clicked: {path_str}")
            return result or {"success": False, "message": "Unknown error clicking menu"}

        except Exception as e:
            self._log(f"Error clicking menu: {e}")
            return {"success": False, "message": f"Error clicking menu: {e}"}

    def wait_for_window(self, title_contains: str, timeout_seconds: int = 10) -> dict:
        """Wait for a window with given title to appear, polling every 500ms."""
        check = self._check_available()
        if check:
            return check

        self._log(f"Waiting for window '{title_contains}' (timeout: {timeout_seconds}s)")
        self._broadcast_sync("executing", f"Waiting for {title_contains} to open...")

        try:
            import uiautomation as uia

            search = title_contains.lower()
            start = time.time()

            while time.time() - start < timeout_seconds:
                try:
                    window = uia.WindowControl(searchDepth=1, RegexName=f"(?i).*{search}.*")
                    if window.Exists(maxSearchSeconds=0.3):
                        elapsed = round(time.time() - start, 1)
                        self._log(f"Window '{window.Name}' appeared after {elapsed}s")
                        self._broadcast_sync("complete", f"Window '{window.Name}' found")
                        return {
                            "success": True,
                            "message": f"Window '{window.Name}' appeared after {elapsed}s",
                            "window_title": window.Name,
                            "wait_time": elapsed,
                        }
                except Exception:
                    pass
                time.sleep(0.5)

            self._log(f"Timeout waiting for window '{title_contains}'")
            return {"success": False, "message": f"Window '{title_contains}' did not appear within {timeout_seconds} seconds"}

        except Exception as e:
            self._log(f"Error waiting for window: {e}")
            return {"success": False, "message": f"Error waiting for window: {e}"}

    def close_window(self, title_contains: str) -> dict:
        """Close a window matching title_contains using Windows UI Automation."""
        check = self._check_available()
        if check:
            return check

        self._log(f"Closing window: '{title_contains}'")
        self._broadcast_sync("executing", f"Closing window: {title_contains}...")

        try:
            import uiautomation as uia

            def _close():
                search = title_contains.lower()
                window = uia.WindowControl(searchDepth=1, RegexName=f"(?i).*{search}.*")
                if not window.Exists(maxSearchSeconds=3):
                    return {"success": False, "message": f"Window '{title_contains}' not found"}

                name = window.Name
                # Try WindowPattern.Close()
                try:
                    pattern = window.GetWindowPattern()
                    if pattern:
                        pattern.Close()
                        return {"success": True, "message": f"Closed window: '{name}'"}
                except Exception:
                    pass

                # Fallback: Alt+F4
                window.SetActive()
                window.SendKeys("{Alt}{F4}")
                return {"success": True, "message": f"Closed window: '{name}' (sent Alt+F4)"}

            result, timed_out = self._run_with_timeout(_close)
            if timed_out:
                return {"success": False, "message": f"Timeout closing window '{title_contains}'"}

            self._broadcast_sync("complete", f"Window '{title_contains}' closed")
            return result or {"success": False, "message": "Unknown error closing window"}

        except Exception as e:
            self._log(f"Error closing window: {e}")
            return {"success": False, "message": f"Error closing window: {e}"}

