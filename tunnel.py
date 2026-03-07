"""Helper to set up a USB tunnel to WebDriverAgent via pymobiledevice3."""

import subprocess
import sys


def start_tunnel(port: int = 8100):
    """Start a pymobiledevice3 tunnel forwarding WDA to localhost."""
    print(f"Starting USB tunnel to forward WDA on localhost:{port}")
    print("This requires pymobiledevice3 and a connected iPhone.\n")

    # iOS 17+ requires RemoteXPC tunnel (needs sudo)
    print("For iOS 17+, starting RemoteXPC tunnel...")
    print("You may be prompted for your sudo password.\n")

    try:
        subprocess.run(
            ["sudo", "pymobiledevice3", "remote", "start-tunnel"],
            check=True,
        )
    except FileNotFoundError:
        print("ERROR: pymobiledevice3 not found.")
        print("Install it: pip install pymobiledevice3")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nTunnel stopped.")


def list_devices():
    """List connected USB devices."""
    try:
        result = subprocess.run(
            ["pymobiledevice3", "usbmux", "list"],
            capture_output=True,
            text=True,
        )
        print(result.stdout or "No devices found.")
    except FileNotFoundError:
        print("ERROR: pymobiledevice3 not found.")
        print("Install it: pip install pymobiledevice3")
        sys.exit(1)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="USB tunnel for WebDriverAgent")
    parser.add_argument("--list", action="store_true", help="List connected devices")
    args = parser.parse_args()

    if args.list:
        list_devices()
    else:
        start_tunnel()
