<p align="center">
  <h1 align="center">Control iPhone with AI</h1>
  <p align="center">
    Give your iPhone a goal in plain English. Watch AI figure out the rest.
    <br />
    <em>Tap, swipe, type — completely hands-free.</em>
  </p>
</p>

<p align="center">
  <a href="#setup-one-time">Setup</a> &nbsp;&bull;&nbsp;
  <a href="#running">Running</a> &nbsp;&bull;&nbsp;
  <a href="#tinder-auto-swiper">Tinder Mode</a> &nbsp;&bull;&nbsp;
  <a href="#dashboard">Dashboard</a> &nbsp;&bull;&nbsp;
  <a href="#troubleshooting">Troubleshooting</a>
</p>

---

An AI agent that **sees your iPhone screen** and **controls it like a human**. Tell it what you want done — it takes a screenshot, thinks about the next step, performs the action, and repeats until the goal is complete. All in real-time, visible through a sleek live dashboard in your browser.

**Built with:** Claude AI (vision) + WebDriverAgent + FastAPI

---

## What Can It Do?

### General Agent
> *"Open Safari and search for flights to Tokyo"*
> *"Reply to my latest iMessage with 'on my way'"*
> *"Change my wallpaper to something cool"*

Give it any goal. It figures out the steps — opening apps, tapping buttons, typing text, swiping, scrolling — all on its own.

### Tinder Auto-Swiper
Browses Tinder profiles **like a real human** — flips through photos at natural speed, pauses to "think," then swipes right or left based on AI judgment. Delivers brutally honest one-liner verdicts for each profile.

### Live Dashboard
Watch everything happen at **http://localhost:8080** — live phone mirror, AI thinking, action-by-action history.

---

## Requirements

Before you start, make sure you have:

| What | Why |
|------|-----|
| **Mac** (Apple Silicon or Intel) | Xcode only runs on macOS |
| **iPhone** + USB cable | Connected to your Mac |
| **Xcode** | Free from the App Store — builds the bridge between your Mac and iPhone |
| **Apple Developer Account** | Free works (re-sign every 7 days) or paid ($99/yr, no re-signing) |
| **Anthropic API Key** | Powers the AI — get one at [console.anthropic.com](https://console.anthropic.com) |
| **Python 3.10+** | Usually pre-installed on Mac. Check with `python3 --version` |

---

## Setup (One-Time)

### 1. Enable Developer Mode on Your iPhone

Open your iPhone and go to:

**Settings** > **Privacy & Security** > **Developer Mode** > **Turn ON**

Your phone will restart. Tap "Turn On" when it asks to confirm.

---

### 2. Clone and Install

Open Terminal on your Mac and run:

```bash
git clone https://github.com/AKCodez/control-iphone.git
cd control-iphone
chmod +x setup_mac.sh
./setup_mac.sh
```

This creates a virtual environment and installs all dependencies.

---

### 3. Set Up WebDriverAgent (the iPhone bridge)

This is a one-time Xcode setup that installs a small helper app on your iPhone.

```bash
open WebDriverAgent/WebDriverAgent.xcodeproj
```

In Xcode:

1. **Top bar:** Select **WebDriverAgentRunner** from the scheme dropdown
2. **Top bar:** Select **your iPhone** as the target device (NOT "Mac Catalyst" or "My Mac")
3. **Left sidebar:** Click on **WebDriverAgentRunner** > **Signing & Capabilities**
4. **Team:** Select your Apple Developer account
5. If there's a bundle ID error, change it to something unique like `com.yourname.WDA`
6. Press **Cmd + U** to build and run

You should see **"Test Suite 'All tests' started"** in the Xcode console. Leave Xcode running.

---

### 4. Connect the Tunnel

You need **two terminal windows** (keep both open while using the agent):

**Terminal 1 — Start the tunnel:**
```bash
cd control-iphone
source venv/bin/activate
sudo pymobiledevice3 remote start-tunnel
```
Enter your Mac password. You'll see "tunnel created."

**Terminal 2 — Forward the port:**
```bash
cd control-iphone
source venv/bin/activate
pymobiledevice3 usbmux forward 8100 8100
```

---

### 5. Add Your API Key

```bash
echo "ANTHROPIC_API_KEY=sk-ant-your-key-here" > .env
```

Replace `sk-ant-your-key-here` with your actual key from [console.anthropic.com](https://console.anthropic.com).

---

### 6. Verify It Works

```bash
source venv/bin/activate
curl http://localhost:8100/status
```

If you get a JSON response with session info — you're good to go.

If you get "Connection refused" — go back and make sure Xcode is running WebDriverAgent (Cmd+U), and both terminal windows from Step 4 are still open.

---

## Running

### Interactive Mode (recommended)

```bash
source venv/bin/activate
python3 main.py
```

Then open **http://localhost:8080** in your browser for the live dashboard.

Type goals either in the dashboard or the terminal:
```
Goal > Open Safari and search for weather in Miami
Goal > Open Messages and text Mom saying I'll be home at 6
Goal > Take a selfie with the front camera
```

### Single Goal (run and exit)

```bash
python3 main.py --goal "Open Notes and create a new note that says hello world"
```

### Quick Launcher (handles port forwarding)

```bash
chmod +x run.sh
./run.sh
```

---

## Tinder Auto-Swiper

```bash
python3 main.py --tinder 50
```

Browses 50 profiles with human-like behavior:
- Flips through 2-5 photos per profile at natural speed
- Takes random pauses (like you'd actually read a bio)
- AI judges each profile and delivers a one-liner verdict
- Swipes right (like) or left (pass) with randomized gesture speed
- Takes occasional breaks every 8-15 profiles
- Handles match popups, paywall screens, and empty states automatically

Watch the verdicts roll in on the dashboard — they're... honest.

---

## Dashboard

The live dashboard at **http://localhost:8080** gives you a real-time view of everything:

| Section | What It Shows |
|---------|---------------|
| **Live Mirror** | Real-time iPhone screen (auto-refreshing) |
| **Current Goal** | What the agent is trying to accomplish |
| **Step Counter** | Progress through the goal (e.g. 5 / 50) |
| **AI Thinking** | The AI's reasoning for each action |
| **Last Action** | What it just did (tap, swipe, type, etc.) |
| **Action History** | Full log of every step taken |

You can **submit goals** and **stop the agent** directly from the dashboard. Click "Hide Panel" to go full-screen phone mirror mode.

---

## All Options

| Flag | What It Does | Example |
|------|-------------|---------|
| `--goal "..."` | Run one goal and exit | `--goal "Open Safari"` |
| `--tinder N` | Auto-swipe N profiles | `--tinder 50` |
| `--no-dashboard` | CLI only, no web dashboard | |
| `--dashboard-port` | Change dashboard port | `--dashboard-port 9000` |
| `--save-screenshots` | Save every screenshot to `debug_screenshots/` | |
| `--wda-url` | Custom WDA URL | `--wda-url http://192.168.1.5:8100` |
| `--model` | Different Claude model | `--model claude-opus-4-0-20250514` |
| `--max-steps` | Max actions per goal | `--max-steps 100` |

---

## Personalization

### Change the AI Model

By default it uses `claude-sonnet-4-20250514` (fast + smart). For harder tasks, use Opus:

```bash
python3 main.py --model claude-opus-4-0-20250514
```

### Customize Tinder Preferences

Open `tinder_browser.py` and edit the `TINDER_JUDGE_PROMPT` string (around line 36). This is where you define what the AI looks for:

```python
TINDER_JUDGE_PROMPT = """You are a brutally honest wingman judging a Tinder profile...

Strict preferences (only LIKE genuinely attractive women):
- Slim or athletic/toned body type is a MUST
- Attractive, feminine face with good bone structure
...
```

Change the preferences to whatever you want. The AI follows these instructions when deciding LIKE vs PASS.

You can also change the verdict style — edit the example one-liners at the bottom of the prompt to set the tone (funny, serious, poetic, whatever).

### Adjust Timing and Behavior

Open `config.py` to tweak:

```python
MAX_STEPS = 50              # max actions per goal (increase for complex tasks)
STUCK_THRESHOLD = 3         # how many identical screenshots before "stuck" warning
DASHBOARD_PORT = 8080       # change the dashboard URL port
```

The `ACTION_DELAYS` dict controls how long the agent waits after each action type. Increase for more human-like pacing, decrease for speed.

### Add Custom App Bundle IDs

If the AI doesn't know how to launch your app, add its bundle ID in `ai_brain.py` in the `Bundle IDs:` line of the system prompt:

```
Tinder=com.cardify.tinder, Hinge=co.hinge.app, YourApp=com.example.yourapp
```

To find an app's bundle ID, search for it at [ipaarchive.com](https://ipaarchive.com) or use:
```bash
pymobiledevice3 apps list | grep -i "appname"
```

---

## How It Works

```
You type a goal
       |
       v
  Take screenshot of iPhone
       |
       v
  Send to Claude AI: "Here's the screen. Here's the goal. What next?"
       |
       v
  AI responds: "Tap the Safari icon at (220, 450)"
       |
       v
  Execute the action on the iPhone
       |
       v
  Repeat until goal is done (or max steps reached)
```

Under the hood:
- **38 different actions** — taps, swipes, pinch zoom, typing with human-like speed, all Face ID gestures, app launching, alerts, hardware buttons
- **Stuck detection** — notices when the screen isn't changing and tries a different approach
- **Coordinate validation** — clamps all touch points to screen bounds
- **Auto error recovery** — recreates sessions on failure, resets AI context after repeated errors
- **Human-like timing** — randomized delays between actions so it doesn't look robotic

---

## Troubleshooting

<details>
<summary><strong>"Connection refused" on port 8100</strong></summary>

The connection between your Mac and iPhone dropped. Fix it:

1. In Xcode, press **Cmd+U** again to restart WebDriverAgent
2. Re-run the tunnel: `sudo pymobiledevice3 remote start-tunnel`
3. Re-run port forward: `pymobiledevice3 usbmux forward 8100 8100`
</details>

<details>
<summary><strong>"Device not found"</strong></summary>

1. Unplug and re-plug your iPhone
2. Tap **Trust** on your phone if it asks
3. Verify with: `pymobiledevice3 usbmux list` — should show your device
</details>

<details>
<summary><strong>Xcode build fails</strong></summary>

- Make sure you selected **your iPhone** as the target, not "Mac Catalyst"
- Set your Apple Developer team in Signing & Capabilities
- If bundle ID conflicts, change it to something unique
- Make sure Developer Mode is enabled on your iPhone (Step 1)
</details>

<details>
<summary><strong>Agent keeps getting stuck</strong></summary>

- Try being more specific: "Open the Settings app and go to Wi-Fi" vs just "turn on wifi"
- Use `--save-screenshots` to see what the AI sees at each step
- The agent auto-detects stuck loops and tries different approaches
</details>

<details>
<summary><strong>Port forward dies randomly</strong></summary>

- Keep your iPhone **unlocked** while the agent runs
- Disable auto-lock: **Settings > Display & Brightness > Auto-Lock > Never**
- Use `run.sh` which auto-starts the port forward
</details>

---

## Project Structure

```
control-iphone/
  main.py              Entry point and CLI
  agent.py             Main loop: screenshot -> AI -> action -> repeat
  ai_brain.py          Claude AI vision + decision engine
  wda_client.py        iPhone control client (38 actions, human-like typing)
  tinder_browser.py    Tinder auto-swipe with AI judgment
  dashboard.py         Live web dashboard (FastAPI + WebSocket)
  config.py            All settings and defaults
  tunnel.py            USB tunnel helper
  run.sh               One-command launcher
  setup_mac.sh         First-time Mac setup
  templates/
    dashboard.html     Dashboard UI (dark theme, responsive)
```

---

## Support the Project

This project is **100% free** and open source. I don't charge a dime — I build this because I genuinely love creating cool stuff and seeing people use it. No paywalls, no premium tiers, no "buy me a coffee to unlock features." Just pure, uncut automation for everyone.

If this project saved you time, made you laugh at Tinder verdicts, or just blew your mind a little — consider dropping a donation. Every dollar keeps the lights on and the code flowing.

<p align="center">
  <a href="https://paypal.me/ariacodez">
    <img src="https://img.shields.io/badge/Donate-PayPal-blue?style=for-the-badge&logo=paypal" alt="Donate via PayPal" />
  </a>
</p>

<p align="center">
  <strong>👉 <a href="https://paypal.me/ariacodez">paypal.me/ariacodez</a> 👈</strong>
  <br />
  <em>Built with love for the fans. Your support means the world. 🤘</em>
</p>

---

## License

MIT
