"""Entry point for the iPhone AI Control Agent."""

import argparse
import sys

from agent import iPhoneAgent


def interactive_mode(agent: iPhoneAgent):
    """Run the agent in interactive mode, accepting goals from stdin."""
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


def main():
    parser = argparse.ArgumentParser(description="AI agent that controls an iPhone")
    parser.add_argument(
        "--wda-url",
        required=True,
        help="WebDriverAgent URL (e.g. http://192.168.1.5:8100)",
    )
    parser.add_argument(
        "--model",
        default="claude-sonnet-4-20250514",
        help="Claude model to use (default: claude-sonnet-4-20250514)",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=50,
        help="Max actions per goal (default: 50)",
    )
    parser.add_argument(
        "--goal",
        help="Single goal to execute (omit for interactive mode)",
    )

    args = parser.parse_args()

    agent = iPhoneAgent(
        wda_url=args.wda_url,
        model=args.model,
        max_steps=args.max_steps,
    )

    if args.goal:
        success = agent.run(args.goal)
        sys.exit(0 if success else 1)
    else:
        interactive_mode(agent)


if __name__ == "__main__":
    main()
