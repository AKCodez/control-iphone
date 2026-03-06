# iPhone AI Control Agent — Project Plan

## Goal
Build a system running on Mac that can control a physical iPhone and perform human-like actions autonomously, driven by an AI vision model.

---

## Architecture

```
Mac (Python agent)
  │
  ├── AI Brain (Claude API - vision model)
  │     • Receives iPhone screenshots
  │     • Reasons about what it sees
  │     • Decides next action (tap, swipe, type, etc.)
  │
  ├── Agent Loop
  │     • screenshot → AI decision → execute → repeat
  │     • Tracks progress toward a goal
  │     • Stops when goal is achieved or max steps hit
  │
  └── WDA Client (HTTP)
        │
        ▼
  iPhone (USB or Wi-Fi)
    └── WebDriverAgent (XCTest-based)
          • REST API on port 8100
          • Screenshots, taps, swipes, text input
          • App launch/terminate
          • UI element tree
```

---

## Components to Build

### 1. `wda_client.py` — WebDriverAgent HTTP Client
- Connects to WDA running on iPhone
- Exposes Python methods for all actions:
  - `tap(x, y)`, `double_tap(x, y)`, `long_press(x, y)`
  - `swipe(from_x, from_y, to_x, to_y)`
  - `type_text(text)`
  - `scroll_up()`, `scroll_down()`
  - `go_home()`, `lock()`, `unlock()`
  - `launch_app(bundle_id)`, `terminate_app(bundle_id)`
  - `screenshot_base64()`, `screenshot_bytes()`
  - `get_source()` — UI element tree for debugging

### 2. `ai_brain.py` — AI Decision Engine
- Sends screenshots to Claude API (vision)
- System prompt instructs the model to return structured JSON actions
- Maintains conversation history so the AI remembers prior steps
- Trims history to keep token usage manageable

### 3. `agent.py` — Main Control Loop
- Ties WDA client and AI brain together
- Loop: take screenshot → ask AI → execute action → check if done
- Configurable max steps per goal
- Error handling for failed actions and API errors

### 4. `main.py` — Entry Point
- CLI with args: `--wda-url`, `--model`, `--max-steps`, `--goal`
- Interactive mode: type goals in a REPL
- Single-goal mode: execute one task and exit

### 5. `setup_mac.sh` — Mac Setup Script
- Verifies Xcode is installed
- Creates Python virtual environment
- Installs pip dependencies
- Clones WebDriverAgent repo
- Prints step-by-step instructions for building WDA onto iPhone

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `pymobiledevice3` | USB communication with iPhone (tunneling, device info) |
| `anthropic` | Claude API client for vision-based decision making |
| `requests` | HTTP calls to WebDriverAgent REST API |
| `Pillow` | Screenshot image handling |

---

## Setup Steps (on Mac)

### One-Time Setup
1. Install Xcode from the App Store
2. Run `xcode-select --install` for command line tools
3. Run `./setup_mac.sh` to install Python deps and clone WDA
4. Connect iPhone via USB, trust the computer
5. Open `WebDriverAgent/WebDriverAgent.xcodeproj` in Xcode
6. Set signing team to your Apple ID (free account works)
7. Select your iPhone as build target
8. Run the `WebDriverAgentRunner` test scheme (Cmd+U)
9. Note the WDA URL printed in Xcode console (e.g. `http://192.168.1.X:8100`)

### Running the Agent
1. `source venv/bin/activate`
2. `export ANTHROPIC_API_KEY=sk-ant-...`
3. `python main.py --wda-url http://<IPHONE_IP>:8100`
4. Type goals like:
   - "Open Safari and search for the weather in New York"
   - "Open Settings and turn on Wi-Fi"
   - "Open Messages and send 'hello' to Mom"
   - "Take a screenshot of my home screen"

---

## AI Action Format

The AI responds with JSON like:
```json
{
  "thinking": "I see the home screen. I need to tap on Safari to open it.",
  "action": {"type": "tap", "x": 195, "y": 410},
  "done": false
}
```

Supported action types:
- `tap`, `double_tap`, `long_press`
- `swipe` (with from/to coordinates)
- `type_text`
- `scroll_up`, `scroll_down`
- `go_home`, `launch_app`, `press_button`
- `wait`

---

## Future Enhancements

- **Accessibility tree integration** — Use `get_source()` to send the UI element tree alongside screenshots, giving the AI more precise element locations
- **OCR fallback** — Extract text from screenshots when element tree is insufficient
- **Task memory** — Save successful action sequences for common tasks and replay them
- **Multi-app workflows** — Chain goals across multiple apps (e.g. "Copy address from Messages, navigate to it in Maps")
- **Error recovery** — Detect stuck states (same screenshot N times) and attempt recovery
- **Streaming** — Use Claude streaming for faster first-action response
- **MCP server** — Wrap as an MCP server so Claude Code or other AI tools can control the iPhone directly
- **Voice input** — Add speech-to-text so you can speak goals aloud

---

## Known Limitations

- **WebDriverAgent requires re-signing every 7 days** with a free Apple ID (paid developer account = no expiry)
- **WDA can't control system dialogs** (e.g. Face ID prompt) in all cases
- **No audio/video streaming** — visual control only
- **AI coordinate accuracy** depends on screenshot resolution and model capability
- **Rate limits** — Claude API has rate limits; ~1-2 actions/second is realistic
