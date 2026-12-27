"""Browser actions shared by the end-to-end tests. Each helper performs what a person does, then waits for
the page's own confirmation (a status or alert message, a row, a disabled/enabled control), never for a
fixed time. Locators use roles, labels and visible names (see docs/final/UI-Readiness.md)."""
import re

from playwright.sync_api import Page, expect

from support import PASSWORD, SHARE_CODE, local_input


def role_option(page: Page, role):
    """The visible role card ("Öğretmen" / "Öğrenci"); matched by its radio value because the teacher card
    also mentions the word "öğrenci" in its description."""
    return page.locator(f'label.role-option:has(input[value="{role}"])')


def register_with_form(page: Page, account):
    page.goto("/register.html")
    page.get_by_label("Ad", exact=True).fill(account.first)
    page.get_by_label("Soyad", exact=True).fill(account.last)
    page.get_by_label("E-posta adresi").fill(account.email)
    role_option(page, account.role).click()
    page.get_by_label("Şifre", exact=True).fill(PASSWORD)
    page.get_by_label("Şifre tekrar").fill(PASSWORD)
    page.locator("label.terms .checkmark").click()
    page.get_by_role("button", name="Hesap oluştur").click()
    page.wait_for_url("**/login.html")


def sign_in_with_form(page: Page, account, role=None, password=PASSWORD):
    page.goto("/login.html")
    page.get_by_label("E-posta adresi").fill(account.email)
    page.get_by_label("Şifre", exact=True).fill(password)
    role_option(page, role or account.role).click()
    page.get_by_role("button", name="Giriş yap").click()


def finish_sign_in(page: Page, account):
    page.wait_for_url("**/workspace.html")
    expect(page.locator("#identity")).to_have_text(f"{account.name} · {account.role}")
    expect(page.locator("#workspace")).to_be_visible()


def session_token(page: Page):
    return page.evaluate("() => localStorage.getItem('tutorbridge_access_token')")


def open_workspace(page: Page, account):
    """Open the workspace with a real session obtained from the API login (setup, not the journey under test)."""
    page.goto("/login.html")
    page.evaluate("token => localStorage.setItem('tutorbridge_access_token', token)", account.token)
    page.goto("/workspace.html")
    finish_sign_in(page, account)


def submit(form):
    form.get_by_role("button").first.click()


def message(form, role):
    return form.locator(f'[role="{role}"]')


def create_invitation(page: Page, student_email):
    form = page.locator("#invite")
    form.get_by_label("Student email").fill(student_email)
    submit(form)
    expect(message(form, "status")).to_contain_text("Share code")
    return SHARE_CODE.search(message(form, "status").inner_text()).group(1)


def accept_invitation(page: Page, code):
    form = page.locator("#accept")
    form.get_by_label("Invitation code").fill(code)
    submit(form)


def publish_slot(page: Page, start, end):
    form = page.locator("#publish")
    form.get_by_label("Slot starts").fill(local_input(start))
    form.get_by_label("Slot ends").fill(local_input(end))
    submit(form)


def load_availability(page: Page, teacher_name=None):
    form = page.locator("#slots")
    if teacher_name:
        expect(form.locator("option", has_text=teacher_name)).to_have_count(1)
        form.get_by_label("Teacher").select_option(label=teacher_name)
    form.get_by_role("button", name="Load availability").click()
    expect(message(form, "status")).to_have_text(re.compile("Availability loaded|No available slots"))


def apply_filters(page: Page, status=None):
    form = page.locator("#calendar")
    if status is not None:
        form.get_by_label("Status").select_option(status)
    form.get_by_role("button", name="Apply filters").click()


def booking_rows(page: Page):
    return page.locator("#booking-list li")


def share_assignment(page: Page, student_name, title, path, instructions=""):
    form = page.locator("#share")
    expect(form.locator("option", has_text=student_name)).to_have_count(1)
    form.get_by_label("Connected student").select_option(label=student_name)
    form.get_by_label("Title").fill(title)
    form.get_by_label("Instructions").fill(instructions)
    form.get_by_label("File").set_input_files(str(path))
    form.get_by_role("button", name="Share assignment").click()
