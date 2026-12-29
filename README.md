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
| TC_11 | Password length limits are enforced |
| TC_12 | Language change is applied |
| TC_13 | Design can be changed |
| TC_14 | API token can be created and used |
| TC_15 | API rejects requests without a token |
| TC_16 | Login page works with the keyboard |
| TC_17 | Pages fit a 360px phone |
| TC_18 | Pages work at 200% zoom |
| TC_19 | User sees only the allowed menus |
| TC_20 | User cannot open restricted pages by link |
| TC_21 | Timesheet entry can be created |
| TC_22 | Project is required |
| TC_23 | Activity is required |
| TC_24 | Activity list follows the project |
| TC_25 | End time before start is saved as overnight work |
| TC_26 | Duration sets the end time |
| TC_27 | Short time formats are accepted |
| TC_28 | Invalid time is rejected |
| TC_29 | Timer can be started and stopped |
| TC_30 | Starting a second timer stops the first |

## Project files

| File | What it does |
|------|--------------|
| `test_tc01_to_tc10.py`, `test_tc11_to_tc30.py` | The test cases (one function per test case) |
| `helpers.py` | Login details and reusable steps (log in, fill the form, clean up) |
| `conftest.py` | Takes a screenshot when a test fails |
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
python -m pytest -k test_tc05              # run one test case
```

When a test fails, a screenshot is saved in the `screenshots/` folder,
named after the test (for example `screenshots/test_tc09_user_can_update_own_profile.png`).

## Notes

- The demo uses public login details (`john_user` / `password`). The demo is shared by
  everyone, so TC_09 puts the original profile title back after the test.
- Results (29-Dec-2026), TC_01 to TC_30: 26 passed, 3 failed, 1 partly run.
  - TC_09: the change is saved, but no "Saved changes" message is shown.
  - TC_10: the message is "The values do not match." instead of "The entered passwords don't match."
  - TC_28: typing `abc` as start time is not rejected; it becomes 12:00 AM and the entry is saved.
  - TC_11: 7 and 61 characters are rejected. The 8-character step is skipped, because it would
    change the password of the shared demo account.
