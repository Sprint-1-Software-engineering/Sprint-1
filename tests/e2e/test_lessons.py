"""Lesson flow in the browser: reject, cancel before start, the start-time limit, overlaps, double actions and
recovery when only the list refresh fails. Setup uses the real API; each checked state change is made on the
page and then confirmed against the server. The only simulated condition is a failing network request, and
only where a test says so; it never replaces a successful write.
"""
import re
import time
from datetime import datetime, timedelta, timezone

import pytest
from playwright.sync_api import expect

import pages
from support import day_at, local_input

CONFLICT = "This changed while you were working. Refresh and try again."


def pending_booking(api, teacher, student, day, hour=10):
    slot = api.publish(teacher, day_at(day, hour), day_at(day, hour + 1))
    return slot, api.request_lesson(student, slot)


def status_of(api, account, booking):
    return next(item["status"] for item in api.bookings(account) if item["id"] == booking["id"])


def row_for(page, status):
    return pages.booking_rows(page).filter(has_text=status).first


def test_teacher_rejects_a_pending_request(api, connected, new_context):
    teacher, student = connected
    _, booking = pending_booking(api, teacher, student, 6)
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    pages.apply_filters(page, "pending")
    row = row_for(page, "pending")
    row.get_by_role("button", name="Reject").click()
    expect(page.locator("#calendar [role=status]")).to_contain_text("Booking rejected.")
    assert status_of(api, student, booking) == "rejected"
    pages.apply_filters(page, "rejected")
    expect(row_for(page, "rejected")).to_be_visible()
    expect(row_for(page, "rejected").get_by_role("button")).to_have_count(0)   # a rejected request has no actions


@pytest.mark.parametrize("actor_role, approved", [
    ("student", False), ("student", True), ("teacher", False), ("teacher", True)])
def test_either_participant_can_cancel_before_the_lesson_starts(api, connected, new_context, actor_role, approved):
    teacher, student = connected
    slot, booking = pending_booking(api, teacher, student, 7)
    if approved:
        api.set_status(teacher, booking, "approved")
    actor = teacher if actor_role == "teacher" else student
    page = new_context().new_page()
    pages.open_workspace(page, actor)
    pages.apply_filters(page, "approved" if approved else "pending")
    row_for(page, "approved" if approved else "pending").get_by_role("button", name="Cancel booking").click()
    expect(page.locator("#calendar [role=status]")).to_contain_text("Booking cancelled.")
    assert status_of(api, student, booking) == "cancelled"
    pages.apply_filters(page, "cancelled")
    expect(row_for(page, "cancelled")).to_be_visible()
    expect(row_for(page, "cancelled").get_by_role("button")).to_have_count(0)
    # A cancelled lesson is terminal, but its slot is free again for a new request.
    api.set_status(teacher, booking, "cancelled", expect=409)
    api.request_lesson(student, slot)


def wait_until_after(moment, margin=1.5):
    """Wait on the real clock until `moment` has passed. Bounded: gives up after 60 seconds."""
    deadline = time.monotonic() + 60
    while datetime.now(timezone.utc) < moment + timedelta(seconds=margin):
        assert time.monotonic() < deadline, "the lesson start time never passed"
        time.sleep(0.2)


def test_a_lesson_that_has_started_cannot_be_cancelled(api, connected, new_context):
    teacher, student = connected
    start = datetime.now(timezone.utc) + timedelta(seconds=8)
    slot = api.publish(teacher, start, start + timedelta(hours=1))
    booking = api.request_lesson(student, slot)
    api.set_status(teacher, booking, "approved")
    wait_until_after(start)

    for actor in (student, teacher):
        _, problem = api.set_status(actor, booking, "cancelled", expect=409)
        assert problem["code"] == "conflict"
    assert status_of(api, student, booking) == "approved"

    for actor in (student, teacher):
        page = new_context().new_page()
        pages.open_workspace(page, actor)
        pages.apply_filters(page, "approved")
        row = row_for(page, "approved")
        expect(row).to_be_visible()
        expect(row.get_by_role("button", name="Cancel booking")).to_have_count(0)
    # The server also refuses a late request for the same slot.
    other = api.register("student", "Late")
    api.connect(teacher, other)
    api.json("POST", "/bookings", other.token, {"availabilityId": slot["id"]}, expect=409)


def test_overlapping_slot_is_refused_and_an_adjacent_one_is_accepted(connected, new_context):
    teacher, _ = connected
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    form = page.locator("#publish")
    pages.publish_slot(page, day_at(8, 10), day_at(8, 11))
    expect(form.locator("[role=status]")).to_contain_text("Slot published")

    pages.publish_slot(page, day_at(8, 10, 30), day_at(8, 11, 30))
    expect(form.locator("[role=alert]")).to_have_text(CONFLICT)
    pages.publish_slot(page, day_at(8, 9), day_at(8, 10, 1))
    expect(form.locator("[role=alert]")).to_have_text(CONFLICT)
    pages.publish_slot(page, day_at(8, 11), day_at(8, 12))                 # starts exactly when the first ends
    expect(form.locator("[role=status]")).to_contain_text("Slot published")
    pages.load_availability(page)
    expect(page.locator("#slot-list li")).to_have_count(2)


def test_a_past_slot_and_a_backwards_slot_are_refused(connected, new_context):
    teacher, _ = connected
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    form = page.locator("#publish")
    pages.publish_slot(page, day_at(-2, 10), day_at(-2, 11))
    expect(form.locator("[role=alert]")).not_to_have_text("")
    pages.publish_slot(page, day_at(9, 11), day_at(9, 10))
    expect(form.locator("[role=alert]")).to_have_text("From must be earlier than To.")
    pages.load_availability(page)
    expect(page.locator("#slot-list li")).to_have_count(0)


def test_two_students_cannot_both_hold_an_approved_lesson_for_one_slot(api, connected, new_context):
    teacher, first = connected
    second = api.register("student", "Second")
    api.connect(teacher, second)
    slot = api.publish(teacher, day_at(10, 10), day_at(10, 11))
    one, two = api.request_lesson(first, slot), api.request_lesson(second, slot)   # both may ask
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    pages.apply_filters(page, "pending")
    expect(pages.booking_rows(page)).to_have_count(2)
    pages.booking_rows(page).first.get_by_role("button", name="Approve").click()
    expect(page.locator("#calendar [role=status]")).to_contain_text("Booking approved.")
    # The second request is still pending in the list; approving it must fail and change nothing.
    row = row_for(page, "pending")
    row.get_by_role("button", name="Approve").click()
    expect(page.locator("#calendar [role=status]")).to_have_text(CONFLICT)
    expect(row.get_by_role("button", name="Approve")).to_be_enabled()
    states = sorted([status_of(api, first, one), status_of(api, second, two)])
    assert states == ["approved", "pending"]
    # And a request for an already approved slot is refused up front.
    third = api.register("student", "Third")
    api.connect(teacher, third)
    api.json("POST", "/bookings", third.token, {"availabilityId": slot["id"]}, expect=409)


def hold_status_changes(page):
    """Hold every booking status change at the browser until the test releases it. The request itself is real."""
    held = []
    page.route(re.compile(r"/api/v1/bookings/[^/]+/status$"), lambda route: held.append(route))
    return held


def test_buttons_of_one_booking_are_disabled_while_a_change_is_in_flight(api, connected, new_context):
    teacher, student = connected
    _, booking = pending_booking(api, teacher, student, 11)
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    pages.apply_filters(page, "pending")
    row = row_for(page, "pending")
    approve, reject = row.get_by_role("button", name="Approve"), row.get_by_role("button", name="Reject")
    held = hold_status_changes(page)
    approve.click()
    expect(approve).to_be_disabled()
    expect(reject).to_be_disabled()
    reject.click(force=True)            # a second, conflicting action while the first is pending
    approve.click(force=True)
    expect(approve).to_be_disabled()
    assert len(held) == 1, "exactly one status request may be in flight"
    held[0].continue_()
    expect(page.locator("#calendar [role=status]")).to_contain_text("Booking approved.")
    assert status_of(api, student, booking) == "approved"


def test_a_double_click_on_cancel_sends_one_request(api, connected, new_context):
    teacher, student = connected
    _, booking = pending_booking(api, teacher, student, 12)
    page = new_context().new_page()
    pages.open_workspace(page, student)
    pages.apply_filters(page, "pending")
    cancel = row_for(page, "pending").get_by_role("button", name="Cancel booking")
    held = hold_status_changes(page)
    cancel.dblclick(force=True)
    expect(cancel).to_be_disabled()
    assert len(held) == 1
    held[0].continue_()
    expect(page.locator("#calendar [role=status]")).to_contain_text("Booking cancelled.")
    assert status_of(api, student, booking) == "cancelled"


def test_a_failed_refresh_after_a_successful_change_can_be_recovered(api, connected, new_context):
    teacher, student = connected
    _, booking = pending_booking(api, teacher, student, 13)
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    pages.apply_filters(page, "pending")
    expect(row_for(page, "pending")).to_be_visible()

    def drop_list_reads(route):
        route.abort() if route.request.method == "GET" else route.fallback()

    list_url = re.compile(r"/api/v1/bookings(\?.*)?$")
    page.route(list_url, drop_list_reads)
    row_for(page, "pending").get_by_role("button", name="Approve").click()
    status = page.locator("#calendar [role=status]")
    expect(status).to_have_text("Booking approved. Select Apply filters to reload the calendar.")
    assert status_of(api, student, booking) == "approved"       # the write really happened
    expect(pages.booking_rows(page)).to_have_count(0)

    page.unroute(list_url)
    pages.apply_filters(page, "approved")
    expect(row_for(page, "approved")).to_be_visible()
    expect(status).to_have_text("Lessons loaded.")


def test_availability_failure_leaves_the_form_usable(connected, new_context):
    teacher, _ = connected
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    outage = re.compile(r"/api/v1/availability$")
    page.route(outage, lambda route: route.abort() if route.request.method == "POST" else route.fallback())
    pages.publish_slot(page, day_at(14, 10), day_at(14, 11))
    expect(page.locator("#publish [role=alert]")).not_to_have_text("")
    expect(page.get_by_role("button", name="Publish slot")).to_be_enabled()
    page.unroute(outage)
    form = page.locator("#publish")
    form.get_by_label("Slot starts").fill(local_input(day_at(14, 10)))
    form.get_by_label("Slot ends").fill(local_input(day_at(14, 11)))
    form.get_by_role("button", name="Publish slot").click()
    expect(form.locator("[role=status]")).to_contain_text("Slot published")


def test_clear_filters_reloads_calendar_after_reset_defaults(api, connected, new_context):
    teacher, student = connected
    _, booking = pending_booking(api, teacher, student, 6)
    api.set_status(teacher, booking, "rejected")
    page = new_context().new_page()
    pages.open_workspace(page, student)
    form = page.locator("#calendar")
    form.get_by_label("From", exact=True).fill(local_input(day_at(7, 0)))
    form.get_by_label("To", exact=True).fill(local_input(day_at(8, 0)))
    pages.apply_filters(page, "pending")
    message = form.locator('[role="status"]')
    expect(message).to_have_text("No lessons match these filters.")

    form.get_by_role("button", name="Clear filters", exact=True).click()

    expect(form.get_by_label("From", exact=True)).to_have_value("")
    expect(form.get_by_label("To", exact=True)).to_have_value("")
    expect(form.get_by_role("combobox", name="Status", exact=True)).to_have_value("")
    expect(message).to_have_text("Lessons loaded.")
    expect(pages.booking_rows(page)).to_have_count(1)
    expect(row_for(page, "rejected")).to_be_visible()
    assert status_of(api, student, booking) == "rejected"
