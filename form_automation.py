"""
form_automation.py
------------------
Handles opening the Google Form, filling all fields, submitting,
and taking a screenshot — all using Playwright.
"""

import os
import json
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# ── helpers ──────────────────────────────────────────────────────────────────

def load_config(config_path: str = "config.json") -> dict:
    """Load and return the JSON configuration file."""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_screenshots_dir(folder: str = "screenshots") -> str:
    """Create the screenshots folder if it doesn't exist, then return its path."""
    os.makedirs(folder, exist_ok=True)
    return folder


def make_screenshot_path(folder: str) -> str:
    """
    Build a unique screenshot filename using the current timestamp.
    Example: screenshots/form_2024-06-01_09-00-45.png
    """
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return os.path.join(folder, f"form_{timestamp}.png")


# ── core automation ───────────────────────────────────────────────────────────

def fill_and_submit_form(config: dict) -> None:
    """
    Main automation function.

    Steps:
      1. Launch a Chromium browser (headed so you can watch it run).
      2. Navigate to the Google Form URL.
      3. Find each question and type / click the correct answer.
      4. Click the Submit button.
      5. Take a screenshot of the confirmation page and save it.
    """
    form_url = config["form_url"]
    answers   = config["answers"]       # dict of field-label → answer string
    ss_folder = ensure_screenshots_dir()

    print(f"[INFO] Opening form: {form_url}")

    with sync_playwright() as p:
        # Launch headed browser (set headless=True if you don't need a visible window)
        browser = p.chromium.launch(headless=False, slow_mo=500)
        page    = browser.new_page()

        try:
            # ── Step 1: Navigate to the form ──────────────────────────────
            page.goto(form_url, wait_until="networkidle", timeout=30_000)
            print("[INFO] Page loaded successfully.")

            # ── Step 2: Fill in each answer ───────────────────────────────
            # Google Forms renders questions as <div role="listitem"> blocks.
            # Each question has an <input> or <textarea> (for short/long text)
            # or a <div role="radio"> group (for multiple-choice).
            #
            # Strategy:
            #   • Locate the question container that contains the label text.
            #   • Inside it, interact with the appropriate input element.

            for field_label, answer_value in answers.items():
                print(f"[INFO] Filling '{field_label}' → '{answer_value}'")
                _fill_field(page, field_label, answer_value)

            # ── Step 3: Submit the form ───────────────────────────────────
            print("[INFO] Submitting the form …")
            # The submit button text is usually "Submit" in English forms.
            submit_button = page.locator("div[role='button']:has-text('Submit')").first
            submit_button.click()

            # Wait for the confirmation page to fully load
            page.wait_for_load_state("networkidle", timeout=15_000)
            print("[INFO] Form submitted successfully.")

            # ── Step 4: Take a screenshot ─────────────────────────────────
            screenshot_path = make_screenshot_path(ss_folder)
            page.screenshot(path=screenshot_path, full_page=True)
            print(f"[INFO] Screenshot saved → {screenshot_path}")

        except PlaywrightTimeoutError as e:
            print(f"[ERROR] Timeout while interacting with the form: {e}")
            _save_error_screenshot(page, ss_folder)
            raise

        except Exception as e:
            print(f"[ERROR] Unexpected error: {e}")
            _save_error_screenshot(page, ss_folder)
            raise

        finally:
            browser.close()


# ── private helpers ───────────────────────────────────────────────────────────

def _fill_field(page, label: str, value: str) -> None:
    """
    Locate a form field by its visible label text and fill / select it.

    Supports:
      • Short-answer text  (<input type="text">)
      • Paragraph text     (<textarea>)
      • Multiple-choice    (<div role="radio"> or <div role="checkbox">)
      • Drop-down          (<select> or custom Google dropdown)
    """
    # Google Forms wraps each question in a container.
    # We look for the container whose text includes the label, then find the input inside.
    question_container = page.locator(
        f"div[role='listitem']:has-text('{label}')"
    ).first

    # Try short-answer / paragraph input first
    text_input = question_container.locator("input[type='text'], textarea").first
    if text_input.count() > 0:
        text_input.fill(value)
        return

    # Try multiple-choice (radio) option whose text matches the answer value
    radio_option = question_container.locator(
        f"div[role='radio']:has-text('{value}')"
    ).first
    if radio_option.count() > 0:
        radio_option.click()
        return

    # Try checkbox option
    checkbox_option = question_container.locator(
        f"div[role='checkbox']:has-text('{value}')"
    ).first
    if checkbox_option.count() > 0:
        checkbox_option.click()
        return

    # Try Google Forms custom dropdown
    dropdown_trigger = question_container.locator("[role='listbox'], select").first
    if dropdown_trigger.count() > 0:
        dropdown_trigger.click()
        page.locator(f"[role='option']:has-text('{value}')").first.click()
        return

    print(f"[WARNING] Could not find a suitable input for label '{label}'. Skipping.")


def _save_error_screenshot(page, folder: str) -> None:
    """Save a screenshot on error to help with debugging."""
    try:
        path = os.path.join(folder, f"ERROR_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.png")
        page.screenshot(path=path)
        print(f"[ERROR SCREENSHOT] Saved → {path}")
    except Exception:
        pass  # If we can't save a screenshot, just continue
