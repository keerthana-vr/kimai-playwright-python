"""
conftest.py
-----------
pytest reads this file automatically before running the tests.
It contains things that ALL tests share:
  1. The login details of the test user
  2. A helper function to log in
  3. Automatic screenshot when a test FAILS (saved in the "screenshots" folder)
"""

import os
import pytest

# ---------------------------------------------------------------
# 1. Test data (the demo website uses these public accounts)
# ---------------------------------------------------------------
USERNAME = "john_user"
PASSWORD = "password"

SCREENSHOT_FOLDER = "screenshots"


# ---------------------------------------------------------------
# 2. Helper: log in through the login page
# ---------------------------------------------------------------
def login(page, username, password):
    """Open the login page, type the username and password, click 'Log in'."""
    page.goto("/en/login")
    page.fill("#username", username)
    page.fill("#password", password)
    page.click("button:has-text('Log in')")
    page.wait_for_load_state()


# ---------------------------------------------------------------
# 3. Take a screenshot automatically when a test fails
# ---------------------------------------------------------------
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    # Only after the test itself ran ("call") and only if it failed
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page:
            os.makedirs(SCREENSHOT_FOLDER, exist_ok=True)
            # e.g. screenshots/test_tc02_wrong_password_is_rejected.png
            file_path = os.path.join(SCREENSHOT_FOLDER, f"{item.originalname}.png")
            page.screenshot(path=file_path, full_page=True)
            print(f"\nScreenshot saved: {file_path}")
