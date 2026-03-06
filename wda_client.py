"""WebDriverAgent HTTP client for controlling an iPhone."""

import base64
import time
from dataclasses import dataclass

import requests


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
        self._create_session()

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _session_url(self, path: str) -> str:
        return f"{self.base_url}/session/{self.session_id}{path}"

    def _create_session(self):
        resp = requests.post(
            self._url("/session"),
            json={"capabilities": {}},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        self.session_id = data["sessionId"]
        print(f"WDA session created: {self.session_id}")

    def device_info(self) -> DeviceInfo:
        resp = requests.get(self._url("/status"), timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()["value"]
        # Get window size
        size = self.window_size()
        return DeviceInfo(
            name=data.get("ios", {}).get("deviceName", "Unknown"),
            model=data.get("ios", {}).get("productType", "Unknown"),
            screen_width=size["width"],
            screen_height=size["height"],
        )

    def window_size(self) -> dict:
        resp = requests.get(
            self._session_url("/window/size"),
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()["value"]

    def screenshot_base64(self) -> str:
        resp = requests.get(
            self._url("/screenshot"),
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()["value"]

    def screenshot_bytes(self) -> bytes:
        return base64.b64decode(self.screenshot_base64())

    def tap(self, x: int, y: int):
        requests.post(
            self._session_url("/wda/tap/0"),
            json={"x": x, "y": y},
            timeout=self.timeout,
        ).raise_for_status()

    def double_tap(self, x: int, y: int):
        requests.post(
            self._session_url("/wda/doubleTap"),
            json={"x": x, "y": y},
            timeout=self.timeout,
        ).raise_for_status()

    def long_press(self, x: int, y: int, duration: float = 1.0):
        requests.post(
            self._session_url("/wda/touchAndHold"),
            json={"x": x, "y": y, "duration": duration},
            timeout=self.timeout,
        ).raise_for_status()

    def swipe(self, from_x: int, from_y: int, to_x: int, to_y: int, duration: float = 0.5):
        requests.post(
            self._session_url("/wda/dragfromtoforduration"),
            json={
                "fromX": from_x,
                "fromY": from_y,
                "toX": to_x,
                "toY": to_y,
                "duration": duration,
            },
            timeout=self.timeout,
        ).raise_for_status()

    def scroll_down(self):
        size = self.window_size()
        cx = size["width"] // 2
        self.swipe(cx, size["height"] * 3 // 4, cx, size["height"] // 4)

    def scroll_up(self):
        size = self.window_size()
        cx = size["width"] // 2
        self.swipe(cx, size["height"] // 4, cx, size["height"] * 3 // 4)

    def type_text(self, text: str):
        requests.post(
            self._session_url("/wda/keys"),
            json={"value": list(text)},
            timeout=self.timeout,
        ).raise_for_status()

    def press_button(self, name: str):
        """Press a physical button. name: 'home', 'volumeUp', 'volumeDown'."""
        requests.post(
            self._session_url("/wda/pressButton"),
            json={"name": name},
            timeout=self.timeout,
        ).raise_for_status()

    def go_home(self):
        self.press_button("home")

    def lock(self):
        requests.post(self._session_url("/wda/lock"), timeout=self.timeout).raise_for_status()

    def unlock(self):
        requests.post(self._session_url("/wda/unlock"), timeout=self.timeout).raise_for_status()

    def launch_app(self, bundle_id: str):
        requests.post(
            self._session_url("/wda/apps/launch"),
            json={"bundleId": bundle_id},
            timeout=self.timeout,
        ).raise_for_status()

    def terminate_app(self, bundle_id: str):
        requests.post(
            self._session_url("/wda/apps/terminate"),
            json={"bundleId": bundle_id},
            timeout=self.timeout,
        ).raise_for_status()

    def get_source(self) -> dict:
        """Get the current UI element tree (useful for debugging)."""
        resp = requests.get(
            self._session_url("/source"),
            json={"format": "json"},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()["value"]

    def wait(self, seconds: float):
        time.sleep(seconds)
