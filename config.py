"""Centralized configuration constants."""

# WebDriverAgent
DEFAULT_WDA_URL = "http://localhost:8100"

# Claude model
DEFAULT_MODEL = "claude-sonnet-4-20250514"

# Agent limits
MAX_STEPS = 50
STUCK_THRESHOLD = 3          # identical screenshots before warning
MAX_CONSECUTIVE_ERRORS = 5   # abort goal after this many AI errors
ERROR_RESET_THRESHOLD = 3    # reset conversation after this many errors

# Dashboard
DASHBOARD_PORT = 8080

# Per-action delays (seconds)
ACTION_DELAYS = {
    # Touch
    "tap": 0.4,
    "double_tap": 0.4,
    "long_press": 0.3,
    "swipe": 0.4,
    "drag": 0.3,
    "pinch_zoom_in": 0.5,
    "pinch_zoom_out": 0.5,
    # Keyboard (type_text has its own per-char delays)
    "type_text": 0.1,
    "press_key": 0.2,
    "clear_text": 0.3,
    "dismiss_keyboard": 0.4,
    # Scroll
    "scroll_down": 0.5,
    "scroll_up": 0.5,
    "scroll_left": 0.5,
    "scroll_right": 0.5,
    # Navigation
    "go_home": 1.0,
    "go_back": 0.5,
    "app_switcher": 1.0,
    "switch_app": 1.0,
    "notification_center": 0.5,
    "control_center": 0.5,
    "spotlight": 0.8,
    # Apps
    "launch_app": 1.5,
    "terminate_app": 0.5,
    # Alerts
    "accept_alert": 0.5,
    "dismiss_alert": 0.5,
    # Hardware
    "press_button": 0.3,
    "volume_up": 0.2,
    "volume_down": 0.2,
    "lock": 1.0,
    "unlock": 1.0,
    # Other
    "wait": 0.0,
}
