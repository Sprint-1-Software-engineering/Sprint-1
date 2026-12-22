"""The main user journey, driven through the real pages of a real server.

One teacher and one student register on the registration form, sign in on the sign-in form, connect
with an invitation, publish and request a lesson, approve it, and share and download an assignment.
Every state change is made by clicking and typing; the only API calls here are read-only checks that
confirm what the server stored. Nothing is mocked or intercepted.
"""
import re

from playwright.sync_api import expect

import pages
from support import Account, day_at, png_bytes, sha256


def test_registration_to_assignment_download_through_the_ui(new_context, api, tmp_path):
    teacher, student = Account.fresh("teacher", "Tara"), Account.fresh("student", "Sam")

    teacher_page, student_page = new_context().new_page(), new_context().new_page()

    # 1. Registration and role-checked sign-in on the real forms.
    for page, account in ((teacher_page, teacher), (student_page, student)):
        pages.register_with_form(page, account)
        pages.sign_in_with_form(page, account)
        pages.finish_sign_in(page, account)
    expect(teacher_page.locator("#invite")).to_be_visible()
    expect(teacher_page.locator("#accept")).to_be_hidden()
    expect(student_page.locator("#accept")).to_be_visible()
    expect(student_page.locator("#invite")).to_be_hidden()

    # 2. Invitation: created by the teacher, accepted by the intended student.
    code = pages.create_invitation(teacher_page, student.email)
    pages.accept_invitation(student_page, code)
    expect(student_page.locator("#accept [role=status]")).to_have_text("Invitation accepted.")
    expect(student_page.locator("#connection-list")).to_contain_text(teacher.name)
    teacher_page.get_by_role("button", name="Refresh connections").click()
    expect(teacher_page.locator("#connection-list")).to_contain_text(student.name)

    # 3. The teacher publishes a future slot and sees it listed.
    start, end = day_at(5, 10), day_at(5, 11)
    pages.publish_slot(teacher_page, start, end)
    expect(teacher_page.locator("#publish [role=status]")).to_contain_text("Slot published")
    pages.load_availability(teacher_page)
    expect(teacher_page.locator("#slot-list li")).to_have_count(1)

    # 4. The connected student requests it.
    pages.load_availability(student_page, teacher.name)
    slot = student_page.locator("#slot-list li")
    expect(slot).to_have_count(1)
    slot.get_by_role("button", name="Request lesson").click()
    expect(student_page.locator("#slots [role=status]")).to_contain_text("Lesson requested")
    expect(slot).to_have_count(0)
    pages.apply_filters(student_page)
    expect(pages.booking_rows(student_page)).to_have_count(1)
    expect(pages.booking_rows(student_page).first).to_contain_text("pending")
    expect(pages.booking_rows(student_page).first.get_by_role("button", name="Cancel booking")).to_be_visible()
    expect(pages.booking_rows(student_page).first.get_by_role("button", name="Approve")).to_have_count(0)

    # 5. The owning teacher approves; both calendars show the lesson as approved.
    pages.apply_filters(teacher_page, "pending")
    row = pages.booking_rows(teacher_page).first
    expect(row).to_contain_text("pending")
    row.get_by_role("button", name="Approve").click()
    expect(teacher_page.locator("#calendar [role=status]")).to_contain_text("Booking approved.")
    pages.apply_filters(teacher_page, "approved")
    expect(pages.booking_rows(teacher_page)).to_have_count(1)
    expect(pages.booking_rows(teacher_page).first).to_contain_text("approved")
    pages.apply_filters(student_page)
    expect(pages.booking_rows(student_page).first).to_contain_text("approved")
    api.adopt(teacher, pages.session_token(teacher_page))
    api.adopt(student, pages.session_token(student_page))
    assert [(item["status"], item["teacherId"], item["studentId"]) for item in api.bookings(student)] == [
        ("approved", teacher.id, student.id)]

    # 6. The teacher shares a file; the student opens the details and downloads identical bytes.
    original = png_bytes()
    source = tmp_path / "worksheet.png"
    source.write_bytes(original)
    pages.share_assignment(teacher_page, student.name, "Fractions practice", source, "Solve all questions.")
    expect(teacher_page.locator("#share [role=alert]")).to_have_text("")
    expect(teacher_page.locator("#share [role=status]")).to_have_text("Assignment shared.")
    expect(teacher_page.locator("#assignment-list li")).to_have_count(1)

    student_page.get_by_role("button", name="Refresh assignments").click()
    student_page.locator("#assignment-list").get_by_role("button", name="Fractions practice").click()
    detail = student_page.locator("#assignment-detail")
    expect(detail.get_by_role("heading", name="Fractions practice")).to_be_visible()
    expect(detail).to_contain_text("Solve all questions.")
    with student_page.expect_download() as download:
        detail.get_by_role("button", name=re.compile(r"^Download worksheet\.png$")).click()
    assert sha256(open(download.value.path(), "rb").read()) == sha256(original)
    assert download.value.suggested_filename == "worksheet.png"
