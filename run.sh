#!/bin/bash
set -e

cd "$(dirname "$0")"

# Activate venv
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Start USB port forwarding in background
echo "Starting USB port forward (8100 -> localhost:8100)..."
pymobiledevice3 usbmux forward 8100 8100 &
FORWARD_PID=$!

cleanup() {
    echo "Stopping port forward..."
    kill $FORWARD_PID 2>/dev/null
    exit 0
}
trap cleanup EXIT INT TERM

sleep 1

# Check WDA is reachable
if curl -s --max-time 3 http://localhost:8100/status > /dev/null 2>&1; then
    echo "WDA is reachable at http://localhost:8100"
else
    echo "WARNING: WDA not responding on localhost:8100"
    echo "Make sure WebDriverAgentRunner is running in Xcode (Cmd+U)"
    echo "And that 'sudo pymobiledevice3 remote start-tunnel' is running in another terminal."
    echo ""
    echo "Continuing anyway..."
fi

echo ""
echo "Starting iPhone AI Agent..."
echo "Dashboard: http://localhost:8080"
echo ""

python3 main.py --save-screenshots "$@"
