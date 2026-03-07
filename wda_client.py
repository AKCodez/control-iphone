"""WebDriverAgent HTTP client for controlling an iPhone.

Full human-like interaction layer for Face ID iPhones (no home button).
Coordinates are in logical points (not pixels).
"""

import base64
import random
import time
from dataclasses import dataclass

import requests

# Fast human typing ~120-150 WPM with natural variance
TYPING_BURST_MIN = 2       # min chars per burst
TYPING_BURST_MAX = 7       # max chars per burst
TYPING_BURST_PAUSE_MIN = 0.03   # min pause between bursts (s)
TYPING_BURST_PAUSE_MAX = 0.12   # max pause between bursts (s)
TYPING_THINK_CHANCE = 0.08      # 8% chance of a longer "thinking" pause
TYPING_THINK_PAUSE_MIN = 0.2    # thinking pause range
TYPING_THINK_PAUSE_MAX = 0.6


@dataclass
class DeviceInfo:
    name: str
    model: str
    screen_width: int
    screen_height: int


class WDAClient:
    """Communicates with WebDriverAgent running on an iPhone."""

    def __init__(self, wda_url: str, timeout: float = 30.0):
        self.base_url = wda_url.rstrip("/")
        self.timeout = timeout
        self.session_id = None
        self._screen_size = None
        self._create_session()

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _session_url(self, path: str) -> str:
        return f"{self.base_url}/session/{self.session_id}{path}"

    def _post(self, path: str, json: dict = None, session: bool = True):
        url = self._session_url(path) if session else self._url(path)
        resp = requests.post(url, json=json or {}, timeout=self.timeout)
        resp.raise_for_status()
        return resp

    def _get(self, path: str, session: bool = True):
        url = self._session_url(path) if session else self._url(path)
        resp = requests.get(url, timeout=self.timeout)
        resp.raise_for_status()
        return resp

    def _create_session(self):
        resp = requests.post(
            self._url("/session"),
            json={"capabilities": {}},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        self.session_id = data["sessionId"]
        self._screen_size = None
        print(f"WDA session created: {self.session_id}")

    # ── Device Info ──────────────────────────────────────────────

    def device_info(self) -> DeviceInfo:
        resp = self._get("/status", session=False)
        data = resp.json()["value"]
        size = self.window_size()
        return DeviceInfo(
            name=data.get("ios", {}).get("deviceName", "Unknown"),
            model=data.get("ios", {}).get("productType", "Unknown"),
            screen_width=size["width"],
            screen_height=size["height"],
        )

    def window_size(self) -> dict:
        if self._screen_size:
            return self._screen_size
        resp = self._get("/window/size")
        self._screen_size = resp.json()["value"]
        return self._screen_size

    # ── Screenshots ──────────────────────────────────────────────

    def screenshot_base64(self) -> str:
        resp = self._get("/screenshot", session=False)
        return resp.json()["value"]

    def screenshot_bytes(self) -> bytes:
        return base64.b64decode(self.screenshot_base64())

    # ── Touch Actions ────────────────────────────────────────────

    def tap(self, x: int, y: int):
        self._post("/wda/tap", {"x": x, "y": y})

    def double_tap(self, x: int, y: int):
        self._post("/wda/doubleTap", {"x": x, "y": y})

    def long_press(self, x: int, y: int, duration: float = 1.0):
        self._post("/wda/touchAndHold", {"x": x, "y": y, "duration": duration})

    def swipe(self, from_x: int, from_y: int, to_x: int, to_y: int, duration: float = 0.3):
        self._post("/wda/dragfromtoforduration", {
            "fromX": from_x, "fromY": from_y,
            "toX": to_x, "toY": to_y,
            "duration": duration,
        })

    def drag(self, from_x: int, from_y: int, to_x: int, to_y: int, duration: float = 1.0):
        """Long press then drag (for moving icons, sliders, etc)."""
        self._post("/wda/dragfromtoforduration", {
            "fromX": from_x, "fromY": from_y,
            "toX": to_x, "toY": to_y,
            "duration": duration,
        })

    def pinch(self, x: int, y: int, scale: float, velocity: float):
        """Pinch gesture. scale <1 = pinch in (zoom out), >1 = pinch out (zoom in).
        velocity: positive = outward, negative = inward."""
        self._post("/wda/pinch", {
            "x": x, "y": y,
            "scale": scale,
            "velocity": velocity,
        })

    def pinch_zoom_in(self, x: int = None, y: int = None):
        """Zoom in at center or given point."""
        size = self.window_size()
        x = x or size["width"] // 2
        y = y or size["height"] // 2
        self.pinch(x, y, scale=2.0, velocity=2.0)

    def pinch_zoom_out(self, x: int = None, y: int = None):
        """Zoom out at center or given point."""
        size = self.window_size()
        x = x or size["width"] // 2
        y = y or size["height"] // 2
        self.pinch(x, y, scale=0.5, velocity=-2.0)

    # ── Scrolling ────────────────────────────────────────────────

    def scroll_down(self):
        size = self.window_size()
        cx = size["width"] // 2
        self.swipe(cx, size["height"] * 3 // 4, cx, size["height"] // 4)

    def scroll_up(self):
        size = self.window_size()
        cx = size["width"] // 2
        self.swipe(cx, size["height"] // 4, cx, size["height"] * 3 // 4)

    def scroll_left(self):
        """Swipe left (e.g. next page in apps)."""
        size = self.window_size()
        cy = size["height"] // 2
        self.swipe(size["width"] * 3 // 4, cy, size["width"] // 4, cy)

    def scroll_right(self):
        """Swipe right (e.g. previous page)."""
        size = self.window_size()
        cy = size["height"] // 2
        self.swipe(size["width"] // 4, cy, size["width"] * 3 // 4, cy)

    # ── Keyboard & Text ──────────────────────────────────────────

    def type_text(self, text: str):
        """Type text like a fast human (~120-150 WPM).

        Sends variable-size bursts (2-7 chars) with random pauses.
        Occasionally adds a longer 'thinking' pause mid-sentence for realism.
        Burst sizes and speeds vary randomly to avoid robotic patterns.
        """
        i = 0
        while i < len(text):
            # Random burst size
            burst = random.randint(TYPING_BURST_MIN, TYPING_BURST_MAX)
            chunk = text[i:i + burst]
            self._post("/wda/keys", {"value": list(chunk)})
            i += len(chunk)

            if i < len(text):
                # Occasional longer "thinking" pause (before spaces/punctuation feels natural)
                if random.random() < TYPING_THINK_CHANCE:
                    time.sleep(random.uniform(TYPING_THINK_PAUSE_MIN, TYPING_THINK_PAUSE_MAX))
                else:
                    # Fast random pause between bursts
                    time.sleep(random.uniform(TYPING_BURST_PAUSE_MIN, TYPING_BURST_PAUSE_MAX))


    def type_text_fast(self, text: str):
        """Type all text instantly (no per-key delay)."""
        self._post("/wda/keys", {"value": list(text)})

    def press_key(self, key: str):
        """Press a single special key. Common keys:
        - '\\n' or 'return' — Return/Enter/Go/Search
        - '\\b' or 'delete' — Backspace/Delete
        - '\\t' or 'tab' — Tab (if available)
        """
        key_map = {
            "return": "\n", "enter": "\n", "go": "\n", "search": "\n",
            "delete": "\b", "backspace": "\b",
            "tab": "\t",
        }
        actual = key_map.get(key.lower(), key)
        self._post("/wda/keys", {"value": [actual]})

    def clear_text(self, length: int = 50):
        """Clear text by selecting all and deleting."""
        # Select all: triple-tap then delete
        self.press_key("delete")
        for _ in range(length):
            self.press_key("delete")

    def dismiss_keyboard(self):
        """Dismiss keyboard by tapping above it (roughly mid-screen)."""
        size = self.window_size()
        self.tap(size["width"] // 2, size["height"] // 3)

    # ── Face ID Navigation Gestures ──────────────────────────────

    def go_home(self):
        """Go to home screen. Uses WDA's pressButton which handles Face ID devices natively."""
        self.press_button("home")

    def open_app_switcher(self):
        """Swipe up slowly from bottom — open multitasking view."""
        size = self.window_size()
        cx = size["width"] // 2
        self.swipe(cx, size["height"] - 10, cx, size["height"] // 2, duration=0.5)

    def go_back(self):
        """Swipe from left edge — navigate back in apps."""
        size = self.window_size()
        cy = size["height"] // 2
        self.swipe(5, cy, size["width"] // 2, cy, duration=0.2)

    def open_notification_center(self):
        """Swipe down from top-left — open notifications."""
        size = self.window_size()
        self.swipe(size["width"] // 4, 5, size["width"] // 4, size["height"] // 2)

    def open_control_center(self):
        """Swipe down from top-right — open control center."""
        size = self.window_size()
        self.swipe(size["width"] - 30, 5, size["width"] - 30, size["height"] // 2)

    def open_spotlight(self):
        """Swipe down from middle of home screen — open Spotlight search."""
        size = self.window_size()
        cx = size["width"] // 2
        cy = size["height"] // 2
        self.swipe(cx, cy, cx, cy + size["height"] // 4, duration=0.3)

    def switch_to_previous_app(self):
        """Swipe right along bottom edge — switch to last used app."""
        size = self.window_size()
        self.swipe(5, size["height"] - 10, size["width"] - 5, size["height"] - 10, duration=0.15)

    def reachability(self):
        """Swipe down on bottom edge — pull screen down for one-handed use."""
        size = self.window_size()
        cx = size["width"] // 2
        bottom = size["height"] - 10
        self.swipe(cx, bottom, cx, bottom + 20, duration=0.1)

    # ── Hardware Buttons ─────────────────────────────────────────

    def press_button(self, name: str):
        """Press a physical button. Supported: home, volumeup, volumedown, action, camera."""
        # Normalize common aliases
        name_map = {
            "volumeUp": "volumeup", "volumeDown": "volumedown",
            "volume_up": "volumeup", "volume_down": "volumedown",
        }
        self._post("/wda/pressButton", {"name": name_map.get(name, name)})

    def volume_up(self):
        self.press_button("volumeUp")

    def volume_down(self):
        self.press_button("volumeDown")

    def take_screenshot_button(self):
        """Simulate pressing side + volume up (hardware screenshot).
        Note: Not reliably supported via WDA; use screenshot_bytes() to capture instead."""
        # pressButton("snapshot") is not supported on most devices
        # Simultaneous volume_up + action button can't be done via single WDA call
        pass

    # ── Screen Lock ──────────────────────────────────────────────

    def lock(self):
        self._post("/wda/lock")

    def unlock(self):
        self._post("/wda/unlock")

    def is_locked(self) -> bool:
        resp = self._get("/wda/locked")
        return resp.json().get("value", False)

    # ── App Management ───────────────────────────────────────────

    def launch_app(self, bundle_id: str):
        self._post("/wda/apps/launch", {"bundleId": bundle_id})

    def terminate_app(self, bundle_id: str):
        self._post("/wda/apps/terminate", {"bundleId": bundle_id})

    def activate_app(self, bundle_id: str):
        """Bring a running app to the foreground."""
        self._post("/wda/apps/activate", {"bundleId": bundle_id})

    def app_state(self, bundle_id: str) -> int:
        """Get app state: 1=not running, 2=background, 4=foreground."""
        resp = self._post("/wda/apps/state", {"bundleId": bundle_id})
        return resp.json().get("value", 0)

    # ── Orientation ──────────────────────────────────────────────

    def get_orientation(self) -> str:
        resp = self._get("/orientation")
        return resp.json().get("value", "PORTRAIT")

    def set_orientation(self, orientation: str):
        """Set orientation: PORTRAIT, LANDSCAPE, UIA_DEVICE_ORIENTATION_PORTRAIT_UPSIDEDOWN."""
        self._post("/orientation", {"orientation": orientation})

    # ── Alerts / Dialogs ─────────────────────────────────────────

    def get_alert_text(self) -> str:
        """Get text of current system alert/popup. Returns '' if no alert."""
        try:
            resp = self._get("/alert/text")
            return resp.json().get("value", "")
        except (requests.HTTPError, Exception):
            return ""

    def has_alert(self) -> bool:
        """Check if a system alert is currently showing."""
        return bool(self.get_alert_text())

    def accept_alert(self):
        """Tap 'OK'/'Allow'/'Accept' on system alert. No-op if no alert."""
        try:
            self._post("/alert/accept")
        except requests.HTTPError:
            pass

    def dismiss_alert(self):
        """Tap 'Cancel'/'Dismiss'/'Don't Allow' on system alert. No-op if no alert."""
        try:
            self._post("/alert/dismiss")
        except requests.HTTPError:
            pass

    # ── Debug ────────────────────────────────────────────────────

    def get_source(self) -> dict:
        """Get the current UI element tree."""
        resp = requests.get(
            self._session_url("/source"),
            json={"format": "json"},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()["value"]

    def wait(self, seconds: float):
        time.sleep(seconds)
