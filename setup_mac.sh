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
echo "Next steps:"
echo "  1. Connect your iPhone via USB"
echo "  2. Open WebDriverAgent/WebDriverAgent.xcodeproj in Xcode"
echo "  3. Select your iPhone as the build target"
echo "  4. Under Signing & Capabilities, set your Apple ID as the team"
echo "  5. Build and run the WebDriverAgentRunner scheme (Cmd+U)"
echo "  6. Note the IP:port printed in Xcode console (e.g. http://192.168.1.X:8100)"
echo "  7. Export your Anthropic API key: export ANTHROPIC_API_KEY=sk-ant-..."
echo "  8. Run: python3 main.py --wda-url http://<IPHONE_IP>:8100"
echo ""
