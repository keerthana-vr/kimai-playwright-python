"""
helpers.py
----------
Small reusable functions used by the test files.
Keeping them here means each test only describes the STEPS of the test case.
"""

import re
import time
from datetime import date, timedelta

from playwright.sync_api import Page, expect

# Test data (the demo website uses these public accounts)
USERNAME = "john_user"
PASSWORD = "password"


# ---------------------------------------------------------------
# Login
# ---------------------------------------------------------------
def login(page: Page, username=USERNAME, password=PASSWORD):
    """Open the login page, type the username and password, click 'Log in'."""
    page.goto("/en/login")
    page.fill("#username", username)
    page.fill("#password", password)
    page.click("button:has-text('Log in')")
    page.wait_for_load_state()


def unique_text(prefix):
    """A text that is different every run, e.g. 'TC21-1767001234'. Used as description."""
    return f"{prefix}-{int(time.time())}"


# ---------------------------------------------------------------
# Timesheet form (Create / Edit entry)
# ---------------------------------------------------------------
def field(page: Page, name):
    """A field of the timesheet form, e.g. field(page, 'begin_time')."""
    return page.locator(f".modal.show [id$='_form_{name}'], form [id='timesheet_edit_form_{name}']").first


def type_and_leave(page: Page, input_box, text):
    """Clear a field, type text like a person, then press Tab to leave the field."""
    input_box.click()
    input_box.press("Control+a")
    input_box.press("Delete")
    if text:
        input_box.press_sequentially(text, delay=20)
    input_box.press("Tab")
    page.keyboard.press("Escape")  # close the date / time picker pop-up


def time_text(page: Page, hour, minute=0):
    """
    Write a time in the format the user has chosen in Kimai.
    The demo uses 12-hour format ('9:00 AM'), a 24-hour user would get '09:00'.
    """
    time_format = field(page, "begin_time").get_attribute("data-format") or "HH:mm"
    if "A" in time_format:
        suffix = "AM" if hour < 12 else "PM"
        hour12 = hour % 12 or 12
        return f"{hour12}:{minute:02d} {suffix}"
    return f"{hour:02d}:{minute:02d}"


def date_text(page: Page, day: date):
    """Write a date in the user's format, e.g. '12/29/2026' (M/D/YYYY on the demo)."""
    date_format = field(page, "begin_date").get_attribute("data-format") or "YYYY-MM-DD"
    return (date_format.replace("YYYY", str(day.year))
            .replace("MM", f"{day.month:02d}").replace("DD", f"{day.day:02d}")
            .replace("M", str(day.month)).replace("D", str(day.day)))


def set_date(page: Page, day: date):
    type_and_leave(page, field(page, "begin_date"), date_text(page, day))


def set_from(page: Page, hour, minute=0):
    type_and_leave(page, field(page, "begin_time"), time_text(page, hour, minute))


def set_to(page: Page, hour, minute=0):
    type_and_leave(page, field(page, "end_time"), time_text(page, hour, minute))


def option_values(page: Page, name):
    """All values in a dropdown (customer / project / activity), without the empty one."""
    return field(page, name).evaluate("s => [...s.options].map(o => o.value).filter(v => v)")


def option_texts(page: Page, name):
    return field(page, name).evaluate("s => [...s.options].filter(o => o.value).map(o => o.text.trim())")


def choose(page: Page, name, value=None):
    """
    Select a value in a Kimai dropdown (they use the 'Tom Select' library, so we set it with JavaScript).
    value=None -> choose the first option in the list.
    Choosing a customer or project reloads the next list, so we wait until our choice "sticks".
    """
    select = field(page, name)
    for _ in range(40):
        values = option_values(page, name)
        if values:
            break
        page.wait_for_timeout(250)
    wanted = str(value) if value is not None else values[0]
    for _ in range(20):
        select.evaluate("(s, v) => { if (s.value !== v) s.tomselect.setValue(v) }", wanted)
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(300)
        if select.input_value() == wanted:
            return wanted
    raise AssertionError(f"Could not select '{wanted}' in {name}")


def choose_project_and_activity(page: Page):
    """Pick the first project and the first activity of that project."""
    choose(page, "project")
    choose(page, "activity")


def open_create_page(page: Page):
    """Open the full-page 'Create' form and wait until the dropdowns are ready."""
    page.goto("/en/timesheet/create")
    expect(field(page, "project")).to_be_attached()
    page.wait_for_function("() => document.querySelector('#timesheet_edit_form_project')?.tomselect")
    return page


def save_form(page: Page):
    page.locator(".modal.show [type=submit], form[name=timesheet_edit_form] [type=submit]").first.click()
    page.wait_for_load_state()


# ---------------------------------------------------------------
# My times list
# ---------------------------------------------------------------
def search_my_times(page: Page, text):
    """Open My times showing only entries whose description contains the text."""
    page.goto(f"/en/timesheet/?searchTerm={text}&daterange=&performSearch=performSearch")
    page.wait_for_load_state()


def rows(page: Page):
    """The entry rows of the My times table."""
    return page.locator("table.dataTable tbody tr[data-href]")


def delete_entries(page: Page, text):
    """Clean up: delete every entry whose description contains the text."""
    for _ in range(10):
        search_my_times(page, text)
        if rows(page).count() == 0:
            return
        row = rows(page).first
        row.locator(".col_actions a[data-bs-toggle=dropdown]").click()
        row.locator(".dropdown-menu a").filter(has_text="Delete").click()
        page.locator(".modal.show .question-confirm").click()
        page.wait_for_load_state("networkidle")


def has_end_time(row):
    """True when the entry in this row is finished. A running entry shows only a dash, no digits."""
    return re.search(r"\d", row.locator(".col_endtime").inner_text()) is not None


def duration_text(text):
    """'03:00' or '3:00' -> '3:00' so durations can be compared."""
    match = re.search(r"(\d+):(\d{2})", text)
    return f"{int(match.group(1))}:{match.group(2)}" if match else text.strip()


def yesterday():
    return date.today() - timedelta(days=1)


# ---------------------------------------------------------------
# Timer (play / stop buttons in the top bar)
# ---------------------------------------------------------------
def start_timer(page: Page, description, activity_number=0):
    """
    Start a timer: click the green play button, choose project and activity, save.
    While another timer is running the play button is hidden, so then we use
    "Create" on My times instead (its end time is also empty, so it starts a timer too).
    activity_number: 0 = first activity in the list, 1 = second activity, ...
    """
    page.goto("/en/timesheet/")
    play_button = page.locator("a.ticktac-start:visible")
    if play_button.count() > 0:
        play_button.click()
    else:
        page.locator(".page-header a[href$='/timesheet/create']:visible, a.btn[href$='/timesheet/create']:visible").first.click()
    expect(page.locator(".modal.show form")).to_be_visible()
    page.wait_for_function("() => document.querySelector('.modal.show [id$=_form_project]')?.tomselect")
    # Empty end time and duration = the saved entry keeps running (= a timer).
    # (Only Tab here, no Escape: Escape would close the pop-up.)
    for name in ["end_time", "duration"]:
        field(page, name).fill("")
        field(page, name).press("Tab")
    choose(page, "project")
    choose(page, "activity", option_values(page, "activity")[activity_number])
    field(page, "description").fill(description)
    save_form(page)
    expect(page.locator(".modal.show form")).to_be_hidden()


def stop_button(page: Page):
    return page.locator("a.ticktac-stop:visible")
