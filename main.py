"""Entry point for the iPhone AI Control Agent."""

import argparse
import sys
import threading
import time

from dotenv import load_dotenv
load_dotenv()

from agent import iPhoneAgent
from config import DEFAULT_WDA_URL, DEFAULT_MODEL, MAX_STEPS, DASHBOARD_PORT


def start_dashboard(port: int, on_update_ref: list):
    """Start the dashboard server in a background thread."""
    import uvicorn
    from dashboard import app, update_state
    on_update_ref.append(update_state)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")


def dashboard_interactive_loop(agent: iPhoneAgent):
    """Wait for goals submitted from the dashboard, or accept CLI input."""
    from dashboard import set_agent
    set_agent(agent)

    print("\niPhone AI Agent - Ready")
    print("Submit goals from the dashboard or type below.")
    print("Type 'quit' to exit.\n")

    while True:
        try:
            goal = input("Goal > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not goal:
            continue
        if goal.lower() in ("quit", "exit", "q"):
            break

        agent.run(goal)
        print()


def main():
    parser = argparse.ArgumentParser(description="AI agent that controls an iPhone")
    parser.add_argument(
        "--wda-url",
        default=DEFAULT_WDA_URL,
        help=f"WebDriverAgent URL (default: {DEFAULT_WDA_URL})",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Claude model to use (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=MAX_STEPS,
        help=f"Max actions per goal (default: {MAX_STEPS})",
    )
    parser.add_argument(
        "--goal",
        help="Single goal to execute (omit for interactive/dashboard mode)",
    )
    parser.add_argument(
        "--dashboard",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Enable/disable live web dashboard (default: enabled)",
    )
    parser.add_argument(
        "--dashboard-port",
        type=int,
        default=DASHBOARD_PORT,
        help=f"Dashboard port (default: {DASHBOARD_PORT})",
    )
    parser.add_argument(
        "--save-screenshots",
        action="store_true",
        help="Save each screenshot to debug_screenshots/",
    )
    parser.add_argument(
        "--tinder",
        type=int,
        metavar="N",
        help="Run Tinder auto-swiper for N profiles",
    )

    args = parser.parse_args()

    # Start dashboard if enabled
    on_update = None
    if args.dashboard:
        on_update_ref: list = []
        dashboard_thread = threading.Thread(
            target=start_dashboard,
            args=(args.dashboard_port, on_update_ref),
            daemon=True,
        )
        dashboard_thread.start()
        time.sleep(1)
        on_update = on_update_ref[0] if on_update_ref else None
        print(f"\nDashboard: http://localhost:{args.dashboard_port}")

    agent = iPhoneAgent(
        wda_url=args.wda_url,
        model=args.model,
        max_steps=args.max_steps,
        on_update=on_update,
        save_screenshots=args.save_screenshots,
    )

    if args.tinder:
        from tinder_browser import TinderBrowser
        from dashboard import set_agent
        browser = TinderBrowser(wda=agent.wda, brain=agent.brain, on_update=on_update)
        if args.dashboard:
            set_agent(browser)
        browser.run(max_profiles=args.tinder)
        sys.exit(0)
    elif args.goal:
        success = agent.run(args.goal)
        sys.exit(0 if success else 1)
    elif args.dashboard:
        dashboard_interactive_loop(agent)
    else:
        # CLI-only interactive mode
        print("\niPhone AI Agent - Interactive Mode")
        print("Type a goal and press Enter. Type 'quit' to exit.\n")
        while True:
            try:
                goal = input("Goal > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting.")
                break
            if not goal:
                continue
            if goal.lower() in ("quit", "exit", "q"):
                break
            agent.run(goal)
            print()


if __name__ == "__main__":
    main()
