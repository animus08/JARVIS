"""
JARVIS AI System - PC Control Module
Provides PC Automation functions (open apps, volume control, screenshots, lock screen, and typing).
"""

import os
import platform
import subprocess
import webbrowser
import urllib.parse
import threading
import time
from datetime import datetime
import pyautogui


class PCController:
    """Controls the local PC using pyautogui and platform-specific commands."""

    def __init__(self, ws_manager, browser_controller=None, uia_controller=None):
        self.ws_manager = ws_manager
        self.os_type = platform.system()  # "Windows", "Darwin" (macOS), "Linux"

        # Optional Playwright-based browser controller for advanced web operations
        self.browser = browser_controller

        # Optional Windows UI Automation controller for resolution-independent PC control
        self.uia = uia_controller

        # App usage tracking
        self.app_usage = {}  # {app_name: total_seconds}
        self.usage_tracking = False
        self._usage_thread = None

        # Ensure screenshots folder exists under project root
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.screenshots_dir = os.path.join(base_dir, "screenshots")
        os.makedirs(self.screenshots_dir, exist_ok=True)

        print(f"[PC CONTROL] Initialized for platform: {self.os_type}")

    def _is_app_installed_windows(self, app_name: str) -> bool:
        """Check if an app or executable is installed on Windows via PATH, Registry, or Start Menu."""
        import shutil
        clean_name = app_name.lower().strip()

        # 1. Direct PATH check
        if shutil.which(clean_name) or shutil.which(clean_name + ".exe"):
            return True

        # 2. Check Windows Registry App Paths (HKCU & HKLM)
        try:
            import winreg
            for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                for suffix in ('', '.exe'):
                    try:
                        with winreg.OpenKey(root, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\\' + clean_name + suffix):
                            return True
                    except OSError:
                        pass
        except Exception:
            pass

        # 3. Check Start Menu shortcuts
        try:
            import glob
            start_menu_dirs = [
                os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
                os.path.join(os.environ.get("PROGRAMDATA", ""), r"Microsoft\Windows\Start Menu\Programs")
            ]
            for s_dir in start_menu_dirs:
                if os.path.isdir(s_dir):
                    for lnk in glob.glob(s_dir + r"/**/*.lnk", recursive=True):
                        base_lnk = os.path.basename(lnk).lower().replace(".lnk", "")
                        if clean_name in base_lnk or base_lnk in clean_name:
                            return True
        except Exception:
            pass

        return False

    def open_app(self, app_name: str) -> dict:
        """Opens an application or web service on the PC using command-line commands."""
        clean_name = app_name.lower().strip().rstrip(".")
        app_key = clean_name.replace(" ", "_")

        # Speech recognition & phonetic aliases
        APP_ALIASES = {
            "load_better": "notepad",
            "note_pattern": "notepad",
            "notepads": "notepad",
            "notes_app": "notepad",
            "text_editor": "notepad",
            "note_pad": "notepad",
            "calc": "calculator",
            "cal": "calculator",
            "screenshots": "screenshots_folder",
            "screenshot": "screenshots_folder",
            "screenshot_folder": "screenshots_folder",
            "screenshots_folder": "screenshots_folder",
            "folder": "screenshots_folder",
        }

        if app_key in APP_ALIASES:
            app_key = APP_ALIASES[app_key]

        APP_COMMANDS = {
            "Windows": {
                "chrome": "start chrome",
                "youtube": "start chrome https://youtube.com",
                "notepad": "start notepad",
                "notes": "start notepad",
                "note": "start notepad",
                "calculator": "start calc",
                "file_explorer": "start explorer",
                "screenshots_folder": f'start explorer "{self.screenshots_dir}"',
                "spotify": "start spotify:",
                "vscode": "code",
                "terminal": "start cmd",
                "word": "start winword",
                "ms_word": "start winword",
                "microsoft_word": "start winword",
                "excel": "start excel",
                "ms_excel": "start excel",
                "microsoft_excel": "start excel",
                "powerpoint": "start powerpnt",
                "ms_powerpoint": "start powerpnt",
                "ppt": "start powerpnt",
                "claude": "start chrome https://claude.ai",
                "chatgpt": "start chrome https://chatgpt.com",
                "gmail": "start chrome https://mail.google.com"
            },
            "Darwin": {
                "chrome": "open -a 'Google Chrome'",
                "youtube": "open https://youtube.com",
                "notepad": "open -e",
                "calculator": "open -a Calculator",
                "file_explorer": "open .",
                "screenshots_folder": f'open "{self.screenshots_dir}"',
                "spotify": "open -a Spotify",
                "vscode": "open -a 'Visual Studio Code'",
                "terminal": "open -a Terminal",
                "word": "open -a 'Microsoft Word'",
                "excel": "open -a 'Microsoft Excel'",
                "powerpoint": "open -a 'Microsoft PowerPoint'",
                "claude": "open https://claude.ai",
                "chatgpt": "open https://chatgpt.com"
            },
            "Linux": {
                "chrome": "google-chrome",
                "youtube": "xdg-open https://youtube.com",
                "notepad": "gedit",
                "calculator": "gnome-calculator",
                "file_explorer": "nautilus .",
                "screenshots_folder": f'xdg-open "{self.screenshots_dir}"',
                "spotify": "spotify",
                "vscode": "code",
                "terminal": "x-terminal-emulator",
                "claude": "xdg-open https://claude.ai",
                "chatgpt": "xdg-open https://chatgpt.com"
            }
        }

        platform_cmds = APP_COMMANDS.get(self.os_type, APP_COMMANDS["Windows"])
        cmd = platform_cmds.get(app_key)

        if not cmd:
            if "word" in clean_name:
                cmd = "start winword" if self.os_type == "Windows" else "open -a 'Microsoft Word'"
            elif "excel" in clean_name:
                cmd = "start excel" if self.os_type == "Windows" else "open -a 'Microsoft Excel'"
            elif "powerpoint" in clean_name or "ppt" in clean_name:
                cmd = "start powerpnt" if self.os_type == "Windows" else "open -a 'Microsoft PowerPoint'"
            elif "claude" in clean_name:
                cmd = "start chrome https://claude.ai" if self.os_type == "Windows" else "open https://claude.ai"
            elif "chatgpt" in clean_name or "chat gpt" in clean_name:
                cmd = "start chrome https://chatgpt.com" if self.os_type == "Windows" else "open https://chatgpt.com"
            elif "gmail" in clean_name:
                cmd = "start chrome https://mail.google.com" if self.os_type == "Windows" else "open https://mail.google.com"
            elif "youtube" in clean_name:
                cmd = "start chrome https://youtube.com" if self.os_type == "Windows" else "open https://youtube.com"
            else:
                # Windows app check: verify if the app exists before trying to run
                if self.os_type == "Windows":
                    if not self._is_app_installed_windows(clean_name):
                        print(f"[PC CONTROL] Application not found on PC: '{app_name}'")
                        return {"success": False, "message": f"Nothing found by the name '{app_name}' on your PC."}
                    cmd = f'start "" "{app_name}"'
                elif self.os_type == "Darwin":
                    cmd = f"open -a '{app_name}'"
                else:
                    cmd = app_name

        try:
            print(f"[PC CONTROL] Executing shell command: '{cmd}'")
            subprocess.Popen(cmd, shell=True)
            return {"success": True, "message": f"Opened {app_name.title()} on PC"}
        except Exception as e:
            print(f"[PC CONTROL] Failed to open app '{app_name}': {e}")
            return {"success": False, "message": f"Failed to open '{app_name}': {e}"}

    def web_search(self, query: str) -> dict:
        """Performs a web search on Google or YouTube using default browser.
        If Playwright browser controller is available, returns structured search results.
        Otherwise falls back to webbrowser.open()."""
        if not query:
            return {"success": False, "message": "Search query was empty"}

        query_lower = query.lower()
        if "youtube" in query_lower or "song" in query_lower or "video" in query_lower:
            return self.open_youtube_search(query)

        # Try Playwright-based structured search first
        if self.browser:
            try:
                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # We're inside an async context — schedule as a task
                    import concurrent.futures
                    future = asyncio.ensure_future(self.browser.search_google(query))
                    # Can't await here from sync method, fall through to webbrowser
                    # The async version (browser_research) should be used by the agent instead
                else:
                    result = loop.run_until_complete(self.browser.search_google(query))
                    if result.get("success"):
                        return result
            except Exception as e:
                print(f"[PC CONTROL] Playwright search fallback: {e}")

        url = f"https://www.google.com/search?q={urllib.parse.quote(query)}"
        try:
            print(f"[PC CONTROL] Web search for: '{query}'")
            webbrowser.open(url)
            return {"success": True, "message": f"Searching Google for '{query}'"}
        except Exception as e:
            return {"success": False, "message": f"Failed to search web: {e}"}

    def open_youtube_search(self, query: str) -> dict:
        """Searches YouTube using the default browser."""
        clean_query = query.lower().replace("youtube", "").replace("search", "").replace("for", "").replace("open", "").replace("play", "").replace("on", "").strip()
        if not clean_query:
            clean_query = query

        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(clean_query)}"
        try:
            print(f"[PC CONTROL] YouTube search for: '{clean_query}'")
            webbrowser.open(url)
            return {"success": True, "message": f"Searching YouTube for '{clean_query}'"}
        except Exception as e:
            return {"success": False, "message": f"Failed to search YouTube: {e}"}

    async def browser_research(self, query: str) -> dict:
        """Use Playwright browser to research a topic: search Google, open top results,
        extract text from each, and return combined research-ready content.
        This is the primary tool for the LangGraph agent's research tasks."""
        if not self.browser:
            return {"success": False, "message": "Browser controller not available. Using fallback web search."}
        try:
            return await self.browser.search_and_read(query, max_results=3)
        except Exception as e:
            return {"success": False, "message": f"Browser research failed: {e}"}

    async def open_url_and_read(self, url: str) -> dict:
        """Use Playwright browser to open a URL and extract its readable text content.
        Returns clean text that the LangGraph agent can reason about."""
        if not self.browser:
            return {"success": False, "message": "Browser controller not available."}
        try:
            return await self.browser.extract_page_text(url, max_chars=3000)
        except Exception as e:
            return {"success": False, "message": f"Failed to read URL: {e}"}

    # ──────────────────────────────────────────────
    #  WINDOWS UI AUTOMATION WRAPPERS
    # ──────────────────────────────────────────────

    def click_button_by_name(self, window_title: str, button_name: str) -> dict:
        """Click a button by its name in a window using Windows UI Automation.
        Falls back to error message if UIA is not available."""
        if not self.uia:
            return {"success": False, "message": "Windows UI Automation not available. Install uiautomation library."}
        return self.uia.click_button(window_title, button_name)

    def type_into_app(self, window_title: str, field_hint: str, text: str) -> dict:
        """Type text into a field in a window using Windows UI Automation.
        field_hint can be the field's name, placeholder, or label text."""
        if not self.uia:
            return {"success": False, "message": "Windows UI Automation not available. Install uiautomation library."}
        return self.uia.type_into_field(window_title, field_hint, text)

    def focus_app(self, window_title: str) -> dict:
        """Bring a window to the foreground. Uses UIA if available, otherwise Alt+Tab approach."""
        if self.uia:
            return self.uia.focus_window(window_title)
        # Fallback: use pyautogui Alt+Tab (unreliable but better than nothing)
        try:
            import pyautogui
            pyautogui.hotkey('alt', 'tab')
            return {"success": True, "message": f"Attempted to switch to '{window_title}' via Alt+Tab (UIA not available for precise focus)"}
        except Exception as e:
            return {"success": False, "message": f"Could not focus window: {e}"}

    def read_app_content(self, window_title: str) -> dict:
        """Read all visible text from a window using Windows UI Automation."""
        if not self.uia:
            return {"success": False, "message": "Windows UI Automation not available. Install uiautomation library."}
        return self.uia.get_window_text(window_title)

    def list_open_apps(self) -> dict:
        """List all currently open window titles using Windows UI Automation."""
        if not self.uia:
            return {"success": False, "message": "Windows UI Automation not available. Install uiautomation library."}
        return self.uia.list_open_windows()

    def close_app(self, app_name: str) -> dict:
        """Close an application window using UIA if available, otherwise taskkill on Windows."""
        if self.uia:
            res = self.uia.close_window(app_name)
            if res.get("success"):
                return res
        if self.os_type == "Windows":
            try:
                import subprocess
                subprocess.run(f'taskkill /F /FI "WINDOWTITLE eq *{app_name}*"', shell=True, capture_output=True)
                return {"success": True, "message": f"Closed '{app_name}'"}
            except Exception as e:
                return {"success": False, "message": f"Failed to close '{app_name}': {e}"}
        return {"success": False, "message": f"Close app not supported on {self.os_type}"}


    def take_screenshot(self) -> dict:
        """Takes a screenshot of the PC screen and saves it locally."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"pc_screenshot_{timestamp}.png"
        filepath = os.path.join(self.screenshots_dir, filename)

        try:
            print(f"[PC CONTROL] Capturing PC screen → {filepath}")
            screenshot = pyautogui.screenshot()
            screenshot.save(filepath)
            return {"success": True, "message": "PC screenshot saved", "path": filepath, "filepath": filepath}
        except Exception as e:
            print(f"[PC CONTROL] Screenshot error: {e}")
            return {"success": False, "message": f"PC screenshot failed: {e}"}

    def volume_up(self, steps: int = 5) -> dict:
        """Increase volume by N steps (each step = 2%)."""
        try:
            if self.os_type == "Darwin":
                subprocess.run(
                    'osascript -e "set volume output volume '
                    '(output volume of (get volume settings) + 20)"',
                    shell=True
                )
            else:
                for _ in range(steps):
                    pyautogui.press("volumeup")
            return {"success": True, "message": "Volume increased!"}
        except Exception as e:
            return {"success": False, "message": f"Volume up failed: {e}"}

    def volume_down(self, steps: int = 5) -> dict:
        """Decrease volume by N steps."""
        try:
            if self.os_type == "Darwin":
                subprocess.run(
                    'osascript -e "set volume output volume '
                    '(output volume of (get volume settings) - 20)"',
                    shell=True
                )
            else:
                for _ in range(steps):
                    pyautogui.press("volumedown")
            return {"success": True, "message": "Volume decreased!"}
        except Exception as e:
            return {"success": False, "message": f"Volume down failed: {e}"}

    def set_volume_level(self, level: int) -> dict:
        """Set volume to exact level 0-100 on Windows."""
        try:
            level = max(0, min(100, level))
            if self.os_type == "Windows":
                ps_cmd = (
                    f"$obj = New-Object -ComObject WScript.Shell; "
                    f"$obj.SendKeys([char]174 * 50); "
                    f"$obj.SendKeys([char]175 * {level // 2})"
                )
                subprocess.run(
                    ["powershell", "-Command", ps_cmd],
                    capture_output=True
                )
                return {"success": True, "message": f"Volume set to {level}%"}
            elif self.os_type == "Darwin":
                subprocess.run(
                    f'osascript -e "set volume output volume {level}"',
                    shell=True
                )
                return {"success": True, "message": f"Volume set to {level}%"}
            else:
                subprocess.run(
                    ["amixer", "-D", "pulse", "sset", "Master", f"{level}%"],
                    capture_output=True
                )
                return {"success": True, "message": f"Volume set to {level}%"}
        except Exception as e:
            return {"success": False, "message": f"Set volume failed: {e}"}

    def volume_max(self) -> dict:
        """Set volume to maximum."""
        try:
            if self.os_type == "Windows":
                for _ in range(50):
                    pyautogui.press("volumeup")
            elif self.os_type == "Darwin":
                subprocess.run(
                    'osascript -e "set volume output volume 100"',
                    shell=True
                )
            return {"success": True, "message": "Volume set to maximum!"}
        except Exception as e:
            return {"success": False, "message": f"Max volume failed: {e}"}

    def volume_mute(self) -> dict:
        """Mute/unmute system volume."""
        try:
            if self.os_type == "Darwin":
                subprocess.run(
                    'osascript -e "set volume output muted '
                    '(not (output muted of (get volume settings)))"',
                    shell=True
                )
            else:
                pyautogui.press("volumemute")
            return {"success": True, "message": "Volume toggled!"}
        except Exception as e:
            return {"success": False, "message": f"Mute failed: {e}"}

    def open_folder(self, folder_path: str = None) -> dict:
        """Open a folder dynamically in File Explorer by searching common roots and subdirectories (up to depth 3)."""
        try:
            target_path = None

            if folder_path and isinstance(folder_path, str) and folder_path.strip():
                clean_name = folder_path.strip().lower()
                # Strip common voice command prefixes/suffixes
                for strip_word in ["open ", "find ", "show ", "go to ", " folder", " directory", " dir"]:
                    clean_name = clean_name.replace(strip_word, "")
                clean_name = clean_name.strip()

                if not clean_name:
                    clean_name = folder_path.strip().lower()

                # 1. Direct path check — user gave an absolute path
                if os.path.isdir(folder_path):
                    target_path = folder_path
                elif os.path.isdir(clean_name):
                    target_path = clean_name
                else:
                    # 2. Build search roots — order matters: project > home > D: > other drives > C:
                    home = os.path.expanduser("~")
                    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

                    import string
                    all_drives = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]
                    # Prioritize non-C drives (D:, E:, F:) before C: to avoid matching system folders
                    non_c_drives = [d for d in all_drives if not d.upper().startswith("C")]
                    c_drives = [d for d in all_drives if d.upper().startswith("C")]

                    # Ordered search: project root → user home subfolders → non-C drives → C: user folders → C: root
                    search_roots = [project_root]
                    # Add common user subfolders
                    for sub in ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music"]:
                        p = os.path.join(home, sub)
                        if os.path.isdir(p):
                            search_roots.append(p)
                    search_roots.append(home)
                    search_roots.extend(non_c_drives)
                    search_roots.extend(c_drives)

                    # Remove duplicates while preserving order
                    seen = set()
                    unique_roots = []
                    for r in search_roots:
                        rn = os.path.normpath(r).lower()
                        if rn not in seen:
                            seen.add(rn)
                            unique_roots.append(r)
                    search_roots = unique_roots

                    # Recursive search helper (max depth)
                    def find_folder(roots, name, max_depth=3, exact_only=False):
                        """Search for a folder by name across roots up to max_depth levels deep."""
                        for root in roots:
                            if not os.path.isdir(root):
                                continue
                            result = self._scan_for_folder(root, name, max_depth, exact_only)
                            if result:
                                return result
                        return None

                    # Pass 1: Exact folder name match (case-insensitive)
                    target_path = find_folder(search_roots, clean_name, max_depth=3, exact_only=True)

                    # Pass 2: Substring match fallback
                    if not target_path:
                        target_path = find_folder(search_roots, clean_name, max_depth=2, exact_only=False)

            if not target_path or not os.path.exists(target_path):
                target_path = os.path.expanduser("~")
                print(f"[PC CONTROL] Folder not found, defaulting to home: {target_path}")

            if self.os_type == "Windows":
                subprocess.Popen(f'explorer "{target_path}"', shell=True)
            elif self.os_type == "Darwin":
                subprocess.Popen(["open", target_path])
            else:
                subprocess.Popen(["xdg-open", target_path])

            return {"success": True, "message": f"Opening folder: {target_path}"}
        except Exception as e:
            return {"success": False, "message": f"Could not open folder: {e}"}

    def _scan_for_folder(self, root: str, name: str, max_depth: int, exact_only: bool, _depth: int = 0) -> str:
        """Recursively scan for a folder matching `name` up to `max_depth` levels deep."""
        if _depth > max_depth:
            return None
        # Skip known system/junk directories
        SKIP_DIRS = {
            'windows', 'system32', 'syswow64', '$recycle.bin', 'recovery',
            'programdata', 'program files', 'program files (x86)',
            'appdata', 'node_modules', '__pycache__', '.git', '.vscode',
            'boot', 'perflogs', 'msocache', 'config.msi',
            'system volume information', 'winsxs', 'assembly',
        }
        try:
            for entry in os.scandir(root):
                if not entry.is_dir(follow_symlinks=False):
                    continue
                entry_lower = entry.name.lower()
                if entry_lower in SKIP_DIRS:
                    continue
                if exact_only:
                    if entry_lower == name:
                        return entry.path
                else:
                    if name in entry_lower:
                        return entry.path
            # Recurse into subdirectories
            if _depth < max_depth:
                for entry in os.scandir(root):
                    if not entry.is_dir(follow_symlinks=False):
                        continue
                    entry_lower = entry.name.lower()
                    if entry_lower in SKIP_DIRS:
                        continue
                    result = self._scan_for_folder(entry.path, name, max_depth, exact_only, _depth + 1)
                    if result:
                        return result
        except (PermissionError, OSError):
            pass
        return None

    def lock_pc(self) -> dict:
        """Locks the PC workstation screen."""
        try:
            print("[PC CONTROL] Locking workstation screen...")
            if self.os_type == "Windows":
                subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
            elif self.os_type == "Darwin":
                subprocess.run(["pmset", "displaysleepnow"])
            elif self.os_type == "Linux":
                subprocess.run(["xdg-screensaver", "lock"])
            return {"success": True, "message": "PC workstation locked"}
        except Exception as e:
            return {"success": False, "message": f"Lock workstation failed: {e}"}

    def type_text(self, text: str) -> dict:
        """Automates keyboard typing of text with a micro delay."""
        try:
            print(f"[PC CONTROL] Simulating typing of text: '{text}'")
            pyautogui.write(text, interval=0.05)
            return {"success": True, "message": f"Typed text: '{text}'"}
        except Exception as e:
            return {"success": False, "message": f"Typing failed: {e}"}

    def get_system_info(self) -> dict:
        """Get CPU, RAM, disk, and battery usage details."""
        import psutil
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            ram_used = round(ram.used / (1024**3), 1)
            ram_total = round(ram.total / (1024**3), 1)
            disk_free = round(disk.free / (1024**3), 1)
            disk_total = round(disk.total / (1024**3), 1)

            info = {
                "cpu": cpu_percent,
                "ram_used": ram_used,
                "ram_total": ram_total,
                "disk_free": disk_free,
                "disk_total": disk_total,
            }

            # Battery (if available)
            try:
                battery = psutil.sensors_battery()
                if battery:
                    info["battery"] = round(battery.percent)
                    info["plugged"] = battery.power_plugged
            except Exception:
                pass

            # Build spoken message
            message = (
                f"CPU at {cpu_percent}%, "
                f"RAM {ram_used} of {ram_total} GB used, "
                f"Disk {disk_free} GB free"
            )
            if "battery" in info:
                plug = "charging" if info["plugged"] else "on battery"
                message += f", Battery {info['battery']}% {plug}"

            return {"success": True, "message": message, "data": info}
        except Exception as e:
            return {"success": False, "message": f"Could not fetch system info: {e}"}

    def get_running_processes(self, top_n: int = 5) -> dict:
        """Get top CPU consuming processes."""
        import psutil
        try:
            processes = []
            for proc in psutil.process_iter(['name', 'cpu_percent', 'memory_percent']):
                try:
                    if proc.info['cpu_percent'] > 0:
                        processes.append(proc.info)
                except Exception:
                    pass

            # Sort by CPU usage
            processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
            top = processes[:top_n]

            if top:
                procs_text = ", ".join([f"{p['name']} ({p['cpu_percent']}% CPU)" for p in top])
                message = f"Top processes: {procs_text}"
            else:
                message = "No high-usage processes found"

            return {"success": True, "message": message, "processes": top}
        except Exception as e:
            return {"success": False, "message": f"Could not fetch processes: {e}"}

    def search_files(self, filename: str, search_dirs: list = None) -> dict:
        """Search all drives for matching files with smart directory skipping and timeout."""
        import time as _time

        if search_dirs is None:
            import string
            home = os.path.expanduser("~")
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            all_drives = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]
            non_c_drives = [d for d in all_drives if not d.upper().startswith("C")]
            c_drives = [d for d in all_drives if d.upper().startswith("C")]

            search_dirs = [project_root]
            # User home subfolders first (most likely locations)
            for sub in ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music"]:
                p = os.path.join(home, sub)
                if os.path.isdir(p):
                    search_dirs.append(p)
            search_dirs.append(home)
            search_dirs.extend(non_c_drives)
            search_dirs.extend(c_drives)

        SKIP_DIRS = {
            'windows', 'system32', 'syswow64', '$recycle.bin', 'recovery',
            'programdata', 'program files', 'program files (x86)',
            'appdata', 'node_modules', '__pycache__', '.git', '.vscode',
            'boot', 'perflogs', 'msocache', 'config.msi',
            'system volume information', 'winsxs', 'assembly',
        }

        found_files = []
        search_name = filename.lower().strip()
        start_time = _time.time()
        MAX_SEARCH_SECONDS = 10  # Don't hang forever on huge drive trees

        for search_dir in search_dirs:
            if _time.time() - start_time > MAX_SEARCH_SECONDS:
                break
            try:
                for root, dirs, files in os.walk(search_dir):
                    if _time.time() - start_time > MAX_SEARCH_SECONDS:
                        break
                    # Skip system and hidden folders
                    dirs[:] = [d for d in dirs if not d.startswith('.')
                               and d.lower() not in SKIP_DIRS]
                    
                    # Search folders first
                    for d in dirs:
                        if search_name in d.lower():
                            found_files.append(os.path.join(root, d))
                            if len(found_files) >= 10:
                                break
                    if len(found_files) >= 10:
                        break

                    # Search files
                    for file in files:
                        if search_name in file.lower():
                            found_files.append(os.path.join(root, file))
                            if len(found_files) >= 10:
                                break
                    if len(found_files) >= 10:
                        break
            except (PermissionError, OSError):
                continue

        if not found_files:
            return {"success": False, "message": f"No files found matching '{filename}'", "files": []}
        elif len(found_files) == 1:
            return {
                "success": True,
                "message": f"Found: {found_files[0]}",
                "files": found_files,
                "single": True,
                "path": found_files[0]
            }
        else:
            files_list = "\n".join([f"{i+1}. {f}" for i, f in enumerate(found_files[:5])])
            return {
                "success": True,
                "message": f"Found {len(found_files)} files. Which one?\n{files_list}",
                "files": found_files,
                "single": False,
                "needs_choice": True
            }

    def open_file_by_name(self, name: str) -> dict:
        """Search for a file by name and open it directly. Combines search + open for voice commands."""
        if not name or not name.strip():
            return {"success": False, "message": "What file should I open?"}

        clean_name = name.strip().lower()
        # Strip common voice command words
        for word in ["open ", "find ", "show ", "launch ", "start ", " file", " please"]:
            clean_name = clean_name.replace(word, "")
        clean_name = clean_name.strip()

        if not clean_name:
            return {"success": False, "message": "I didn't catch the file name."}

        print(f"[PC CONTROL] Searching for file: '{clean_name}'")
        result = self.search_files(clean_name)

        if result.get("single") and result.get("path"):
            return self.open_file(result["path"])
        elif result.get("files"):
            return result  # Multiple files found — caller handles choice
        else:
            return {"success": False, "message": f"Couldn't find any file matching '{name}'"}

    def open_file(self, filepath: str) -> dict:
        """Opens a file using the default OS application."""
        if not os.path.exists(filepath):
            return {"success": False, "message": f"File not found: {filepath}"}

        try:
            if self.os_type == "Windows":
                os.startfile(filepath)
            elif self.os_type == "Darwin":
                subprocess.Popen(["open", filepath])
            else:
                subprocess.Popen(["xdg-open", filepath])

            filename = os.path.basename(filepath)
            return {"success": True, "message": f"Opening {filename}"}
        except Exception as e:
            return {"success": False, "message": f"Could not open file: {e}"}

    # ──────────────────────────────────────────────
    #  CLIPBOARD MODULE
    # ──────────────────────────────────────────────

    def get_clipboard(self) -> dict:
        """Read text from clipboard."""
        try:
            import pyperclip
            text = pyperclip.paste()
            if text and text.strip():
                spoken = text[:200] + "..." if len(text) > 200 else text
                return {"success": True, "message": f"Clipboard contains: {spoken}", "content": text}
            else:
                return {"success": True, "message": "Clipboard is empty", "content": ""}
        except Exception as e:
            return {"success": False, "message": f"Could not read clipboard: {e}"}

    def set_clipboard(self, text: str) -> dict:
        """Copy text to clipboard."""
        try:
            import pyperclip
            pyperclip.copy(text)
            short = text[:50] + "..." if len(text) > 50 else text
            return {"success": True, "message": f"Copied to clipboard: {short}"}
        except Exception as e:
            return {"success": False, "message": f"Could not copy: {e}"}

    def paste_text(self) -> dict:
        """Simulate Ctrl+V to paste."""
        try:
            pyautogui.hotkey('ctrl', 'v')
            return {"success": True, "message": "Pasted!"}
        except Exception as e:
            return {"success": False, "message": f"Could not paste: {e}"}

    def copy_selected(self) -> dict:
        """Simulate Ctrl+C and return copied text."""
        try:
            import pyperclip
            import time
            pyautogui.hotkey('ctrl', 'c')
            time.sleep(0.3)
            content = pyperclip.paste()
            short = content[:80] + "..." if len(content) > 80 else content
            return {"success": True, "message": f"Copied: {short}", "content": content}
        except Exception as e:
            return {"success": False, "message": f"Could not copy: {e}"}

    # ──────────────────────────────────────────────
    #  SCREEN OCR MODULE
    # ──────────────────────────────────────────────

    def read_screen(self) -> dict:
        """Capture screen and perform OCR to read visible text."""
        try:
            import pytesseract
            from PIL import Image

            # Auto-detect Tesseract binary path on D: and C: drives
            possible_paths = [
                r"D:\Tesseract-OCR\tesseract.exe",
                r"D:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
            ]
            for p in possible_paths:
                if os.path.exists(p):
                    pytesseract.pytesseract.tesseract_cmd = p
                    break

            # Take screenshot
            screenshot = pyautogui.screenshot()

            # OCR
            text = pytesseract.image_to_string(screenshot)
            text = text.strip()

            if text:
                words = text.split()[:50]
                summary = " ".join(words)
                if len(text.split()) > 50:
                    summary += "..."
                return {"success": True, "message": f"Your screen shows: {summary}", "full_text": text}
            else:
                return {"success": True, "message": "Could not read text from screen", "full_text": ""}
        except ImportError:
            return {"success": False, "message": "Tesseract not installed. Please install it to use OCR."}
        except Exception as e:
            return {"success": False, "message": f"Screen read failed: {e}"}

    # ──────────────────────────────────────────────
    #  APP USAGE TRACKING
    # ──────────────────────────────────────────────

    def start_usage_tracking(self):
        """Start tracking GUI app usage in a background daemon thread."""
        if self.usage_tracking:
            return
        self.usage_tracking = True
        self._usage_thread = threading.Thread(target=self._track_usage_loop, daemon=True)
        self._usage_thread.start()
        print("[PC CONTROL] App usage tracking started")

    def _track_usage_loop(self):
        """Track running GUI apps every 10 seconds."""
        import psutil
        import time
        while self.usage_tracking:
            try:
                for proc in psutil.process_iter(['name']):
                    try:
                        name = proc.info['name'].replace('.exe', '').lower()
                        gui_apps = [
                            'chrome', 'firefox', 'code', 'notepad',
                            'winword', 'excel', 'spotify', 'discord',
                            'slack', 'teams', 'zoom', 'vlc', 'obs'
                        ]
                        if any(app in name for app in gui_apps):
                            if name not in self.app_usage:
                                self.app_usage[name] = 0
                            self.app_usage[name] += 10
                    except Exception:
                        continue
            except Exception:
                pass
            time.sleep(10)

    def get_app_usage_summary(self) -> dict:
        """Get summary of tracked app usage today."""
        if not self.app_usage:
            return {
                "success": True,
                "message": "No app usage tracked yet. JARVIS needs to be running longer."
            }

        sorted_apps = sorted(self.app_usage.items(), key=lambda x: x[1], reverse=True)[:5]

        usage_parts = []
        for app, seconds in sorted_apps:
            if seconds >= 3600:
                t = f"{seconds//3600}h {(seconds%3600)//60}m"
            elif seconds >= 60:
                t = f"{seconds//60} minutes"
            else:
                t = f"{seconds} seconds"
            usage_parts.append(f"{app}: {t}")

        message = "Today's usage: " + ", ".join(usage_parts)
        return {"success": True, "message": message, "data": sorted_apps}

    def screenshot_for_analysis(self) -> str:
        """Take screenshot, save copy to disk folder, and return as base64 string."""
        try:
            import base64
            import io
            from PIL import Image, ImageGrab

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"pc_screenshot_{timestamp}.png"
            filepath = os.path.join(self.screenshots_dir, filename)

            try:
                screenshot = pyautogui.screenshot()
            except Exception:
                screenshot = ImageGrab.grab()

            # Save full resolution copy to disk
            try:
                screenshot.save(filepath)
                print(f"[PC CONTROL] Capturing PC screen → {filepath}")
            except Exception as save_err:
                print(f"[PC CONTROL] Screenshot disk save error: {save_err}")

            # Resize to reduce tokens for API payload (max 1280px wide)
            max_width = 1280
            if screenshot.width > max_width:
                ratio = max_width / screenshot.width
                new_height = int(screenshot.height * ratio)
                screenshot = screenshot.resize(
                    (max_width, new_height), Image.LANCZOS
                )

            # Convert RGBA to RGB for JPEG compatibility
            if screenshot.mode in ("RGBA", "P"):
                screenshot = screenshot.convert("RGB")

            # Convert to base64
            buffer = io.BytesIO()
            screenshot.save(buffer, format='JPEG', quality=70)
            b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            return b64
        except Exception as e:
            print(f"[PC CONTROL] Screenshot for analysis error: {e}")
            return None



    def image_to_base64(self, filepath: str) -> str:
        """Convert image file to base64 string."""
        try:
            import base64
            import io
            from PIL import Image

            img = Image.open(filepath)

            # Resize if too large
            max_size = (1280, 1280)
            img.thumbnail(max_size, Image.LANCZOS)

            buffer = io.BytesIO()
            img.save(buffer, format='JPEG', quality=70)
            b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            return b64
        except Exception as e:
            print(f"[PC CONTROL] Image to base64 error: {e}")
            return None

    # ──────────────────────────────────────────────
    #  CHROME PROFILE & GMAIL COMPOSE AUTOMATION
    # ──────────────────────────────────────────────

    def get_chrome_profiles(self) -> dict:
        """Reads Google Chrome's Local State to dynamically discover all configured profiles.
        Returns a dict mapping folder name -> {name, gaia_name, email, folder}."""
        import json
        profiles = {}
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if not local_app_data:
            return profiles

        state_path = os.path.join(local_app_data, "Google", "Chrome", "User Data", "Local State")
        if not os.path.isfile(state_path):
            return profiles

        try:
            with open(state_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            cache = data.get("profile", {}).get("info_cache", {})
            for folder, info in cache.items():
                profiles[folder] = {
                    "folder": folder,
                    "name": info.get("name", ""),
                    "gaia_name": info.get("gaia_name", ""),
                    "email": info.get("user_name", "")
                }
        except Exception as e:
            print(f"[PC CONTROL] Error reading Chrome Local State: {e}")

        return profiles

    def find_chrome_profile(self, query: str = "") -> dict:
        """Finds the best matching Chrome profile dynamically by keyword or spoken email address."""
        profiles = self.get_chrome_profiles()
        if not profiles:
            return {"folder": "Default", "name": "Default", "email": ""}

        raw_q = (query or "").lower().strip()
        # Normalize spoken email representations (e.g. 'user zero eight at gmail dot com')
        clean_q = raw_q.replace(" at ", "@").replace(" dot ", ".").replace(" ", "")
        for word, digit in [("zero", "0"), ("one", "1"), ("two", "2"), ("three", "3"),
                            ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"),
                            ("eight", "8"), ("nine", "9")]:
            clean_q = clean_q.replace(word, digit)

        if not raw_q:
            # Default to 'Default' or first discovered profile
            return profiles.get("Default", list(profiles.values())[0])

        # 1. Exact or substring email match (e.g. user account email)
        for folder, p in profiles.items():
            email = p.get("email", "").lower()
            if email and (clean_q in email or email in clean_q):
                return p

        # 2. Match names or gaia names
        for folder, p in profiles.items():
            name = p.get("name", "").lower()
            gaia = p.get("gaia_name", "").lower()
            email = p.get("email", "").lower()

            if raw_q in name or raw_q in gaia or raw_q in email:
                return p

            # Dynamic domain check for academic/college profiles
            if any(w in raw_q for w in ("college", "university", "campus", "edu", "school", "faculty", "academic", "student")):
                if any(ext in email for ext in (".edu", ".ac.", "college", "university")) or any(ext in name for ext in ("college", "university", "edu")):
                    return p

            # Dynamic check for work / business profile
            if any(w in raw_q for w in ("work", "office", "business", "company")):
                if not any(ext in email for ext in ("@gmail.com", "@yahoo.", "@outlook.", "@hotmail.")):
                    return p

            # Dynamic check for personal profile
            if any(w in raw_q for w in ("personal", "primary", "private")):
                if not any(ext in email for ext in (".edu", ".ac.", "college", "university")):
                    return p

        # Fallback to Default or first available profile
        return profiles.get("Default", list(profiles.values())[0])

    def compose_gmail(self, recipient: str = "", subject: str = "", body: str = "", profile_name: str = "") -> dict:
        """Opens Google Chrome in the specified profile and pre-fills Gmail compose window.
        Replaces any open draft tab so tabs do not stack up repeatedly."""
        import urllib.parse
        import shutil

        # If an active draft was opened during this session, close it before opening the updated one
        if getattr(self, "active_gmail_open", False):
            try:
                self.focus_app("Chrome")
                time.sleep(0.2)
                pyautogui.hotkey('ctrl', 'w')
                time.sleep(0.3)
            except Exception as e:
                print(f"[PC CONTROL] Tab reuse error: {e}")

        profile = self.find_chrome_profile(profile_name)
        folder = profile.get("folder", "Default")
        display_name = profile.get("name") or profile.get("gaia_name") or folder

        to_quoted = urllib.parse.quote(recipient or "")
        su_quoted = urllib.parse.quote(subject or "")
        body_quoted = urllib.parse.quote(body or "")

        # Gmail Direct Web Compose URL
        url = f"https://mail.google.com/mail/?view=cm&fs=1&to={to_quoted}&su={su_quoted}&body={body_quoted}"

        # Find chrome.exe location on Windows
        chrome_exe = None
        for candidate in [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
            shutil.which("chrome.exe"),
            shutil.which("chrome")
        ]:
            if candidate and os.path.isfile(candidate):
                chrome_exe = candidate
                break

        try:
            if chrome_exe:
                cmd = [chrome_exe, f'--profile-directory={folder}', url]
                print(f"[PC CONTROL] Launching Chrome profile '{folder}' ({display_name}) with Gmail compose URL")
                subprocess.Popen(cmd)
            else:
                # Fallback to default browser
                import webbrowser
                webbrowser.open(url)

            self.active_gmail_open = True
            recip_text = f" to {recipient}" if recipient else ""
            return {
                "success": True,
                "message": f"Opened Gmail draft{recip_text} in Chrome ({display_name}).",
                "recipient": recipient,
                "subject": subject,
                "profile": display_name,
                "status": "drafted_on_screen"
            }
        except Exception as e:
            print(f"[PC CONTROL] Failed to launch Gmail compose: {e}")
            return {"success": False, "message": f"Failed to open Gmail: {e}"}

    def send_active_gmail(self) -> dict:
        """Brings Chrome to focus and triggers Ctrl+Enter to send the active Gmail compose draft."""
        try:
            # Focus Chrome window
            self.focus_app("Chrome")
            time.sleep(0.4)

            # Gmail universal send shortcut: Ctrl + Enter
            pyautogui.hotkey('ctrl', 'enter')
            print("[PC CONTROL] Triggered Ctrl+Enter in Gmail compose")
            self.active_gmail_open = False
            return {"success": True, "message": "Email sent successfully!"}
        except Exception as e:
            print(f"[PC CONTROL] Send email error: {e}")
            return {"success": False, "message": f"Failed to send email: {e}"}




