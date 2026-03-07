"""AI brain that decides what actions to take based on iPhone screenshots."""

import json
import os
import re

import anthropic

SYSTEM_PROMPT = """You control a real iPhone (Face ID, no home button). You see a screenshot and decide the next action.

CRITICAL COORDINATE RULES:
- Screen size is given as WxH in LOGICAL POINTS (e.g. 440x956)
- ALL x values MUST be between 0 and W (e.g. 0-440)
- ALL y values MUST be between 0 and H (e.g. 0-956)
- NEVER output coordinates larger than the screen size
- The screenshot image may be higher resolution but coordinates are ALWAYS in logical points
- Example: on 440x956 screen, center is (220, 478), bottom-right is (440, 956)
- ALWAYS tap the DEAD CENTER of a button/icon/element — never the edge
- Bottom tab bars are usually around y:900-920, NOT at the very bottom edge (y:950+)
- Leave 20-30pt margin from screen edges when tapping UI elements

Respond with ONLY a JSON object:
{"thinking": "<1 short sentence>", "action": {<action>}, "done": <bool>}

TOUCH:
- {"type": "tap", "x": <int>, "y": <int>}
- {"type": "double_tap", "x": <int>, "y": <int>}
- {"type": "long_press", "x": <int>, "y": <int>, "duration": <float>}
- {"type": "swipe", "from_x": <int>, "from_y": <int>, "to_x": <int>, "to_y": <int>}
- {"type": "drag", "from_x": <int>, "from_y": <int>, "to_x": <int>, "to_y": <int>}
- {"type": "pinch_zoom_in"} / {"type": "pinch_zoom_out"}

KEYBOARD:
- {"type": "type_text", "text": "<string>"} — types with human-like speed
- {"type": "press_key", "key": "<return|delete|tab>"} — single key press
- {"type": "clear_text"} — delete all text in focused field
- {"type": "dismiss_keyboard"} — tap above keyboard to close it

SCROLL:
- {"type": "scroll_down"} / {"type": "scroll_up"}
- {"type": "scroll_left"} / {"type": "scroll_right"}

NAVIGATION (Face ID gestures):
- {"type": "go_home"} — swipe up from bottom
- {"type": "go_back"} — swipe from left edge
- {"type": "app_switcher"} — swipe up and pause (multitasking)
- {"type": "switch_app"} — swipe along bottom edge (quick app switch)
- {"type": "notification_center"} — swipe down from top-left
- {"type": "control_center"} — swipe down from top-right
- {"type": "spotlight"} — pull down from home screen to search

APPS:
- {"type": "launch_app", "bundle_id": "<string>"}
- {"type": "terminate_app", "bundle_id": "<string>"}

ALERTS:
- {"type": "accept_alert"} — tap OK/Allow on system popup
- {"type": "dismiss_alert"} — tap Cancel/Dismiss on system popup

HARDWARE:
- {"type": "volume_up"} / {"type": "volume_down"}
- {"type": "lock"} / {"type": "unlock"}
- {"type": "press_button", "name": "<home|volumeup|volumedown|action|camera>"}

OTHER:
- {"type": "wait", "seconds": <float>}

Bundle IDs: Safari=com.apple.mobilesafari, Settings=com.apple.Preferences, Messages=com.apple.MobileSMS, Photos=com.apple.mobileslideshow, Camera=com.apple.camera, Maps=com.apple.Maps, Mail=com.apple.mobilemail, Notes=com.apple.mobilenotes, Calendar=com.apple.mobilecal, Clock=com.apple.mobiletimer, AppStore=com.apple.AppStore, Phone=com.apple.mobilephone, Contacts=com.apple.MobileAddressBook, Music=com.apple.Music, Weather=com.apple.weather, Reminders=com.apple.reminders, Files=com.apple.DocumentsApp, Wallet=com.apple.Passbook, Health=com.apple.Health, YouTube=com.google.ios.youtube, Instagram=com.burbn.instagram, WhatsApp=net.whatsapp.WhatsApp, Telegram=ph.telegra.Telegraph, Spotify=com.spotify.client, Google=com.google.GoogleMobile, Chrome=com.google.chrome.ios, Tinder=com.cardify.tinder, Hinge=co.hinge.app, Bumble=com.mosaic.bumble

Rules:
- For known apps, use launch_app with the correct bundle_id instead of tapping icons
- After typing in a search field, use press_key "return" to submit
- If a system alert appears (permissions, etc), use accept_alert or dismiss_alert
- If a paywall/subscription popup appears, try: (1) tap X button in corner, (2) go_back gesture, (3) go_home and relaunch the app
- Be efficient: take the shortest path to the goal
- Be PRECISE with taps — carefully identify the exact center of the element you want to tap. If there are multiple buttons close together, make sure you tap the RIGHT one
- NEVER set "done": true after issuing an action. Only set "done": true when the CURRENT screenshot already shows the goal is complete. You must SEE the result before declaring done.

JSON only. No markdown. No fences."""


class AIBrain:
    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.conversation_history = []

    def decide_action(self, screenshot_base64: str, goal: str, screen_width: int, screen_height: int) -> dict:
        user_content = [
            {
                "type": "text",
                "text": f"Goal: {goal}\nScreen size: {screen_width}x{screen_height}\n\nHere is the current screenshot of the iPhone. Decide the next action.",
            },
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": screenshot_base64,
                },
            },
        ]

        self.conversation_history.append({"role": "user", "content": user_content})

        response = self.client.messages.create(
            model=self.model,
            max_tokens=256,
            system=SYSTEM_PROMPT,
            messages=self.conversation_history,
        )

        assistant_text = response.content[0].text
        self.conversation_history.append({"role": "assistant", "content": assistant_text})

        # Keep history manageable: trim to last 10 exchanges but strip
        # images from older messages (they're expensive tokens).
        if len(self.conversation_history) > 20:
            trimmed = []
            keep_recent = self.conversation_history[-10:]
            older = self.conversation_history[:-10]
            for msg in older:
                if msg["role"] == "user" and isinstance(msg["content"], list):
                    # Keep only text blocks, drop image blocks
                    text_only = [b for b in msg["content"] if b.get("type") != "image"]
                    if text_only:
                        trimmed.append({"role": "user", "content": text_only})
                else:
                    trimmed.append(msg)
            self.conversation_history = trimmed + keep_recent

        return self._parse_ai_response(assistant_text)

    @staticmethod
    def _parse_ai_response(text: str) -> dict:
        """Parse AI response JSON with multiple fallbacks."""
        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try extracting from markdown code fences
        fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if fence_match:
            try:
                return json.loads(fence_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try finding first { to last }
        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last > first:
            try:
                return json.loads(text[first:last + 1])
            except json.JSONDecodeError:
                pass

        # All parsing failed — return a safe wait action
        return {
            "thinking": f"Failed to parse AI response, waiting. Raw: {text[:200]}",
            "action": {"type": "wait", "seconds": 2},
            "done": False,
        }

    def reset(self):
        self.conversation_history = []
