"""
conftest.py
-----------
pytest reads this file automatically before running the tests.
It takes a screenshot automatically when a test FAILS (saved in the "screenshots" folder).

The login details and helper functions are in helpers.py.
"""

import os
import pytest

SCREENSHOT_FOLDER = "screenshots"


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
