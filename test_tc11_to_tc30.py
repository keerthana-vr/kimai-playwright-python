"""
Kimai - User role - Test cases TC_11 to TC_30
Website: https://demo.kimai.org

The demo is shared by everyone, so tests that change something clean up after themselves:
  - entries created by a test are deleted at the end
  - changed preferences (language, design) are put back
"""


import pytest
from playwright.sync_api import Page, Playwright, expect

from helpers import (
    USERNAME, PASSWORD, login, unique_text, field, type_and_leave, time_text,
    set_date, set_from, set_to, choose, choose_project_and_activity, option_values,
    option_texts, open_create_page, save_form, search_my_times, rows, delete_entries,
    duration_text, has_end_time, yesterday, start_timer, stop_button,
)

BASE_URL = "https://demo.kimai.org"


# ===============================================================
# Fixtures = preparation before a test and clean-up after it
# ===============================================================
@pytest.fixture
def logged_in(page: Page):
    """Precondition used by most tests: john_user is logged in."""
    login(page)
    return page


@pytest.fixture
def cleanup_entries(page: Page):
    """
    Gives the test a list. Every description the test adds to the list
    is deleted from My times after the test (also when the test fails).
    """
    descriptions = []
    yield descriptions
    for text in descriptions:
        delete_entries(page, text)


@pytest.fixture
def restore_preferences(logged_in: Page):
    """Remember language and design, and put them back after the test."""
    page = logged_in
    page.goto(f"/en/profile/{USERNAME}/prefs")
    original_language = page.input_value("#user_preferences_form_preferences_language_value")
    original_skin = page.input_value("#user_preferences_form_preferences_skin_value")

    yield page  # <- the test runs here

    page.goto(f"/en/profile/{USERNAME}/prefs")
    page.locator("#user_preferences_form_preferences_language_value").evaluate(
        "(s, v) => s.tomselect.setValue(v)", original_language)
    page.select_option("#user_preferences_form_preferences_skin_value", original_skin)
    page.click("form[name='user_preferences_form'] [type='submit']")
    page.wait_for_load_state()


def save_preferences(page: Page):
    page.click("form[name='user_preferences_form'] [type='submit']")
    page.wait_for_load_state()


def password_form_submit(page: Page, new_password):
    """Fill the Password page with the current password and a new password (twice)."""
    page.goto(f"/en/profile/{USERNAME}/password")
    page.fill("#user_password_currentPassword", PASSWORD)
    page.fill("#user_password_plainPassword_first", new_password)
    page.fill("#user_password_plainPassword_second", new_password)
    page.click("form[name='user_password'] [type='submit']")
    page.wait_for_load_state()


def no_horizontal_scroll(page: Page):
    """True when the page fits the screen width (nothing sticks out to the right)."""
    return page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


# ---------------------------------------------------------------
# TC_11  Password length limits are enforced (8 to 60 characters)
# ---------------------------------------------------------------
def test_tc11_password_length_limits(logged_in: Page):
    page = logged_in
    length_error = page.locator(".invalid-feedback, .form-error-message")

    # Step 1: 7 characters -> must be rejected with a length error
    password_form_submit(page, "Abcdef1")
    expect(length_error.first).to_be_visible()

    # Step 2: 61 characters -> must be rejected with a length error
    password_form_submit(page, "A" * 61)
    expect(length_error.first).to_be_visible()

    # Step 3: exactly 8 characters would really change the password of the SHARED demo
    # account and lock out everybody else, so this step only runs on a local Kimai.
    pytest.skip("Steps 1-2 passed. Step 3 (8 characters accepted) skipped: it would change "
                "the password of the shared demo account. Run it on a local Kimai install.")


# ---------------------------------------------------------------
# TC_12  Language change is applied
# ---------------------------------------------------------------
def test_tc12_language_change_is_applied(restore_preferences: Page):
    page = restore_preferences
    menu = page.locator("aside")

    # Step 1-2: open Preferences, change Language to German, Save
    page.goto(f"/en/profile/{USERNAME}/prefs")
    page.locator("#user_preferences_form_preferences_language_value").evaluate("s => s.tomselect.setValue('de')")
    save_preferences(page)

    # Expected: menu and page text in German
    page.goto("/de/timesheet/")
    expect(menu).to_contain_text("Meine Zeiten")      # "My times" in German

    # Step 3: change it back to English
    page.goto(f"/de/profile/{USERNAME}/prefs")
    page.locator("#user_preferences_form_preferences_language_value").evaluate("s => s.tomselect.setValue('en')")
    save_preferences(page)

    page.goto("/en/timesheet/")
    expect(menu).to_contain_text("My times")


# ---------------------------------------------------------------
# TC_13  Design can be changed (dark)
# ---------------------------------------------------------------
def test_tc13_design_can_be_changed(restore_preferences: Page):
    page = restore_preferences

    # Step 1-2: open Preferences, change Design to Dark, Save
    page.goto(f"/en/profile/{USERNAME}/prefs")
    page.select_option("#user_preferences_form_preferences_skin_value", "dark")
    save_preferences(page)

    # Step 3: dashboard and My times use the dark design
    for address in ["/en/dashboard/", "/en/timesheet/"]:
        page.goto(address)
        theme = page.evaluate("() => document.body.getAttribute('data-bs-theme') || "
                              "document.documentElement.getAttribute('data-bs-theme') || document.body.className")
        assert "dark" in theme, f"{address} is not shown in the dark design (found: {theme})"


# ---------------------------------------------------------------
# TC_14  API token can be created and used
# ---------------------------------------------------------------
def test_tc14_api_token_can_be_created_and_used(logged_in: Page, playwright: Playwright):
    page = logged_in
    token_name = unique_text("TC14-token")

    # Step 1: open API Access and create a token
    page.goto(f"/en/profile/{USERNAME}/api-token")
    page.get_by_role("link", name="Create").first.click()
    page.fill("#access_token_form_name", token_name)
    page.click("#form_modal_save")

    # Step 2: copy the token (shown in a code box)
    token = page.locator("code").filter(has_text="kimai_").first.inner_text().strip()
    assert token.startswith("kimai_")

    try:
        # Expected: the token is displayed only once
        page.reload()
        expect(page.locator("code").filter(has_text=token)).to_have_count(0)

        # Step 3: GET /api/timesheets with "Authorization: Bearer <token>"
        api = playwright.request.new_context(
            base_url=BASE_URL, extra_http_headers={"Authorization": f"Bearer {token}"})
        my_id = api.get("/api/users/me").json()["id"]
        response = api.get("/api/timesheets?size=50")

        # Expected: status 200 and only the timesheets of john_user
        assert response.status == 200
        users_in_answer = {entry["user"] for entry in response.json()}
        assert users_in_answer <= {my_id}, f"Entries of other users returned: {users_in_answer}"
        api.dispose()
    finally:
        # Clean up: delete the token again
        page.goto(f"/en/profile/{USERNAME}/api-token")
        token_row = page.locator("tr").filter(has_text=token_name)
        token_row.locator("a.api-link").click()          # the trash-can icon
        page.locator(".modal.show .question-confirm").click()
        expect(page.locator("tr").filter(has_text=token_name)).to_have_count(0)


# ---------------------------------------------------------------
# TC_15  API rejects requests without a token
# ---------------------------------------------------------------
def test_tc15_api_rejects_requests_without_token(playwright: Playwright):
    # Step 1: GET /api/timesheets without a token
    no_token = playwright.request.new_context(base_url=BASE_URL)
    response = no_token.get("/api/timesheets")
    assert response.status == 401
    assert '"begin"' not in response.text(), "No timesheet data may be returned"

    # Step 2: again with an invalid token
    bad_token = playwright.request.new_context(
        base_url=BASE_URL, extra_http_headers={"Authorization": "Bearer kimai_invalid_token_123"})
    response = bad_token.get("/api/timesheets")
    assert response.status == 401
    assert '"begin"' not in response.text(), "No timesheet data may be returned"

    no_token.dispose()
    bad_token.dispose()


# ---------------------------------------------------------------
# TC_16  Login page works with the keyboard
# ---------------------------------------------------------------
def test_tc16_login_page_works_with_keyboard(page: Page):
    page.goto("/en/login")

    def focused_id():
        return page.evaluate("() => document.activeElement.id")

    def look_of(field_id):
        """How a field (and the box around it) looks: outline, shadow and border colour."""
        return page.evaluate("""id => {
            const e = document.getElementById(id), box = e.closest('.input-group') || e;
            const a = getComputedStyle(e), b = getComputedStyle(box);
            return [a.outlineStyle, a.boxShadow, a.borderColor, b.boxShadow, b.borderColor].join('|');
        }""", field_id)

    # How the fields look WITHOUT focus, to compare with later
    normal_look = {"username": look_of("username"), "password": look_of("password")}

    def focus_is_visible():
        """The focused field must look different from its normal look (e.g. a coloured ring)."""
        current = focused_id()
        return look_of(current) != normal_look[current]

    # Step 1: press Tab until the username field has the focus (logical order: username first)
    for _ in range(5):
        page.keyboard.press("Tab")
        if focused_id() == "username":
            break
    assert focused_id() == "username", "Tab should reach the username field first"
    assert focus_is_visible(), "Focus on the username field should be visible"

    # Step 2: enter valid details, moving with Tab
    page.keyboard.type(USERNAME)
    page.keyboard.press("Tab")
    assert focused_id() == "password", "After username, Tab should go to the password field"
    assert focus_is_visible(), "Focus on the password field should be visible"
    page.keyboard.type(PASSWORD)

    # Step 3: press Enter -> logged in
    page.keyboard.press("Enter")
    page.wait_for_load_state()
    expect(page).not_to_have_url(f"{BASE_URL}/en/login")


# ---------------------------------------------------------------
# TC_17  Pages fit a 360px phone
# ---------------------------------------------------------------
def test_tc17_pages_fit_a_360px_phone(logged_in: Page):
    page = logged_in
    page.set_viewport_size({"width": 360, "height": 740})

    # Step 1: open the dashboard
    page.goto("/en/dashboard/")
    assert no_horizontal_scroll(page), "Dashboard is wider than the phone screen"

    # Step 2: open and close the navigation menu
    menu_button = page.locator("button.navbar-toggler:visible").first
    visible_menu = page.locator("#navbar-menu:visible")   # the page has a desktop and a mobile menu
    menu_button.click()
    expect(visible_menu.first).to_be_visible()
    expect(page.locator(".collapsing")).to_have_count(0)   # wait until the opening animation is finished
    menu_button.click()
    expect(visible_menu).to_have_count(0)

    # Step 3: open My times and the create form
    page.goto("/en/timesheet/")
    assert no_horizontal_scroll(page), "My times is wider than the phone screen"
    open_create_page(page)
    for name in ["begin_date", "begin_time", "description"]:
        expect(field(page, name)).to_be_visible()
    save_button = page.locator("form[name=timesheet_edit_form] [type=submit]").first
    save_button.scroll_into_view_if_needed()
    expect(save_button).to_be_visible()
    expect(save_button).to_be_enabled()
    assert no_horizontal_scroll(page), "The create form is wider than the phone screen"


# ---------------------------------------------------------------
# TC_18  Pages work at 200% zoom
# (200% zoom on a 1440px wide window shows the page like a 720px wide window)
# ---------------------------------------------------------------
def test_tc18_pages_work_at_200_percent_zoom(logged_in: Page):
    page = logged_in
    page.set_viewport_size({"width": 720, "height": 450})

    # Step 2: open My times and the create form
    page.goto("/en/timesheet/")
    assert no_horizontal_scroll(page), "My times is cut off at 200% zoom"
    open_create_page(page)
    assert no_horizontal_scroll(page), "The create form is cut off at 200% zoom"

    # Expected: all fields and Save can still be used
    for name in ["begin_date", "begin_time", "duration", "end_time", "description"]:
        expect(field(page, name)).to_be_visible()
        expect(field(page, name)).to_be_editable()
    save_button = page.locator("form[name=timesheet_edit_form] [type=submit]").first
    save_button.scroll_into_view_if_needed()
    expect(save_button).to_be_visible()


# ---------------------------------------------------------------
# TC_19  User sees only the allowed menus
# ---------------------------------------------------------------
def test_tc19_user_sees_only_allowed_menus(logged_in: Page):
    page = logged_in
    page.goto("/en/dashboard/")
    menu = page.locator("aside")

    # Expected: these menu items are shown
    for item in ["Dashboard", "My times", "Weekly hours", "Calendar", "Employment contract", "Reporting"]:
        expect(menu.get_by_text(item, exact=True).first).to_be_attached()

    # Expected: these menu items are NOT shown
    for item in ["All times", "Export", "Invoices", "Customers", "Projects", "Activities", "Tags",
                 "Teams", "Users", "Roles", "Plugins", "Settings", "Doctor"]:
        expect(menu.get_by_text(item, exact=True)).to_have_count(0)


# ---------------------------------------------------------------
# TC_20  User cannot open restricted pages by link
# (these are the addresses of All times, Customers, Teams, Users and Settings
#  as an administrator like susan_super sees them)
# ---------------------------------------------------------------
@pytest.mark.parametrize("address", [
    "/en/team/timesheet/",          # All times
    "/en/admin/customer/",          # Customers
    "/en/admin/teams/",             # Teams
    "/en/admin/user/",              # Users
    "/en/admin/system-config/",     # Settings
])
def test_tc20_user_cannot_open_restricted_pages(logged_in: Page, address):
    page = logged_in
    response = page.goto(address)

    # Expected: access is denied and no data from that page is shown
    assert response.status == 403, f"{address} returned status {response.status}, expected 403 (access denied)"
    expect(page.locator("table.dataTable tbody tr")).to_have_count(0)


# ---------------------------------------------------------------
# TC_21  Timesheet entry can be created
# ---------------------------------------------------------------
def test_tc21_timesheet_entry_can_be_created(logged_in: Page, cleanup_entries):
    page = logged_in
    description = unique_text("TC21")
    cleanup_entries.append(description)

    # Step 1: on My times click Create (the form opens in a pop-up)
    page.goto("/en/timesheet/")
    page.locator("a[href$='/timesheet/create']:visible").first.click()
    expect(page.locator(".modal.show form")).to_be_visible()
    page.wait_for_function("() => document.querySelector('.modal.show [id$=_form_project]')?.tomselect")

    # Step 2: select a customer, project and activity
    choose(page, "customer")
    choose_project_and_activity(page)
    project_name = field(page, "project").evaluate("s => s.selectedOptions[0].text.trim()")
    activity_name = field(page, "activity").evaluate("s => s.selectedOptions[0].text.trim()")

    # Step 3: today's date, From 09:00, To 12:00
    from datetime import date
    set_date(page, date.today())
    set_from(page, 9)
    set_to(page, 12)

    # Step 4: unique description, Save
    field(page, "description").fill(description)
    save_form(page)
    expect(page.locator(".modal.show form")).to_be_hidden()

    # Expected: entry listed with project, activity, description and duration 3:00
    search_my_times(page, description)
    expect(rows(page)).to_have_count(1)
    row = rows(page).first
    expect(row.locator(".col_project")).to_contain_text(project_name)
    expect(row.locator(".col_activity")).to_contain_text(activity_name)
    expect(row.locator(".col_description")).to_contain_text(description)
    assert duration_text(row.locator(".col_duration").inner_text()) == "3:00"


# ---------------------------------------------------------------
# TC_22  Project is required
# ---------------------------------------------------------------
def test_tc22_project_is_required(logged_in: Page, cleanup_entries):
    page = logged_in
    description = unique_text("TC22")
    cleanup_entries.append(description)

    # Step 1: valid times, Project left empty
    open_create_page(page)
    set_date(page, yesterday())
    set_from(page, 9)
    set_to(page, 10)
    field(page, "description").fill(description)

    # Step 2: Save
    save_form(page)

    # Expected: not saved (still on the create page) and the project field shows a message
    expect(page).to_have_url(f"{BASE_URL}/en/timesheet/create")
    message = field(page, "project").evaluate("s => s.validationMessage")
    assert message != "", "The empty project field should show a required message"
    search_my_times(page, description)
    expect(rows(page)).to_have_count(0)


# ---------------------------------------------------------------
# TC_23  Activity is required
# ---------------------------------------------------------------
def test_tc23_activity_is_required(logged_in: Page, cleanup_entries):
    page = logged_in
    description = unique_text("TC23")
    cleanup_entries.append(description)

    # Step 1: select a project and enter valid times
    open_create_page(page)
    set_date(page, yesterday())
    set_from(page, 9)
    set_to(page, 10)
    choose(page, "project")
    field(page, "description").fill(description)

    # Step 2: Activity left empty, Save
    save_form(page)

    # Expected: not saved and the activity field shows a message
    expect(page).to_have_url(f"{BASE_URL}/en/timesheet/create")
    message = field(page, "activity").evaluate("s => s.validationMessage")
    assert message != "", "The empty activity field should show a required message"
    search_my_times(page, description)
    expect(rows(page)).to_have_count(0)


# ---------------------------------------------------------------
# TC_24  Activity list follows the project
# ---------------------------------------------------------------
def test_tc24_activity_list_follows_the_project(logged_in: Page):
    page = logged_in
    open_create_page(page)

    # Steps 1-2: select projects one after another and note the activities of each.
    # Expected: we find two projects where EACH has activities the other one does not show.
    # (If Kimai kept showing the activities of the previous project, no such pair would exist.)
    noted = []
    for project in option_values(page, "project")[:10]:
        choose(page, "project", project)
        activities = set(option_texts(page, "activity"))
        for earlier in noted:
            if earlier - activities and activities - earlier:
                return  # found: the list really follows the project -> test passed
        noted.append(activities)

    pytest.fail("No two projects with their own activities found: the list does not follow the project")


# ---------------------------------------------------------------
# TC_25  End time before start is saved as overnight work
# ---------------------------------------------------------------
def test_tc25_end_before_start_is_overnight_work(logged_in: Page, cleanup_entries):
    page = logged_in
    description = unique_text("TC25")
    cleanup_entries.append(description)

    open_create_page(page)
    set_date(page, yesterday())
    # Step 1: project and activity
    choose_project_and_activity(page)
    # Step 2: From 22:00, To 02:00
    set_from(page, 22)
    set_to(page, 2)
    field(page, "description").fill(description)
    # Step 3: Save
    save_form(page)

    # Expected: saved, duration 4:00 (never negative)
    search_my_times(page, description)
    expect(rows(page)).to_have_count(1)
    assert duration_text(rows(page).first.locator(".col_duration").inner_text()) == "4:00"


# ---------------------------------------------------------------
# TC_26  Duration sets the end time
# ---------------------------------------------------------------
def test_tc26_duration_sets_the_end_time(logged_in: Page, cleanup_entries):
    page = logged_in
    description = unique_text("TC26")
    cleanup_entries.append(description)

    open_create_page(page)
    set_date(page, yesterday())
    # Step 1: From 10:00, To left empty
    set_from(page, 10)
    type_and_leave(page, field(page, "end_time"), "")
    # Step 2: duration 1:30
    type_and_leave(page, field(page, "duration"), "1:30")
    # Step 3: project, activity, Save
    choose_project_and_activity(page)
    field(page, "description").fill(description)
    save_form(page)

    # Expected: end time 11:30 and duration 1:30
    search_my_times(page, description)
    expect(rows(page)).to_have_count(1)
    row = rows(page).first
    expect(row.locator(".col_endtime")).to_contain_text("11:30")
    assert duration_text(row.locator(".col_duration").inner_text()) == "1:30"


# ---------------------------------------------------------------
# TC_27  Short time formats are accepted
# (The test case expects 7:00 and 16:45. The demo user has the 12-hour format,
#  so the same times are shown as 7:00 AM and 4:45 PM.)
# ---------------------------------------------------------------
def test_tc27_short_time_formats_are_accepted(logged_in: Page):
    page = logged_in
    open_create_page(page)

    # Step 1: type 7 in From and leave the field
    type_and_leave(page, field(page, "begin_time"), "7")
    # Step 2: type 1645 in To and leave the field
    type_and_leave(page, field(page, "end_time"), "1645")

    # Expected: 7:00 and 16:45, duration 9:45
    expect(field(page, "begin_time")).to_have_value(time_text(page, 7, 0))
    expect(field(page, "end_time")).to_have_value(time_text(page, 16, 45))
    assert duration_text(field(page, "duration").input_value()) == "9:45"


# ---------------------------------------------------------------
# TC_28  Invalid time is rejected
# ---------------------------------------------------------------
def test_tc28_invalid_time_is_rejected(logged_in: Page, cleanup_entries):
    page = logged_in
    description = unique_text("TC28")
    cleanup_entries.append(description)

    open_create_page(page)
    set_date(page, yesterday())
    choose_project_and_activity(page)
    set_to(page, 12)
    # Step 1: type abc in From
    type_and_leave(page, field(page, "begin_time"), "abc")
    value_after_typing = field(page, "begin_time").input_value()
    # Step 2: fill the other fields correctly and Save
    field(page, "description").fill(description)
    save_form(page)

    # Expected: entry is not saved and an error is shown next to the field
    search_my_times(page, description)
    expect(rows(page), f"Entry was saved although From was 'abc' (field showed '{value_after_typing}')").to_have_count(0)


# ---------------------------------------------------------------
# TC_29  Timer can be started and stopped
# ---------------------------------------------------------------
def test_tc29_timer_can_be_started_and_stopped(logged_in: Page, cleanup_entries):
    page = logged_in
    description = unique_text("TC29")
    cleanup_entries.append(description)

    # Steps 1-2: click play, select project and activity, save
    start_timer(page, description)

    # Expected: a running entry is shown in the toolbar
    expect(stop_button(page)).to_be_visible()

    # Step 3: wait one minute and click Stop
    page.wait_for_timeout(61_000)
    stop_button(page).click()
    expect(page.locator("a.ticktac-start:visible")).to_be_visible()

    # Expected: the entry has an end time and a duration
    search_my_times(page, description)
    expect(rows(page)).to_have_count(1)
    row = rows(page).first
    assert has_end_time(row), "The stopped entry has no end time"
    assert duration_text(row.locator(".col_duration").inner_text()) not in ("", "0:00")


# ---------------------------------------------------------------
# TC_30  Starting a second timer stops the first
# ---------------------------------------------------------------
def test_tc30_second_timer_stops_the_first(logged_in: Page, cleanup_entries):
    page = logged_in
    first = unique_text("TC30-first")
    second = first.replace("first", "second")
    cleanup_entries.extend([first, second])

    # Precondition: one timer is running
    start_timer(page, first)
    expect(stop_button(page)).to_be_visible()

    # Step 1: start a new timer for another activity
    start_timer(page, second, activity_number=1)

    # Step 2: check My times
    # Expected: the first entry has been stopped (it has an end time) ...
    search_my_times(page, first)
    expect(rows(page)).to_have_count(1)
    assert has_end_time(rows(page).first), "The first timer was not stopped"

    # ... and only the new timer is running (no end time)
    search_my_times(page, second)
    expect(rows(page)).to_have_count(1)
    assert not has_end_time(rows(page).first), "The second timer is not running"

    # Clean up: stop the running timer
    stop_button(page).click()
