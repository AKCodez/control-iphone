"""Main agent loop: screenshot -> AI decision -> execute action -> repeat."""

import hashlib
import os
import time
from typing import Callable, Optional

from wda_client import WDAClient
from ai_brain import AIBrain
from config import ACTION_DELAYS, STUCK_THRESHOLD, MAX_CONSECUTIVE_ERRORS, ERROR_RESET_THRESHOLD


class iPhoneAgent:
    def __init__(
        self,
        wda_url: str,
        model: str = "claude-sonnet-4-20250514",
        max_steps: int = 50,
        on_update: Optional[Callable] = None,
        save_screenshots: bool = False,
    ):
        self.wda = WDAClient(wda_url)
        self.brain = AIBrain(model=model)
        self.max_steps = max_steps
        self.on_update = on_update
        self.save_screenshots = save_screenshots
        self._stop_requested = False
        self.device = self.wda.device_info()
        print(f"Connected to {self.device.name} ({self.device.model})")
        print(f"Screen: {self.device.screen_width}x{self.device.screen_height}")

    def _notify(self, **kwargs):
        if self.on_update:
            self.on_update(**kwargs)

    def _clamp_coords(self, action: dict) -> dict:
        """Clamp x/y coordinates to screen bounds."""
        w, h = self.device.screen_width, self.device.screen_height
        for key in ("x", "y", "from_x", "from_y", "to_x", "to_y"):
            if key in action:
                upper = w if key.endswith("x") else h
                original = int(action[key])
                clamped = max(0, min(original, upper))
                if clamped != original:
                    print(f"  [CLAMP] {key}: {original} -> {clamped} (max {upper})")
                action[key] = clamped
        return action

    def execute_action(self, action: dict):
        action_type = action["type"]

        # Touch
        if action_type == "tap":
            self.wda.tap(action["x"], action["y"])
        elif action_type == "double_tap":
            self.wda.double_tap(action["x"], action["y"])
        elif action_type == "long_press":
            self.wda.long_press(action["x"], action["y"], action.get("duration", 1.0))
        elif action_type == "swipe":
            self.wda.swipe(action["from_x"], action["from_y"], action["to_x"], action["to_y"],
                           action.get("duration", 0.3))
        elif action_type == "drag":
            self.wda.drag(action["from_x"], action["from_y"], action["to_x"], action["to_y"],
                          action.get("duration", 1.0))
        elif action_type == "pinch_zoom_in":
            self.wda.pinch_zoom_in(action.get("x"), action.get("y"))
        elif action_type == "pinch_zoom_out":
            self.wda.pinch_zoom_out(action.get("x"), action.get("y"))

        # Keyboard
        elif action_type == "type_text":
            self.wda.type_text(action["text"])
        elif action_type == "press_key":
            self.wda.press_key(action["key"])
        elif action_type == "clear_text":
            self.wda.clear_text(action.get("length", 50))
        elif action_type == "dismiss_keyboard":
            self.wda.dismiss_keyboard()

        # Scrolling
        elif action_type == "scroll_down":
            self.wda.scroll_down()
        elif action_type == "scroll_up":
            self.wda.scroll_up()
        elif action_type == "scroll_left":
            self.wda.scroll_left()
        elif action_type == "scroll_right":
            self.wda.scroll_right()

        # Navigation gestures (Face ID)
        elif action_type == "go_home":
            self.wda.go_home()
        elif action_type == "go_back":
            self.wda.go_back()
        elif action_type == "app_switcher":
            self.wda.open_app_switcher()
        elif action_type == "switch_app":
            self.wda.switch_to_previous_app()
        elif action_type == "notification_center":
            self.wda.open_notification_center()
        elif action_type == "control_center":
            self.wda.open_control_center()
        elif action_type == "spotlight":
            self.wda.open_spotlight()

        # App management
        elif action_type == "launch_app":
            self.wda.launch_app(action["bundle_id"])
        elif action_type == "terminate_app":
            self.wda.terminate_app(action["bundle_id"])

        # Alerts
        elif action_type == "accept_alert":
            self.wda.accept_alert()
        elif action_type == "dismiss_alert":
            self.wda.dismiss_alert()

        # Hardware
        elif action_type == "press_button":
            self.wda.press_button(action["name"])
        elif action_type == "volume_up":
            self.wda.volume_up()
        elif action_type == "volume_down":
            self.wda.volume_down()
        elif action_type == "lock":
            self.wda.lock()
        elif action_type == "unlock":
            self.wda.unlock()

        # Wait
        elif action_type == "wait":
            self.wda.wait(action.get("seconds", 2.0))
        else:
            print(f"  Unknown action type: {action_type}")

    def run(self, goal: str):
        print(f"\n{'='*60}")
        print(f"Goal: {goal}")
        print(f"{'='*60}\n")

        self.brain.reset()
        self._stop_requested = False
        self._history = []
        screenshot_hashes: list[str] = []
        consecutive_errors = 0

        self._notify(goal=goal, step=0, max_steps=self.max_steps, status="running")

        if self.save_screenshots:
            os.makedirs("debug_screenshots", exist_ok=True)
            # Clean old screenshots from previous runs
            for f in os.listdir("debug_screenshots"):
                os.remove(os.path.join("debug_screenshots", f))

        for step in range(1, self.max_steps + 1):
            if self._stop_requested:
                print("\n  Stopped by user.")
                self._notify(status="idle")
                return False

            print(f"--- Step {step}/{self.max_steps} ---")

            # Take screenshot
            screenshot_b64 = self.wda.screenshot_base64()
            self._notify(screenshot_base64=screenshot_b64, step=step)

            if self.save_screenshots:
                import base64
                with open(f"debug_screenshots/step_{step:03d}.png", "wb") as f:
                    f.write(base64.b64decode(screenshot_b64))

            # Stuck detection
            img_hash = hashlib.md5(screenshot_b64.encode()).hexdigest()
            screenshot_hashes.append(img_hash)
            stuck_warning = ""
            if len(screenshot_hashes) >= STUCK_THRESHOLD:
                recent = screenshot_hashes[-STUCK_THRESHOLD:]
                if len(set(recent)) == 1:
                    stuck_warning = (
                        "\n\nWARNING: The screen has not changed for the last "
                        f"{STUCK_THRESHOLD} steps. You may be stuck. "
                        "Try a different approach — tap somewhere else, scroll, "
                        "go home, or launch the app directly."
                    )
                    print(f"  [STUCK DETECTED]")

            # Ask AI what to do
            try:
                # Inject stuck warning into the goal text if needed
                effective_goal = goal + stuck_warning
                decision = self.brain.decide_action(
                    screenshot_b64,
                    effective_goal,
                    self.device.screen_width,
                    self.device.screen_height,
                )
                consecutive_errors = 0
            except Exception as e:
                consecutive_errors += 1
                print(f"  AI error ({consecutive_errors}): {e}")
                self._notify(status="running", thinking=f"AI error: {e}")

                if consecutive_errors >= ERROR_RESET_THRESHOLD:
                    print("  Resetting conversation due to repeated errors.")
                    self.brain.reset()

                if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                    print(f"  Aborting: {MAX_CONSECUTIVE_ERRORS} consecutive AI errors.")
                    self._notify(status="failed")
                    return False

                time.sleep(2)
                continue

            thinking = decision.get("thinking", "")
            action = decision.get("action", {})
            done = decision.get("done", False)

            print(f"  Thinking: {thinking}")
            print(f"  Action: {action}")

            self._notify(thinking=thinking, action=action)

            if done:
                # Verify by taking a fresh screenshot and confirming
                time.sleep(0.5)
                verify_screenshot = self.wda.screenshot_base64()
                self._notify(screenshot_base64=verify_screenshot)
                try:
                    verify = self.brain.decide_action(
                        verify_screenshot,
                        f"VERIFY: Is this goal completed? Goal: {goal}",
                        self.device.screen_width,
                        self.device.screen_height,
                    )
                    if verify.get("done", False):
                        print(f"\n  Goal achieved! (verified)")
                        self._history.append({"step": step, "action": action, "thinking": thinking})
                        self._notify(status="completed", history=self._history)
                        return True
                    else:
                        print(f"  Verification failed, continuing...")
                        self._notify(thinking=f"Verification: {verify.get('thinking', '')}")
                        continue
                except Exception:
                    # If verification fails, trust the original decision
                    print(f"\n  Goal achieved!")
                    self._history.append({"step": step, "action": action, "thinking": thinking})
                    self._notify(status="completed", history=self._history)
                    return True

            # Clamp coordinates BEFORE executing
            action = self._clamp_coords(action)

            # Track history
            self._history.append({"step": step, "action": action, "thinking": thinking})
            self._notify(history=self._history)

            # Execute the action (retry with fresh session on 404)
            try:
                self.execute_action(action)
            except Exception as e:
                print(f"  Action failed: {e}")
                if "404" in str(e):
                    print("  Re-creating WDA session...")
                    try:
                        self.wda._create_session()
                        self.execute_action(action)
                    except Exception as e2:
                        print(f"  Retry failed: {e2}")

            # Per-action delay
            delay = ACTION_DELAYS.get(action.get("type", ""), 0.5)
            if delay > 0:
                time.sleep(delay)

        print(f"\n  Reached max steps ({self.max_steps}) without completing goal.")
        self._notify(status="failed")
        self._history = []
        return False
