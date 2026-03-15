"""
main.py
-------
Entry point for the Scheduled Google Form Auto-Fill Agent.

Run modes
---------
  python main.py           → Start the scheduler (runs every day at the time in config.json)
  python main.py --now     → Fill and submit the form immediately (great for testing)
"""

import sys
import json
import os

from form_automation import load_config, fill_and_submit_form
from scheduler import start_scheduler


def print_banner() -> None:
    """Print a simple startup banner so it's clear the agent is running."""
    print("=" * 55)
    print("   Scheduled Google Form Auto-Fill Agent")
    print("=" * 55)


def validate_config(config: dict) -> bool:
    """
    Perform basic sanity checks on the loaded configuration.
    Returns True if config looks good, False otherwise.
    """
    required_keys = ["form_url", "answers", "schedule"]
    for key in required_keys:
        if key not in config:
            print(f"[ERROR] Missing required key in config.json: '{key}'")
            return False

    if not config["form_url"].startswith("http"):
        print("[ERROR] 'form_url' in config.json doesn't look like a valid URL.")
        return False

    if not isinstance(config["answers"], dict) or len(config["answers"]) == 0:
        print("[ERROR] 'answers' in config.json must be a non-empty dictionary.")
        return False

    try:
        hour, minute = config["schedule"].split(":")
        assert 0 <= int(hour) <= 23 and 0 <= int(minute) <= 59
    except Exception:
        print("[ERROR] 'schedule' must be in HH:MM format (e.g. '09:00').")
        return False

    return True


def main() -> None:
    print_banner()

    # ── Load configuration ─────────────────────────────────────────────────
    config_path = "config.json"
    if not os.path.exists(config_path):
        print(f"[ERROR] '{config_path}' not found. Please create it before running.")
        sys.exit(1)

    print(f"[INFO] Loading configuration from '{config_path}' …")
    config = load_config(config_path)

    if not validate_config(config):
        sys.exit(1)

    print(f"[INFO] Form URL  : {config['form_url']}")
    print(f"[INFO] Answers   : {json.dumps(config['answers'], indent=2)}")
    print(f"[INFO] Schedule  : Every day at {config['schedule']}")
    print()

    # ── Decide run mode ────────────────────────────────────────────────────
    if "--now" in sys.argv:
        # Immediate one-shot run (useful for testing)
        print("[INFO] --now flag detected. Running form automation immediately …\n")
        fill_and_submit_form(config)
    else:
        # Normal scheduled mode
        start_scheduler(config["schedule"])


if __name__ == "__main__":
    main()
