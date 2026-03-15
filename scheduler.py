"""
scheduler.py
------------
Sets up a daily recurring job using the `schedule` library and
keeps the program alive in a loop until interrupted by the user (Ctrl+C).
"""

import time
import schedule
from form_automation import fill_and_submit_form, load_config


def run_job() -> None:
    """
    The task that runs at the scheduled time each day.
    Loads the latest config (so you can change it without restarting)
    and triggers the form automation.
    """
    print("\n[SCHEDULER] Job triggered — loading config and starting automation …")
    try:
        config = load_config("config.json")
        fill_and_submit_form(config)
        print("[SCHEDULER] Job completed successfully.")
    except Exception as e:
        # Log the error but keep the scheduler alive so tomorrow's run still happens
        print(f"[SCHEDULER] Job FAILED with error: {e}")


def start_scheduler(scheduled_time: str) -> None:
    """
    Register the daily job and start the blocking scheduler loop.

    Parameters
    ----------
    scheduled_time : str
        24-hour time string in "HH:MM" format, e.g. "09:00".
    """
    print(f"[SCHEDULER] Scheduling daily job at {scheduled_time} …")
    schedule.every().day.at(scheduled_time).do(run_job)

    # Tell the user what's happening
    print(f"[SCHEDULER] Agent is running. Press Ctrl+C to stop.\n")

    # Keep the program alive, checking every 30 seconds whether a job is due
    try:
        while True:
            schedule.run_pending()   # Runs any overdue jobs
            time.sleep(30)           # Sleep to avoid burning CPU
    except KeyboardInterrupt:
        print("\n[SCHEDULER] Stopped by user. Goodbye!")
