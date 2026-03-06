"""Main agent loop: screenshot → AI decision → execute action → repeat."""

import time

from wda_client import WDAClient
from ai_brain import AIBrain


class iPhoneAgent:
    def __init__(self, wda_url: str, model: str = "claude-sonnet-4-20250514", max_steps: int = 50):
        self.wda = WDAClient(wda_url)
        self.brain = AIBrain(model=model)
        self.max_steps = max_steps
        self.device = self.wda.device_info()
        print(f"Connected to {self.device.name} ({self.device.model})")
        print(f"Screen: {self.device.screen_width}x{self.device.screen_height}")

    def execute_action(self, action: dict):
        action_type = action["type"]

        if action_type == "tap":
            self.wda.tap(action["x"], action["y"])
        elif action_type == "double_tap":
            self.wda.double_tap(action["x"], action["y"])
        elif action_type == "long_press":
            self.wda.long_press(action["x"], action["y"], action.get("duration", 1.0))
        elif action_type == "swipe":
            self.wda.swipe(action["from_x"], action["from_y"], action["to_x"], action["to_y"])
        elif action_type == "type_text":
            self.wda.type_text(action["text"])
        elif action_type == "scroll_down":
            self.wda.scroll_down()
        elif action_type == "scroll_up":
            self.wda.scroll_up()
        elif action_type == "go_home":
            self.wda.go_home()
        elif action_type == "launch_app":
            self.wda.launch_app(action["bundle_id"])
        elif action_type == "wait":
            self.wda.wait(action.get("seconds", 2.0))
        elif action_type == "press_button":
            self.wda.press_button(action["name"])
        else:
            print(f"  Unknown action type: {action_type}")

    def run(self, goal: str):
        print(f"\n{'='*60}")
        print(f"Goal: {goal}")
        print(f"{'='*60}\n")

        self.brain.reset()

        for step in range(1, self.max_steps + 1):
            print(f"--- Step {step}/{self.max_steps} ---")

            # Take screenshot
            screenshot_b64 = self.wda.screenshot_base64()

            # Ask AI what to do
            try:
                decision = self.brain.decide_action(
                    screenshot_b64,
                    goal,
                    self.device.screen_width,
                    self.device.screen_height,
                )
            except Exception as e:
                print(f"  AI error: {e}")
                time.sleep(2)
                continue

            thinking = decision.get("thinking", "")
            action = decision.get("action", {})
            done = decision.get("done", False)

            print(f"  Thinking: {thinking}")
            print(f"  Action: {action}")

            if done:
                print(f"\n  Goal achieved!")
                return True

            # Execute the action
            try:
                self.execute_action(action)
            except Exception as e:
                print(f"  Action failed: {e}")

            # Brief pause to let the UI settle
            time.sleep(0.5)

        print(f"\n  Reached max steps ({self.max_steps}) without completing goal.")
        return False
