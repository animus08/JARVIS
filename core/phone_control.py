"""
JARVIS AI System - Phone Control Module
Provides key control functions over Android devices using ADB commands.
"""

import os
import time
import subprocess
from datetime import datetime


class PhoneController:
    """Controls connected Android phones via ADB."""

    def __init__(self, device_registry):
        self.registry = device_registry
        self.adb = "adb"  # ADB command (must be in PATH)

        # Ensure screenshots folder exists under project root
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.screenshots_dir = os.path.join(base_dir, "screenshots")
        os.makedirs(self.screenshots_dir, exist_ok=True)

    def _run_adb(self, serial: str, *args) -> tuple[bool, str]:
        """Builds and runs an ADB command for a specific serial.
        
        Returns:
            (True, stdout) on success.
            (False, stderr) on failure.
        """
        cmd = [self.adb, "-s", serial] + list(args)
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                return True, result.stdout.strip()
            else:
                return False, result.stderr.strip()
        except FileNotFoundError:
            return False, "ADB not installed"
        except subprocess.TimeoutExpired:
            return False, "ADB command timed out"
        except Exception as e:
            return False, str(e)

    def unlock_phone(self, device_id: str) -> dict:
        """Wakes and unlocks a specific Android phone."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected") or not device.get("adb_serial"):
            return {"success": False, "message": f"{device_id.replace('_', ' ').title()} is offline or not found"}

        serial = device["adb_serial"]

        # Wake screen (Keyevent 26 = Power Button)
        success, err = self._run_adb(serial, "shell", "input", "keyevent", "26")
        if not success:
            return {"success": False, "message": f"Failed to wake screen: {err}"}

        # Sleep briefly for screen wake transition
        time.sleep(0.5)

        # Swipe up to dismiss lockscreen (X1 Y1 X2 Y2 Duration)
        success, err = self._run_adb(serial, "shell", "input", "swipe", "540", "1600", "540", "800")
        if not success:
            return {"success": False, "message": f"Failed to swipe unlock: {err}"}

        return {"success": True, "message": f"Unlocked {device['display_label']}"}

    def unlock_all_phones(self) -> dict:
        """Unlocks all connected Android phones."""
        devices = self.registry.get_connected_android_devices()
        if not devices:
            return {"success": False, "message": "No Android phones are online"}

        unlocked_count = 0
        errors = []
        for d in devices:
            res = self.unlock_phone(d["id"])
            if res["success"]:
                unlocked_count += 1
            else:
                errors.append(f"{d['display_label']}: {res['message']}")

        if unlocked_count == 0:
            return {"success": False, "message": f"Failed to unlock devices: {', '.join(errors)}"}
        elif errors:
            return {"success": True, "message": f"Unlocked {unlocked_count} devices, failed: {', '.join(errors)}"}
        else:
            return {"success": True, "message": f"Unlocked {unlocked_count} devices"}

    def open_app(self, device_id: str, app_name: str) -> dict:
        """Opens a specific app on a specific Android phone."""
        APP_PACKAGES = {
            "youtube": "com.google.android.youtube",
            "chrome": "com.android.chrome",
            "spotify": "com.spotify.music",
            "instagram": "com.instagram.android",
            "whatsapp": "com.whatsapp",
            "camera": "com.android.camera2",
            "settings": "com.android.settings",
            "maps": "com.google.android.apps.maps",
            "calculator": "com.android.calculator2",
            "gallery": "com.google.android.apps.photos"
        }

        pkg = APP_PACKAGES.get(app_name.lower().strip())
        if not pkg:
            return {"success": False, "message": f"App '{app_name}' package mapping not found"}

        device = self.registry.get_device(device_id)
        if not device or not device.get("connected") or not device.get("adb_serial"):
            return {"success": False, "message": f"{device_id.replace('_', ' ').title()} is offline or not found"}

        serial = device["adb_serial"]

        # Run monkey tool to launch package category LAUNCHER
        success, err = self._run_adb(
            serial, "shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1"
        )
        if not success:
            return {"success": False, "message": f"Failed to open {app_name}: {err}"}

        return {"success": True, "message": f"Opened {app_name.title()} on {device['display_label']}"}

    def open_app_all_phones(self, app_name: str) -> dict:
        """Opens a specific app on all connected Android phones."""
        devices = self.registry.get_connected_android_devices()
        if not devices:
            return {"success": False, "message": "No Android phones are online"}

        opened_count = 0
        errors = []
        for d in devices:
            res = self.open_app(d["id"], app_name)
            if res["success"]:
                opened_count += 1
            else:
                errors.append(f"{d['display_label']}: {res['message']}")

        if opened_count == 0:
            return {"success": False, "message": f"Failed to open {app_name}: {', '.join(errors)}"}
        elif errors:
            return {"success": True, "message": f"Opened {app_name.title()} on {opened_count} devices, failed: {', '.join(errors)}"}
        else:
            return {"success": True, "message": f"Opened {app_name.title()} on {opened_count} devices"}

    def set_volume(self, device_id: str, level: int) -> dict:
        """Sets the media volume on a specific Android phone."""
        # Level check: 0-15
        level = max(0, min(15, level))

        device = self.registry.get_device(device_id)
        if not device or not device.get("connected") or not device.get("adb_serial"):
            return {"success": False, "message": f"{device_id.replace('_', ' ').title()} is offline or not found"}

        serial = device["adb_serial"]

        success, err = self._run_adb(serial, "shell", "media", "volume", "--stream", "3", "--set", str(level))
        if not success:
            return {"success": False, "message": f"Failed to set volume: {err}"}

        return {"success": True, "message": f"Volume set to {level} on {device['display_label']}"}

    def take_screenshot(self, device_id: str) -> dict:
        """Takes a screenshot of the phone screen and saves it locally."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected") or not device.get("adb_serial"):
            return {"success": False, "message": f"{device_id.replace('_', ' ').title()} is offline or not found"}

        serial = device["adb_serial"]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{device_id}_{timestamp}.png"
        filepath = os.path.join(self.screenshots_dir, filename)

        # Run adb exec-out screencap -p and capture binary stdout directly
        cmd = [self.adb, "-s", serial, "exec-out", "screencap", "-p"]
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=15)
            if result.returncode == 0 and result.stdout:
                with open(filepath, "wb") as f:
                    f.write(result.stdout)
                return {"success": True, "message": f"Screenshot saved to screenshots/{filename}"}
            else:
                stderr = result.stderr.decode("utf-8", errors="ignore").strip()
                return {"success": False, "message": f"Screenshot failed: {stderr}"}
        except FileNotFoundError:
            return {"success": False, "message": "ADB not installed"}
        except Exception as e:
            return {"success": False, "message": f"Error saving screenshot: {e}"}

    def open_url(self, device_id: str, url: str) -> dict:
        """Opens a web URL or deep link (like YouTube) on a specific Android phone."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected") or not device.get("adb_serial"):
            return {"success": False, "message": f"{device_id.replace('_', ' ').title()} is offline or not found"}

        serial = device["adb_serial"]
        success, err = self._run_adb(serial, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", f'"{url}"')
        if not success:
            return {"success": False, "message": f"Failed to open link: {err}"}
        return {"success": True, "message": f"Opened link on {device['display_label']}"}

    def open_url_all_phones(self, url: str) -> dict:
        """Opens a web URL on all connected Android phones."""
        devices = self.registry.get_connected_android_devices()
        if not devices:
            return {"success": False, "message": "No Android phones are online"}

        opened_count = 0
        for d in devices:
            res = self.open_url(d["id"], url)
            if res["success"]:
                opened_count += 1
        return {"success": True, "message": f"Opened link on {opened_count} phones"}

    # ──────────────────────────────────────────────
    #  WHATSAPP MODULE
    # ──────────────────────────────────────────────

    def send_whatsapp_message(self, device_id: str, contact: str, message: str) -> dict:
        """Opens WhatsApp with a pre-filled message using Android Intent."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}

        serial = device["adb_serial"]

        try:
            import urllib.parse
            encoded_msg = urllib.parse.quote(message)

            success, err = self._run_adb(
                serial, "shell", "am", "start", "-a", "android.intent.action.VIEW",
                "-d", f"whatsapp://send?text={encoded_msg}",
                "com.whatsapp"
            )

            if success:
                time.sleep(2)
                return {
                    "success": True,
                    "message": f"WhatsApp opened with message ready. Select {contact} and send!"
                }
            else:
                return {"success": False, "message": f"WhatsApp failed: {err}"}
        except Exception as e:
            return {"success": False, "message": f"WhatsApp error: {e}"}

    def open_whatsapp_contact(self, device_id: str, contact_name: str) -> dict:
        """Opens WhatsApp and searches for a specific contact."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}

        serial = device["adb_serial"]

        result = self.open_app(device_id, "whatsapp")
        if not result["success"]:
            return result

        time.sleep(2)

        # KEYCODE_SEARCH = 84
        success, _ = self._run_adb(serial, "shell", "input", "keyevent", "84")
        time.sleep(1)

        success, _ = self._run_adb(
            serial, "shell", "input", "text", contact_name.replace(" ", "%s")
        )

        return {
            "success": True,
            "message": f"Searching for {contact_name} in WhatsApp"
        }

    # ──────────────────────────────────────────────
    #  BATTERY MODULE
    # ──────────────────────────────────────────────

    def get_battery_level(self, device_id: str) -> dict:
        """Checks the battery percentage and charging status via ADB dumpsys."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}

        serial = device["adb_serial"]

        success, output = self._run_adb(serial, "shell", "dumpsys", "battery")

        if not success:
            return {"success": False, "message": f"Could not check battery: {output}"}

        try:
            level = None
            plugged = False

            for line in output.split('\n'):
                line = line.strip()
                if 'level:' in line:
                    level = int(line.split(':')[1].strip())
                if 'AC powered: true' in line or \
                   'USB powered: true' in line or \
                   'Wireless powered: true' in line:
                    plugged = True

            if level is not None:
                status = "charging" if plugged else "on battery"
                name = device.get("display_label", device_id)
                return {
                    "success": True,
                    "message": f"{name} battery is at {level}%, {status}",
                    "level": level,
                    "plugged": plugged
                }
            else:
                return {"success": False, "message": "Could not parse battery level"}
        except Exception as e:
            return {"success": False, "message": f"Battery parse error: {e}"}

    def get_all_batteries(self) -> dict:
        """Checks battery levels for all connected Android devices."""
        devices = self.registry.get_connected_android_devices()
        if not devices:
            return {"success": False, "message": "No phones connected"}

        results = []
        for d in devices:
            result = self.get_battery_level(d["id"])
            if result["success"]:
                results.append(result["message"])

        if results:
            return {"success": True, "message": " | ".join(results)}
        else:
            return {"success": False, "message": "Could not read any battery levels"}

    # ──────────────────────────────────────────────
    #  NOTIFICATIONS MODULE
    # ──────────────────────────────────────────────

    def get_notifications(self, device_id: str, limit: int = 5) -> dict:
        """Reads active notifications from phone via ADB dumpsys."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}

        serial = device["adb_serial"]

        success, output = self._run_adb(serial, "shell", "dumpsys", "notification", "--noredact")

        if not success:
            return {"success": False, "message": f"Could not read notifications: {output}"}

        try:
            notifications = []
            lines = output.split('\n')

            for i, line in enumerate(lines):
                if 'android.title' in line and '=' in line:
                    title = line.split('=')[-1].strip()
                    title = title.replace('Bundle[{', '').replace('}]', '')
                    if title and len(title) > 1 and len(title) < 100:
                        text = ""
                        for j in range(i, min(i + 5, len(lines))):
                            if 'android.text' in lines[j] and '=' in lines[j]:
                                text = lines[j].split('=')[-1].strip()[:80]
                                break
                        notifications.append({"title": title[:60], "text": text})
                        if len(notifications) >= limit:
                            break

            if notifications:
                notif_text = ". ".join([
                    f"{n['title']}: {n['text']}" if n['text'] else n['title']
                    for n in notifications[:3]
                ])
                name = device.get("display_label", device_id)
                return {
                    "success": True,
                    "message": f"{name} notifications: {notif_text}",
                    "notifications": notifications
                }
            else:
                return {
                    "success": True,
                    "message": "No notifications found or notifications are hidden"
                }
        except Exception as e:
            return {"success": False, "message": f"Notification parse error: {e}"}

    # ──────────────────────────────────────────────
    #  MUSIC CONTROL MODULE
    # ──────────────────────────────────────────────

    def music_play_pause(self, device_id: str) -> dict:
        """Toggles media play/pause state via ADB keyevent 85."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}
        serial = device["adb_serial"]
        success, err = self._run_adb(serial, "shell", "input", "keyevent", "85")
        name = device.get("display_label", device_id)
        if success:
            return {"success": True, "message": f"Play/Pause toggled on {name}"}
        return {"success": False, "message": f"Media control failed: {err}"}

    def music_next(self, device_id: str) -> dict:
        """Skips to next media track via ADB keyevent 87."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}
        serial = device["adb_serial"]
        success, err = self._run_adb(serial, "shell", "input", "keyevent", "87")
        name = device.get("display_label", device_id)
        return {"success": success, "message": f"Next track on {name}" if success else f"Failed: {err}"}

    def music_previous(self, device_id: str) -> dict:
        """Skips to previous media track via ADB keyevent 88."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}
        serial = device["adb_serial"]
        success, err = self._run_adb(serial, "shell", "input", "keyevent", "88")
        name = device.get("display_label", device_id)
        return {"success": success, "message": f"Previous track on {name}" if success else f"Failed: {err}"}

    def play_song_spotify(self, device_id: str, song_name: str) -> dict:
        """Opens Spotify and searches for a song via intent."""
        import urllib.parse

        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}
        serial = device["adb_serial"]

        open_result = self.open_app(device_id, "spotify")
        if not open_result["success"]:
            return {"success": False, "message": "Could not open Spotify"}

        time.sleep(2.5)

        encoded = urllib.parse.quote(song_name)
        success, err = self._run_adb(
            serial, "shell", "am", "start",
            "-a", "android.intent.action.SEARCH",
            "-p", "com.spotify.music",
            "--es", "query", song_name
        )

        name = device.get("display_label", device_id)
        if success:
            return {
                "success": True,
                "message": f"Searching Spotify for '{song_name}' on {name}"
            }
        return {"success": False, "message": f"Spotify search failed: {err}"}

    def play_song_youtube(self, device_id: str, song_name: str) -> dict:
        """Opens YouTube and searches for a song via intent."""
        device = self.registry.get_device(device_id)
        if not device or not device.get("connected"):
            return {"success": False, "message": f"{device_id} is offline"}
        serial = device["adb_serial"]

        open_result = self.open_app(device_id, "youtube")
        if not open_result["success"]:
            return {"success": False, "message": "Could not open YouTube"}

        time.sleep(3)

        success, err = self._run_adb(
            serial, "shell", "am", "start",
            "-a", "android.intent.action.SEARCH",
            "-p", "com.google.android.youtube",
            "--es", "query", song_name
        )

        name = device.get("display_label", device_id)
        if success:
            return {
                "success": True,
                "message": f"Searching YouTube for '{song_name}' on {name}"
            }
        return {"success": False, "message": f"YouTube search failed: {err}"}

    def music_all_phones(self, action: str) -> dict:
        """Applies a media control action to all connected phones."""
        devices = self.registry.get_connected_android_devices()
        if not devices:
            return {"success": False, "message": "No phones connected"}

        results = []
        for d in devices:
            if action == "next":
                r = self.music_next(d["id"])
            elif action == "previous":
                r = self.music_previous(d["id"])
            else:
                r = self.music_play_pause(d["id"])
            results.append(r["message"])

        return {"success": True, "message": " | ".join(results)}


