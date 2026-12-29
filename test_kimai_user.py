"""
Kimai - User role - Test cases TC_01 to TC_10
Website: https://demo.kimai.org

How it works:
  - Every function that starts with "test_" is one test case.
  - "page" is a browser tab that pytest-playwright gives to every test.
    Each test gets a NEW, clean browser (nobody is logged in at the start).
  - "expect(...)" checks the Expected Output. If the check is false, the test FAILS
    and a screenshot is saved in the "screenshots" folder (see conftest.py).
"""

import pytest
from playwright.sync_api import Page, expect
from conftest import login, USERNAME, PASSWORD

# Error box that Kimai shows on the login page
LOGIN_ERROR = ".alert"


# ---------------------------------------------------------------
# TC_01  Valid user can log in
# ---------------------------------------------------------------
def test_tc01_valid_user_can_log_in(page: Page):
    # Steps 1-2: enter correct username/password and click Log in
    login(page, USERNAME, PASSWORD)

    # Expected: user is logged in (not on the login page any more)
    expect(page).not_to_have_url("https://demo.kimai.org/en/login")
    # Expected: the user's name is shown in the header (the user menu at the top right)
    expect(page.get_by_role("link", name="Open personal menu")).to_contain_text("John Doe")


# ---------------------------------------------------------------
# TC_02  Wrong password is rejected
# ---------------------------------------------------------------
def test_tc02_wrong_password_is_rejected(page: Page):
    login(page, USERNAME, "WrongPassword123")

    # Expected: user stays on the login page
    expect(page).to_have_url("https://demo.kimai.org/en/login")
    # Expected: an error message is shown
    error = page.locator(LOGIN_ERROR)
    expect(error).to_be_visible()
    # Expected: message does not reveal whether the username exists
    expect(error).not_to_contain_text("username")


# ---------------------------------------------------------------
# TC_03  Unknown username is rejected (same message as TC_02)
# ---------------------------------------------------------------
def test_tc03_unknown_username_is_rejected(page: Page):
    # First get the message for a wrong password, to compare later
    login(page, USERNAME, "WrongPassword123")
    wrong_password_message = page.locator(LOGIN_ERROR).inner_text()

    # Steps 1-2: username that does not exist + any password
    login(page, "user_that_does_not_exist_123", "AnyPassword123")

    # Expected: user stays on the login page with the SAME error message
    expect(page).to_have_url("https://demo.kimai.org/en/login")
    expect(page.locator(LOGIN_ERROR)).to_have_text(wrong_password_message)


# ---------------------------------------------------------------
# TC_04  Login is blocked when fields are empty
# ---------------------------------------------------------------
def test_tc04_login_blocked_when_fields_empty(page: Page):
    page.goto("/en/login")
    username = page.locator("#username")
    password = page.locator("#password")
    login_button = page.locator("button:has-text('Log in')")

    # The browser shows a "required" message for an empty required field.
    # validationMessage is empty ("") when the field is OK.
    def required_message(field):
        return field.evaluate("element => element.validationMessage")

    # Step 1: both fields empty
    login_button.click()
    expect(page).to_have_url("https://demo.kimai.org/en/login")
    assert required_message(username) != "", "Username should show a required message"

    # Step 2: only the username
    username.fill(USERNAME)
    login_button.click()
    expect(page).to_have_url("https://demo.kimai.org/en/login")
    assert required_message(password) != "", "Password should show a required message"

    # Step 3: only the password
    username.fill("")
    password.fill(PASSWORD)
    login_button.click()
    expect(page).to_have_url("https://demo.kimai.org/en/login")
    assert required_message(username) != "", "Username should show a required message"


# ---------------------------------------------------------------
# TC_05  Password can be shown and hidden
# ---------------------------------------------------------------
def test_tc05_password_can_be_shown_and_hidden(page: Page):
    page.goto("/en/login")
    password = page.locator("#password")
    show_password_button = page.locator(".input-group-text a")

    # Step 1: type a password -> it is masked (type="password")
    password.fill("MySecret123")
    expect(password).to_have_attribute("type", "password")

    # Step 2: click Show password -> readable (type="text")
    show_password_button.click()
    expect(password).to_have_attribute("type", "text")

    # Step 3: click again -> masked again
    show_password_button.click()
    expect(password).to_have_attribute("type", "password")


# ---------------------------------------------------------------
# TC_06  Forgot password page opens
# ---------------------------------------------------------------
def test_tc06_forgot_password_page_opens(page: Page):
    page.goto("/en/login")

    # Step 1: click "I forgot my password"
    page.get_by_role("link", name="I forgot my password").click()

    # Expected: the password reset page opens and asks for username or e-mail
    expect(page).to_have_url("https://demo.kimai.org/en/resetting/request")
    expect(page.locator("input[name='username']")).to_be_visible()


# ---------------------------------------------------------------
# TC_07  Logout ends the session
# ---------------------------------------------------------------
def test_tc07_logout_ends_the_session(page: Page):
    login(page, USERNAME, PASSWORD)

    # Step 1: open My times and copy the page address
    page.goto("/en/timesheet/")
    my_times_address = page.url

    # Step 2: log out from the user menu
    page.get_by_role("link", name="Open personal menu").click()
    page.get_by_role("link", name="Log out").click()
    expect(page).to_have_url("https://demo.kimai.org/en/login")

    # Step 3: click browser Back, then open the copied address
    page.go_back()
    page.reload()
    expect(page).to_have_url("https://demo.kimai.org/en/login")

    page.goto(my_times_address)
    # Expected: sent to the login page, no timesheet data visible
    expect(page).to_have_url("https://demo.kimai.org/en/login")
    expect(page.locator("table.dataTable")).to_have_count(0)


# ---------------------------------------------------------------
# TC_08  Pages need a login
# ---------------------------------------------------------------
def test_tc08_pages_need_a_login(page: Page):
    # Step 1: open the My times address without being logged in
    page.goto("/en/timesheet/")

    # Expected: the login page is shown first, no data visible
    expect(page).to_have_url("https://demo.kimai.org/en/login")
    expect(page.locator("table.dataTable")).to_have_count(0)

    # Step 2: log in when asked -> My times opens
    page.fill("#username", USERNAME)
    page.fill("#password", PASSWORD)
    page.click("button:has-text('Log in')")
    expect(page).to_have_url("https://demo.kimai.org/en/timesheet/")


# ---------------------------------------------------------------
# TC_09  User can update own profile
# ---------------------------------------------------------------
@pytest.fixture
def restore_profile_title(page: Page):
    """
    The demo website is shared by everyone, so we put the original title back.
    Code BEFORE "yield" runs before the test, code AFTER "yield" runs after the test
    (and after the failure screenshot, so the screenshot shows the real problem).
    """
    login(page, USERNAME, PASSWORD)
    page.goto(f"/en/profile/{USERNAME}/edit")
    original_title = page.locator("#user_edit_title").input_value()

    yield  # <- the test runs here

    page.goto(f"/en/profile/{USERNAME}/edit")
    page.locator("#user_edit_title").fill(original_title)
    page.click("form[name='user_edit'] [type='submit']")
    page.wait_for_load_state()


def test_tc09_user_can_update_own_profile(page: Page, restore_profile_title):
    # Precondition (done by the fixture): john_user is logged in

    # Step 1: open own profile (edit page)
    page.goto(f"/en/profile/{USERNAME}/edit")

    # Step 2: change the title and click Save
    new_title = "Automation Tester"
    page.locator("#user_edit_title").fill(new_title)
    page.click("form[name='user_edit'] [type='submit']")

    # Expected: message "Saved changes" is shown
    expect(page.get_by_text("Saved changes")).to_be_visible()

    # Step 3: refresh -> the new value is still there
    page.reload()
    expect(page.locator("#user_edit_title")).to_have_value(new_title)


# ---------------------------------------------------------------
# TC_10  Password change needs matching values
# ---------------------------------------------------------------
def test_tc10_password_change_needs_matching_values(page: Page):
    login(page, USERNAME, PASSWORD)
    page.goto(f"/en/profile/{USERNAME}/password")

    # Step 1: current password
    page.fill("#user_password_currentPassword", PASSWORD)
    # Step 2: new password and a DIFFERENT repeat value
    page.fill("#user_password_plainPassword_first", "NewPassword123")
    page.fill("#user_password_plainPassword_second", "OtherPassword456")
    # Step 3: Save
    page.click("form[name='user_password'] [type='submit']")

    # Expected: error message is shown
    expect(page.get_by_text("The entered passwords don't match.")).to_be_visible()

    # Expected: password is NOT changed -> the old password still works
    page.goto("/en/logout")
    login(page, USERNAME, PASSWORD)
    expect(page).not_to_have_url("https://demo.kimai.org/en/login")
