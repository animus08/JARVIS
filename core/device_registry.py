# WIRELESS ADB SETUP:
# 1. On your Android phone: Settings → Developer Options → Wireless Debugging
# 2. Note the IP address and port shown on screen
# 3. On your PC, open terminal and run: adb connect <IP>:<PORT>
# 4. Run: adb devices — you should see your phone listed as "device"
# 5. Update config/devices.json with your phone's IP:PORT as adb_serial

"""
JARVIS AI System - Device Registry
Manages device discovery and status tracking via ADB for Android devices.
Broadcasts live device status to the UI over WebSocket.
"""

import os
import json
import asyncio
import subprocess


class DeviceRegistry:
    """Manages connected devices (phones via ADB, PC always online)."""

    def __init__(self, ws_manager, config_path="config/devices.json"):
        self.ws_manager = ws_manager

        # Resolve config path relative to project root
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        full_path = os.path.join(base_dir, config_path)

        try:
            with open(full_path, "r", encoding="utf-8") as f:
                config = json.load(f)
        except FileNotFoundError:
            print(f"[REGISTRY] WARNING: Config file not found at {full_path}")
            config = {"devices": []}
        except json.JSONDecodeError as e:
            print(f"[REGISTRY] WARNING: Invalid JSON in config: {e}")
            config = {"devices": []}

        self.devices = {}
        for device in config.get("devices", []):
            device_entry = {**device, "connected": False}
            if device.get("type") == "pc":
                device_entry["connected"] = True
            self.devices[device["id"]] = device_entry
        print(f"[REGISTRY] Loaded {len(self.devices)} devices from config")

    def reload_config(self):
        """Reloads the devices.json config from disk to apply changes dynamically."""
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        full_path = os.path.join(base_dir, "config/devices.json")
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            for d_cfg in config.get("devices", []):
                d_id = d_cfg["id"]
                if d_id in self.devices:
                    self.devices[d_id]["adb_serial"] = d_cfg.get("adb_serial")
                    self.devices[d_id]["display_label"] = d_cfg.get("display_label")
                    self.devices[d_id]["name"] = d_cfg.get("name")
            print("[REGISTRY] Config reloaded successfully from disk")
        except Exception as e:
            print(f"[REGISTRY] Failed to reload config: {e}")

    async def discover(self):
        """Run 'adb devices' and update connection status for all Android devices."""
        self.reload_config()
        connected_serials = set()

        try:
            result = subprocess.run(
                ["adb", "devices"],
                capture_output=True,
                text=True,
                timeout=10
            )
            # Parse stdout: skip first line ("List of devices attached"),
            # then each line is "<serial>\t<status>"
            lines = result.stdout.strip().split("\n")
            for line in lines[1:]:  # skip header
                line = line.strip()
                if not line:
                    continue
                parts = line.split("\t")
                if len(parts) >= 2 and parts[1] == "device":
                    connected_serials.add(parts[0])

            print(f"[REGISTRY] ADB devices found: {connected_serials if connected_serials else 'none'}")

        except FileNotFoundError:
            print("[REGISTRY] WARNING: ADB not found — phone control disabled")
            print("[REGISTRY] Install ADB: https://developer.android.com/tools/releases/platform-tools")
        except subprocess.TimeoutExpired:
            print("[REGISTRY] WARNING: ADB command timed out")
        except Exception as e:
            print(f"[REGISTRY] WARNING: ADB error — {e}")

        # Update connection status for each device
        for device_id, device in self.devices.items():
            if device["type"] == "pc":
                device["connected"] = True
            elif device["type"] == "android":
                serial = device.get("adb_serial")
                is_connected = serial in connected_serials
                print(f"[REGISTRY DEBUG] {device_id}: serial='{serial}' (type: {type(serial)}), in connected_serials={is_connected}")
                device["connected"] = is_connected

        await self.broadcast_status()

    async def broadcast_status(self):
        """Broadcast the connection status of every device to the UI."""
        for device_id, device in self.devices.items():
            await self.ws_manager.broadcast({
                "type": "device_status",
                "device_id": device["id"],
                "connected": device["connected"],
                "name": device["display_label"],
                "icon": device["icon"]
            })

    async def start_ping_loop(self):
        """Periodically re-discover devices every 30 seconds."""
        while True:
            await asyncio.sleep(30)
            try:
                await self.discover()
            except Exception as e:
                print(f"[REGISTRY] Ping loop error: {e}")

    def get_device(self, device_id: str) -> dict | None:
        """Return device dict by ID, or None if not found."""
        return self.devices.get(device_id)

    def get_connected_android_devices(self) -> list:
        """Return list of all connected Android devices."""
        return [
            d for d in self.devices.values()
            if d["type"] == "android" and d["connected"]
        ]

    def get_all_android_serials(self) -> list:
        """Return list of adb_serial values for all connected Android devices."""
        return [
            d["adb_serial"]
            for d in self.devices.values()
            if d["type"] == "android" and d["connected"] and d.get("adb_serial")
        ]
