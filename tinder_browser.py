"""Tinder auto-browsing engine with human-like behavior and AI judgment."""

import base64
import io
import random
import time
from typing import Optional, Callable

from PIL import Image

from wda_client import WDAClient
from ai_brain import AIBrain


def compress_screenshot(b64_data: str, max_size_kb: int = 800) -> str:
    """Compress a base64 PNG screenshot to JPEG under max_size_kb."""
    img_bytes = base64.b64decode(b64_data)
    img = Image.open(io.BytesIO(img_bytes))

    # Resize to ~750px wide (plenty for AI judgment)
    if img.width > 750:
        ratio = 750 / img.width
        img = img.resize((750, int(img.height * ratio)), Image.LANCZOS)

    # Convert to JPEG with quality reduction until under limit
    for quality in (70, 50, 35):
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=quality)
        if buf.tell() <= max_size_kb * 1024:
            break

    return base64.b64encode(buf.getvalue()).decode()

TINDER_BUNDLE_ID = "com.cardify.tinder"

TINDER_JUDGE_PROMPT = """You are a brutally honest wingman judging a Tinder profile. You will see multiple photos from the same person. Decide: LIKE or PASS.

Strict preferences (only LIKE genuinely attractive women):
- Slim or athletic/toned body type is a MUST
- Attractive, feminine face with good bone structure
- Feminine energy and style — well put-together appearance
- Fit physique is a big plus
- All ethnicities welcome as long as they meet the attractiveness standard

Automatic PASS:
- Overweight, heavy, or stocky body type
- Can't clearly see face or body (if EVERY photo is neck-up only — she's hiding something, guaranteed)
- Masculine or androgynous presentation
- Heavy filters/snapchat filters that obscure real appearance
- Very low effort profile (1 blurry photo)
- Not conventionally attractive face
- Pregnant

Be VERY STRICT. The bar is HIGH. When in doubt, PASS.

Your reason should be a short, brutally stoic one-liner — dry humor, no sugarcoating, like a blunt best friend who doesn't care about feelings. Keep it under 10 words. Examples:
- "neck up only = body in witness protection"
- "filters doing more work than her"
- "she could bench press me, pass"
- "absolutely stunning, immediate right swipe"
- "face says yes, vibe says MLM"
- "gym selfie and she earned it"

Respond with ONLY a JSON object:
{"verdict": "LIKE" or "PASS", "reason": "<short brutal one-liner>"}"""

TINDER_SCREEN_PROMPT = """You see a Tinder app screenshot. What screen is this?

Respond with ONLY a JSON object:
{"screen": "<type>", "thinking": "<brief>"}

Types:
- "profile" — A profile card is showing (photo with name/age at bottom, X and heart buttons)
- "match" — "It's a Match!" screen or similar match popup
- "out_of_likes" — Out of likes / upgrade prompt / paywall
- "no_more" — "There's no one new around you" or similar empty state
- "popup" — Any popup, banner, or overlay blocking the profile
- "other" — Anything else (settings, chat, etc)

JSON only."""


class TinderBrowser:
    def __init__(
        self,
        wda: WDAClient,
        brain: AIBrain,
        on_update: Optional[Callable] = None,
    ):
        self.wda = wda
        self.brain = brain
        self.on_update = on_update
        self.W = wda.window_size()["width"]
        self.H = wda.window_size()["height"]
        self.stats = {"liked": 0, "passed": 0, "total": 0}
        self._stop_requested = False
        self._history = []

    def _notify(self, **kwargs):
        if self.on_update:
            self.on_update(**kwargs)

    def _pause(self, min_s: float, max_s: float):
        time.sleep(random.uniform(min_s, max_s))

    # ── Photo Navigation ─────────────────────────────────────────

    def _tap_next_photo(self):
        """Tap right side of the card to see next photo."""
        x = self.W - random.randint(30, 70)
        y = self.H // 3 + random.randint(-40, 40)
        self.wda.tap(x, y)

    def _tap_prev_photo(self):
        """Tap left side of the card to go back a photo."""
        x = random.randint(20, 60)
        y = self.H // 3 + random.randint(-40, 40)
        self.wda.tap(x, y)

    # ── Swipe Actions ────────────────────────────────────────────

    def _swipe_right(self):
        """Like — natural right swipe with variance."""
        cy = int(self.H * 0.45) + random.randint(-30, 30)
        start_x = self.W // 2 + random.randint(-30, 30)
        end_x = self.W - random.randint(20, 50)
        duration = random.uniform(0.12, 0.25)
        self.wda.swipe(start_x, cy, end_x, cy, duration=duration)

    def _swipe_left(self):
        """Pass — natural left swipe with variance."""
        cy = int(self.H * 0.45) + random.randint(-30, 30)
        start_x = self.W // 2 + random.randint(-30, 30)
        end_x = random.randint(20, 50)
        duration = random.uniform(0.12, 0.25)
        self.wda.swipe(start_x, cy, end_x, cy, duration=duration)

    # ── Human-like Browsing ──────────────────────────────────────

    def _browse_profile(self) -> list:
        """Browse through a profile's photos like a human.

        Returns list of screenshot base64 strings for AI judgment.
        """
        screenshots = []

        # Look at first photo
        ss = self.wda.screenshot_base64()
        screenshots.append(ss)
        self._notify(screenshot_base64=ss)

        # Decide how many photos to look at (2-5 taps, with randomness)
        num_taps = random.choices([1, 2, 3, 4, 5], weights=[0.1, 0.25, 0.35, 0.2, 0.1])[0]

        for i in range(num_taps):
            # Pause on current photo (reading time)
            if i == 0:
                self._pause(1.5, 3.5)  # First photo gets more attention
            else:
                self._pause(0.8, 2.5)

            # Tap to next photo
            self._tap_next_photo()
            self._pause(0.3, 0.6)

            # Capture this photo
            ss = self.wda.screenshot_base64()
            screenshots.append(ss)
            self._notify(screenshot_base64=ss)

        # Always go back to first photo before judging (natural behavior)
        if num_taps > 0:
            self._pause(0.5, 1.0)
            for _ in range(num_taps):
                self._tap_prev_photo()
                self._pause(0.1, 0.2)
            self._pause(0.5, 1.0)

        # Final pause before deciding
        self._pause(0.5, 1.5)

        return screenshots

    # ── AI Judgment ───────────────────────────────────────────────

    def _judge_profile(self, screenshots: list) -> dict:
        """Send photos to AI for judgment. Uses first + middle photo, compressed."""
        # Pick 1-2 key screenshots to judge (save tokens + size)
        to_judge = [screenshots[0]]  # Always include first
        if len(screenshots) > 2:
            to_judge.append(screenshots[len(screenshots) // 2])  # Middle photo

        content = [{"type": "text", "text": "Judge this Tinder profile from these photos:"}]
        for ss in to_judge:
            compressed = compress_screenshot(ss)
            content.append({
                "type": "image",
                "source": {"type": "base64", "media_type": "image/jpeg", "data": compressed},
            })

        response = self.brain.client.messages.create(
            model=self.brain.model,
            max_tokens=120,
            system=TINDER_JUDGE_PROMPT,
            messages=[{"role": "user", "content": content}],
        )
        return self.brain._parse_ai_response(response.content[0].text)

    def _detect_screen(self, screenshot_b64: str) -> str:
        """Detect what Tinder screen we're on."""
        compressed = compress_screenshot(screenshot_b64)
        response = self.brain.client.messages.create(
            model=self.brain.model,
            max_tokens=80,
            system=TINDER_SCREEN_PROMPT,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": f"Screen: {self.W}x{self.H}"},
                {"type": "image", "source": {
                    "type": "base64", "media_type": "image/jpeg", "data": compressed,
                }},
            ]}],
        )
        result = self.brain._parse_ai_response(response.content[0].text)
        return result.get("screen", "other")

    # ── Screen Handling ──────────────────────────────────────────

    def _handle_screen(self, screen_type: str) -> bool:
        """Handle non-profile screens. Returns True if we should continue."""
        if screen_type == "match":
            print("  Dismissing match popup...")
            self.wda.tap(self.W // 2, self.H // 2)
            self._pause(1.5, 2.5)
            return True

        elif screen_type == "popup":
            print("  Dismissing popup...")
            # Try tapping common dismiss locations: X button top-left/right, "No Thanks"
            self.wda.tap(self.W // 2, int(self.H * 0.75))  # "No Thanks" area
            self._pause(1.0, 1.5)
            return True

        elif screen_type == "out_of_likes":
            print("  Out of likes! Stopping.")
            return False

        elif screen_type == "no_more":
            print("  No more profiles! Stopping.")
            return False

        elif screen_type == "other":
            print("  Unknown screen, trying to go back...")
            self.wda.go_back()
            self._pause(1.0, 2.0)
            return True

        return True

    # ── Main Loop ────────────────────────────────────────────────

    def run(self, max_profiles: int = 50):
        """Main Tinder browsing loop."""
        print(f"\n{'='*60}")
        print(f"Tinder Browser — up to {max_profiles} profiles")
        print(f"{'='*60}\n")

        self._stop_requested = False
        self._history = []
        self.stats = {"liked": 0, "passed": 0, "total": 0}
        retries = 0

        self._notify(
            goal=f"Tinder: 0L / 0P (0/{max_profiles})",
            step=0, max_steps=max_profiles, status="running",
        )

        # Launch Tinder
        print("Launching Tinder...")
        self.wda.launch_app(TINDER_BUNDLE_ID)
        self._pause(2.5, 4.0)

        profile_num = 0
        while profile_num < max_profiles:
            if self._stop_requested:
                print("\nStopped by user.")
                self._notify(status="idle")
                break

            # Screenshot and detect screen
            ss = self.wda.screenshot_base64()
            self._notify(screenshot_base64=ss)
            screen_type = self._detect_screen(ss)
            print(f"\n  Screen: {screen_type}")

            if screen_type != "profile":
                can_continue = self._handle_screen(screen_type)
                if not can_continue:
                    break
                retries += 1
                if retries > 5:
                    print("  Too many non-profile screens, stopping.")
                    break
                continue

            retries = 0
            profile_num += 1
            print(f"--- Profile {profile_num}/{max_profiles} ---")
            self._notify(
                step=profile_num,
                goal=f"Tinder: {self.stats['liked']}L / {self.stats['passed']}P ({profile_num}/{max_profiles})",
            )

            # Browse photos like a human
            print("  Browsing photos...")
            photos = self._browse_profile()
            print(f"  Viewed {len(photos)} photos")

            # Judge
            try:
                verdict = self._judge_profile(photos)
            except Exception as e:
                print(f"  Judge error: {e}, defaulting to PASS")
                verdict = {"verdict": "PASS", "reason": "AI error"}

            decision = verdict.get("verdict", "PASS").upper()
            if decision not in ("LIKE", "PASS"):
                decision = "PASS"
            reason = verdict.get("reason", "")

            print(f"  Verdict: {decision} — {reason}")
            self._notify(thinking=f"{decision}: {reason}", action={"type": decision.lower(), "reason": reason})

            # Swipe
            if decision == "LIKE":
                self._swipe_right()
                self.stats["liked"] += 1
                print(f"  >>> LIKED")
            else:
                self._swipe_left()
                self.stats["passed"] += 1
                print(f"  <<< PASSED")

            self.stats["total"] += 1
            self._history.append({"step": profile_num, "action": {"type": decision.lower()}, "thinking": reason})
            self._notify(history=self._history)

            # Post-swipe pause
            self._pause(0.8, 1.8)

            # Occasional longer break every ~8-15 profiles
            if profile_num % random.randint(8, 15) == 0:
                brk = random.uniform(3.0, 7.0)
                print(f"  Taking a {brk:.0f}s break...")
                time.sleep(brk)

        # Done
        print(f"\n{'='*60}")
        print(f"Done: {self.stats['liked']} liked, {self.stats['passed']} passed, {self.stats['total']} total")
        print(f"{'='*60}")
        self._notify(
            status="completed",
            goal=f"Done: {self.stats['liked']}L / {self.stats['passed']}P / {self.stats['total']} total",
        )
        return self.stats
