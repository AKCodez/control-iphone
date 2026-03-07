#!/bin/bash
set -e

echo "=== iPhone Control Agent - Mac Setup ==="

# Check we're on macOS
if [[ "$(uname)" != "Darwin" ]]; then
    echo "ERROR: This script must be run on macOS."
    exit 1
fi

# Check for Xcode
if ! xcode-select -p &>/dev/null; then
    echo "ERROR: Xcode is not installed."
    echo "Install it from the App Store, then run: xcode-select --install"
    exit 1
fi

# Check Xcode version
XCODE_VERSION=$(xcodebuild -version 2>/dev/null | head -1 | awk '{print $2}')
echo "Xcode version: $XCODE_VERSION"

# Check for Python 3
if ! command -v python3 &>/dev/null; then
    echo "Installing Python 3 via Homebrew..."
    if ! command -v brew &>/dev/null; then
        echo "ERROR: Homebrew not found. Install from https://brew.sh"
        exit 1
    fi
    brew install python3
fi

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Clone and build WebDriverAgent
if [ ! -d "WebDriverAgent" ]; then
    echo "Cloning WebDriverAgent..."
    git clone https://github.com/appium/WebDriverAgent.git
fi

echo ""
echo "=== Setup Complete ==="
echo ""
echo "=== Prerequisites ==="
echo "  - Enable Developer Mode on your iPhone:"
echo "    Settings > Privacy & Security > Developer Mode > ON"
echo "    (Requires restart)"
echo ""
echo "=== WebDriverAgent Setup ==="
echo "  1. Connect your iPhone via USB"
echo "  2. Open WebDriverAgent/WebDriverAgent.xcodeproj in Xcode"
echo "  3. Select your iPhone as the build target"
echo "  4. Under Signing & Capabilities, set your team (Apple Developer account)"
echo "  5. Build and run the WebDriverAgentRunner scheme (Cmd+U)"
echo ""
echo "=== USB Tunnel (recommended for iOS 17+) ==="
echo "  Instead of using the iPhone's Wi-Fi IP, use a USB tunnel:"
echo "    sudo pymobiledevice3 remote start-tunnel"
echo "  This forwards WDA to localhost, no Wi-Fi needed."
echo "  Or use the helper: python tunnel.py"
echo ""
echo "=== Running ==="
echo "  1. Export your API key: export ANTHROPIC_API_KEY=sk-ant-..."
echo "  2. Run: python main.py --wda-url http://localhost:8100"
echo "  3. Open http://localhost:8080 in your browser to watch the agent"
echo ""
