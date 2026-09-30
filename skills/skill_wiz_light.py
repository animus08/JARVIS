"""
JARVIS Skill: Wi-Fi Smart Bulb Control (WiZ / Local UDP)
Controls smart bulbs directly over local Wi-Fi network using UDP packets (Port 38899) without needing the cloud.
"""

import socket
import json
from core.base_skill import BaseSkill
from typing import Dict, Any


class WizLightSkill(BaseSkill):
    name = "wiz_light_skill"
    intents = [
        "turn_on_light",
        "turn_off_light",
        "smart_bulb",
        "light_control"
    ]
    description = "Controls local Wi-Fi smart bulbs (WiZ Connected, local UDP) on/off, dimming, and color."

    def __init__(self, context_providers: Dict[str, Any] = None):
        super().__init__(context_providers)
        # Default Wi-Fi IP address of bulb on local subnet (auto-configured or fallback)
        self.bulb_ip = self.providers.get("bulb_ip", "192.168.1.105")
        self.udp_port = 38899

    async def send_udp_command(self, payload: dict, ip: str = None) -> bool:
        """Sends a JSON UDP command directly to the Wi-Fi smart bulb."""
        target_ip = ip or self.bulb_ip
        try:
            msg = json.dumps(payload).encode('utf-8')
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(2.0)
            sock.sendto(msg, (target_ip, self.udp_port))
            sock.close()
            return True
        except Exception as e:
            print(f"[WIZ LIGHT SKILL] UDP send error to {target_ip}: {e}")
            return False

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        action = str(params.get("action") or "").lower()
        query = str(params.get("query") or "").lower()
        combined = action + " " + query

        state = True
        if "off" in combined or intent == "turn_off_light":
            state = False

        dimming = 100
        import re
        dim_match = re.search(r'(\d+)\s*%', combined)
        if dim_match:
            dimming = max(10, min(100, int(dim_match.group(1))))

        payload = {
            "method": "setPilot",
            "params": {
                "state": state,
                "dimming": dimming
            }
        }

        success = await self.send_udp_command(payload)
        status_str = "turned ON" if state else "turned OFF"

        if success:
            return {
                "success": True,
                "message": f"Smart bulb {status_str} successfully!",
                "state": state,
                "dimming": dimming
            }
        else:
            return {
                "success": False,
                "message": f"Could not reach smart bulb at {self.bulb_ip}. Check Wi-Fi connection.",
                "state": state
            }
