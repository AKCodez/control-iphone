"""AI brain that decides what actions to take based on iPhone screenshots."""

import json
import os

import anthropic

SYSTEM_PROMPT = """You are an AI agent controlling a real iPhone. You see screenshots of the phone and decide what action to take next.

You must respond with a JSON object containing:
- "thinking": Brief reasoning about what you see and what to do next (string)
- "action": One of the supported actions (object)
- "done": Whether the goal has been achieved (boolean)

Supported actions:
1. {"type": "tap", "x": <int>, "y": <int>} - Tap at screen coordinates
2. {"type": "double_tap", "x": <int>, "y": <int>} - Double tap
3. {"type": "long_press", "x": <int>, "y": <int>, "duration": <float>} - Long press (default 1s)
4. {"type": "swipe", "from_x": <int>, "from_y": <int>, "to_x": <int>, "to_y": <int>} - Swipe gesture
5. {"type": "type_text", "text": "<string>"} - Type text (tap the input field first)
6. {"type": "scroll_down"} - Scroll down
7. {"type": "scroll_up"} - Scroll up
8. {"type": "go_home"} - Press home button
9. {"type": "launch_app", "bundle_id": "<string>"} - Launch an app by bundle ID
10. {"type": "wait", "seconds": <float>} - Wait for something to load
11. {"type": "press_button", "name": "<home|volumeUp|volumeDown>"} - Press physical button

Common bundle IDs:
- Safari: com.apple.mobilesafari
- Settings: com.apple.Preferences
- Messages: com.apple.MobileSMS
- Photos: com.apple.mobileslideshow
- Camera: com.apple.camera
- Maps: com.apple.Maps
- Mail: com.apple.mobilemail
- Notes: com.apple.mobilenotes
- Calendar: com.apple.mobilecal
- Clock: com.apple.mobiletimer
- App Store: com.apple.AppStore

Respond ONLY with valid JSON. No markdown, no code fences."""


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
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=self.conversation_history,
        )

        assistant_text = response.content[0].text
        self.conversation_history.append({"role": "assistant", "content": assistant_text})

        # Keep conversation history manageable (last 20 turns)
        if len(self.conversation_history) > 40:
            self.conversation_history = self.conversation_history[-20:]

        return json.loads(assistant_text)

    def reset(self):
        self.conversation_history = []
