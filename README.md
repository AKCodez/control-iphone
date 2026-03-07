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

WebDriverAgent (WDA) is a small test app that runs on your iPhone and acts as the bridge between your Mac and the phone. This is the most important step — if WDA isn't running, nothing works.

#### 3a. Open the project in Xcode

```bash
open WebDriverAgent/WebDriverAgent.xcodeproj
```

If you don't see a `WebDriverAgent` folder, the setup script may not have cloned it. Run:
```bash
git clone https://github.com/appium/WebDriverAgent.git
```

#### 3b. Configure signing

1. In the **left sidebar**, click on the **WebDriverAgent** project (blue icon at the top)
2. Under **TARGETS**, select **WebDriverAgentRunner**
3. Click the **Signing & Capabilities** tab
4. Check **Automatically manage signing**
5. **Team:** Select your Apple Developer account from the dropdown
6. If you see a **bundle identifier error** (red text), change the Bundle Identifier to something unique like `com.yourname.WebDriverAgentRunner`
7. **Repeat for all targets** — also sign **WebDriverAgentLib** and **IntegrationApp** the same way (same team, fix bundle IDs if needed). If you skip these, the build will fail

#### 3c. Select your device

1. In the **top bar**, click the scheme dropdown and select **WebDriverAgentRunner**
2. Next to it, click the device dropdown and select **your iPhone** (NOT "Mac Catalyst", "My Mac", or any simulator)
3. If your iPhone doesn't appear, unplug and re-plug the USB cable, then tap **Trust** on your phone

#### 3d. Build and run

1. Press **Cmd + U** (Product > Test) to build and deploy WDA to your iPhone
2. **On your iPhone:** You'll get an "Untrusted Developer" popup the first time. Go to **Settings > General > VPN & Device Management** and trust your developer certificate
3. After trusting, press **Cmd + U** again in Xcode
4. You should see **"Test Suite 'All tests' started"** in the Xcode console — this means WDA is running
5. **Leave Xcode running.** If you close it or stop the test, WDA stops and the agent loses connection

#### Common WDA Setup Issues

<details>
<summary><strong>"Failed to register bundle identifier"</strong></summary>

Apple doesn't allow duplicate bundle IDs. Change the bundle identifier to something unique:
1. Select the target (WebDriverAgentRunner) in Xcode
2. Go to **Signing & Capabilities**
3. Change the Bundle Identifier from `com.facebook.WebDriverAgentRunner` to `com.yourname.WDA` (use your own name)
4. Do the same for **WebDriverAgentLib** and **IntegrationApp**
</details>

<details>
<summary><strong>"Untrusted Developer" on iPhone</strong></summary>

Your iPhone doesn't trust apps from your developer account yet:
1. On your iPhone go to **Settings > General > VPN & Device Management**
2. Tap your developer account / Apple ID
3. Tap **Trust** and confirm
4. Go back to Xcode and press **Cmd + U** again
</details>

<details>
<summary><strong>"Unable to install WebDriverAgentRunner" or provisioning profile error</strong></summary>

- Make sure **Automatically manage signing** is checked
- Make sure you selected a valid **Team** (your Apple ID)
- If using a **free Apple Developer account**, the provisioning profile expires every **7 days** — you'll need to re-run Cmd+U weekly to re-sign
- Try deleting the WebDriverAgent app from your iPhone, then building again
</details>

<details>
<summary><strong>"xcodebuild failed with exit code 65"</strong></summary>

This usually means a signing or device issue:
- Make sure your iPhone is **unlocked** while building
- Make sure **Developer Mode** is enabled (Step 1)
- Check that you signed **all three targets**, not just WebDriverAgentRunner
- Try: **Product > Clean Build Folder** (Cmd + Shift + K), then **Cmd + U** again
</details>

<details>
<summary><strong>Xcode doesn't see my iPhone</strong></summary>

- Unplug and re-plug the USB cable
- Tap **Trust This Computer** on your iPhone if prompted
- Make sure you're using a **data cable**, not a charge-only cable (cheap cables often don't carry data)
- Try a different USB port
- Restart Xcode
- Check: `pymobiledevice3 usbmux list` — if this doesn't show your device, the issue is the cable or USB connection, not Xcode
</details>

<details>
<summary><strong>WDA crashes or stops after a few minutes</strong></summary>

- Keep your iPhone **unlocked** and disable auto-lock: **Settings > Display & Brightness > Auto-Lock > Never**
- Make sure you're running the **Test** (Cmd+U), not the regular Run (Cmd+R). WDA must run as a test
- If using a free developer account, the app might have expired — re-build with Cmd+U
- Check Xcode console for errors — if it says "lost connection to device", try a different cable
</details>

<details>
<summary><strong>WDA built successfully but curl http://localhost:8100/status returns nothing</strong></summary>

WDA is running on the phone, but your Mac can't reach it yet. You need the tunnel + port forward from Step 4. WDA alone isn't enough — you need all three pieces:
1. WDA running on iPhone (Xcode Cmd+U)
2. Tunnel running (`sudo pymobiledevice3 remote start-tunnel`)
3. Port forward running (`pymobiledevice3 usbmux forward 8100 8100`)
</details>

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

This means the chain between your Mac and iPhone is broken. All three pieces need to be running:

1. **Check WDA:** Look at Xcode — is the test still running? If not, press **Cmd+U** to restart
2. **Check the tunnel:** In your tunnel terminal, is it still showing "tunnel created"? If not, re-run: `sudo pymobiledevice3 remote start-tunnel`
3. **Check port forward:** Re-run: `pymobiledevice3 usbmux forward 8100 8100`
4. **Verify:** `curl http://localhost:8100/status` — if you get JSON back, you're good

The most common cause is the phone went to sleep and killed WDA. Disable auto-lock on your iPhone.
</details>

<details>
<summary><strong>"Device not found"</strong></summary>

1. Unplug and re-plug your iPhone
2. Tap **Trust This Computer** on your phone if it asks
3. Verify with: `pymobiledevice3 usbmux list` — should show your device
4. If it still doesn't show, try a **different USB cable** — cheap cables are often charge-only and don't transfer data
5. Try a different USB port on your Mac
6. Restart your iPhone and reconnect
</details>

<details>
<summary><strong>Xcode build fails</strong></summary>

- Make sure you selected **your iPhone** as the target device, not "Mac Catalyst" or a simulator
- Make sure you signed **all three targets** (WebDriverAgentRunner, WebDriverAgentLib, IntegrationApp) — see Step 3b
- If bundle ID conflicts, change it to something unique like `com.yourname.WDA`
- Make sure Developer Mode is enabled on your iPhone (Step 1)
- Try **Product > Clean Build Folder** (Cmd + Shift + K) then rebuild
- Make sure Xcode is up to date — older versions may not support your iPhone's iOS version
</details>

<details>
<summary><strong>"Could not launch WebDriverAgentRunner" or app crashes on launch</strong></summary>

- On your iPhone, go to **Settings > General > VPN & Device Management** and trust your developer certificate
- If the WDA app was previously installed, delete it from your iPhone and rebuild from Xcode
- Make sure your iPhone has enough storage (WDA is tiny but iOS won't install anything if storage is critically low)
- If on a free developer account, your signing might have expired (7 day limit) — just press Cmd+U again to re-sign
</details>

<details>
<summary><strong>pymobiledevice3 errors or "No device found" in tunnel</strong></summary>

- Make sure `pymobiledevice3` is installed: `pip install pymobiledevice3`
- On macOS Sonoma+, you may need to run the tunnel with `sudo` due to new security restrictions
- If you get a "RemoteXPC" error, try updating pymobiledevice3: `pip install --upgrade pymobiledevice3`
- If the tunnel worked before but stopped, kill any old tunnel processes: `sudo killall pymobiledevice3` and start fresh
- Make sure no other program (like Appium or another automation tool) is also trying to use port 8100
</details>

<details>
<summary><strong>Agent keeps getting stuck</strong></summary>

- Try being more specific: "Open the Settings app and go to Wi-Fi" vs just "turn on wifi"
- Use `--save-screenshots` to see what the AI sees at each step
- The agent auto-detects stuck loops and tries different approaches
- If an app requires login, log in manually first, then let the agent take over
</details>

<details>
<summary><strong>Port forward dies randomly</strong></summary>

- Keep your iPhone **unlocked** while the agent runs
- Disable auto-lock: **Settings > Display & Brightness > Auto-Lock > Never**
- Use `run.sh` which auto-starts the port forward
- If it keeps dying, your USB cable might be flaky — try a higher quality cable
- Some USB hubs cause intermittent disconnects — plug directly into your Mac
</details>

<details>
<summary><strong>WDA works but agent can't take screenshots</strong></summary>

- Make sure `curl http://localhost:8100/screenshot` returns data (not an error)
- If the screenshot endpoint returns an error, restart WDA: stop the test in Xcode, then press Cmd+U again
- Check that your iPhone screen is **on and unlocked** — WDA can't screenshot a locked phone
- If you recently updated iOS, you may need to rebuild WDA in Xcode to match the new iOS version
</details>

<details>
<summary><strong>Everything was working but stopped after reboot / cable unplug</strong></summary>

You need to restart all three pieces in order:
1. Open Xcode and press **Cmd+U** to start WDA on the phone
2. In a terminal: `sudo pymobiledevice3 remote start-tunnel`
3. In another terminal: `pymobiledevice3 usbmux forward 8100 8100`
4. Verify: `curl http://localhost:8100/status`
5. Then run the agent: `python3 main.py`

If using a free Apple Developer account and it's been more than 7 days, you'll also need to re-sign WDA (Xcode will do this automatically when you press Cmd+U).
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
