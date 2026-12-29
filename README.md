# Kimai – User role test automation (Playwright + Python)

Automated UI tests for the **User** role of the time-tracking app [Kimai](https://www.kimai.org/),
run against the public demo at <https://demo.kimai.org>.

## What is tested

| ID | Test case |
|----|-----------|
| TC_01 | Valid user can log in |
| TC_02 | Wrong password is rejected |
| TC_03 | Unknown username is rejected |
| TC_04 | Login is blocked when fields are empty |
| TC_05 | Password can be shown and hidden |
| TC_06 | Forgot password page opens |
| TC_07 | Logout ends the session |
| TC_08 | Pages need a login |
| TC_09 | User can update own profile |
| TC_10 | Password change needs matching values |

## Project files

| File | What it does |
|------|--------------|
| `test_kimai_user.py` | The test cases (one function per test case) |
| `conftest.py` | Shared setup: login details, `login()` helper, screenshot on failure |
| `pytest.ini` | Settings: website address and default options |
| `requirements.txt` | Python packages needed |

## Setup (one time)

```bash
pip install -r requirements.txt
playwright install chromium
```

## Run the tests

```bash
python -m pytest                           # run all tests (browser hidden)
python -m pytest --headed --slowmo 1000    # watch the browser while it runs
python -m pytest -k tc05                   # run one test case
```

When a test fails, a screenshot is saved in the `screenshots/` folder,
named after the test (for example `screenshots/test_tc09_user_can_update_own_profile.png`).

## Notes

- The demo uses public login details (`john_user` / `password`). The demo is shared by
  everyone, so TC_09 puts the original profile title back after the test.
- Last run (29-Dec-2026): 8 passed, 2 failed.
  - TC_09: the change is saved, but no "Saved changes" message is shown.
  - TC_10: the message is "The values do not match." instead of "The entered passwords don't match."
