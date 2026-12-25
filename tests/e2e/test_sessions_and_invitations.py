"""Sign-in, session and invitation failures, seen from the browser.

Expired sessions and expired invitations need a later clock than the app's own. The app has no test hook for
that (and must not get one), so those two tests move the single expiry value in the app's database through
`target.expire`, exactly like waiting an hour or a week would. Everything else is real time and real requests.
"""
import json
import secrets

from playwright.sync_api import expect

import pages
from support import PASSWORD


def test_sign_in_failures_stay_on_the_form_and_store_no_session(api, new_context):
    teacher = api.register("teacher", "Signin")
    page = new_context().new_page()

    pages.sign_in_with_form(page, teacher, password="not-the-password")
    expect(page.locator("#loginFormError")).to_have_text("E-posta veya şifre hatalı.")
    pages.sign_in_with_form(page, teacher, role="student")
    expect(page.locator("#loginFormError")).to_have_text("Bu hesap öğrenci hesabı değil.")
    assert page.evaluate("() => localStorage.getItem('tutorbridge_access_token')") is None
    assert page.url.endswith("/login.html")

    page.goto("/login.html")                       # no role chosen
    page.get_by_label("E-posta adresi").fill(teacher.email)
    page.get_by_label("Şifre", exact=True).fill(PASSWORD)
    page.get_by_role("button", name="Giriş yap").click()
    expect(page.locator("#loginRoleError")).to_have_text("Giriş türünü seçin.")
    expect(page.locator('input[name="loginRole"]').first).to_be_focused()

    pages.sign_in_with_form(page, teacher)         # the right role and password work after all
    pages.finish_sign_in(page, teacher)


def test_login_limit_blocks_only_the_attacked_account_and_not_a_correct_password_from_others(api, new_context):
    attacked, bystander = api.register("student", "Attacked"), api.register("student", "Bystander")
    for _ in range(5):
        assert api.call("POST", "/api/v1/auth/login", payload={"email": attacked.email, "password": "wrong-wrong-12"})[0] == 401
    status, headers, body = api.call("POST", "/api/v1/auth/login",
                                     payload={"email": attacked.email, "password": "wrong-wrong-12"})
    assert (status, headers.get("Retry-After") is not None, json.loads(body)["code"]) == (429, True, "too_many_attempts")

    page = new_context().new_page()
    pages.sign_in_with_form(page, attacked)                       # even the correct password is refused now
    expect(page.locator("#loginFormError")).to_have_text("Giriş denemeleri geçici olarak sınırlandı.")
    assert page.evaluate("() => localStorage.getItem('tutorbridge_access_token')") is None

    other = new_context().new_page()                              # another account, same address, signs in
    pages.sign_in_with_form(other, bystander)
    pages.finish_sign_in(other, bystander)


def test_an_unknown_session_token_returns_the_user_to_sign_in(new_context):
    page = new_context().new_page()
    page.goto("/login.html")
    page.evaluate("() => localStorage.setItem('tutorbridge_access_token', 'not-a-real-token')")
    page.goto("/workspace.html")
    expect(page.locator("#session")).to_have_text("Sign in to continue. Unfinished changes will not be sent automatically.")
    expect(page.locator("#workspace")).to_be_hidden()
    expect(page.get_by_role("link", name="Sign in again")).to_be_focused()
    assert page.evaluate("() => localStorage.getItem('tutorbridge_access_token')") is None
    page.get_by_role("link", name="Sign in again").click()
    page.wait_for_url("**/login.html")


def test_workspace_without_any_session_asks_to_sign_in(new_context):
    page = new_context().new_page()
    page.goto("/workspace.html")
    expect(page.get_by_role("link", name="Sign in again")).to_be_visible()
    expect(page.locator("#workspace")).to_be_hidden()


def test_an_expired_session_ends_at_the_next_action_and_a_new_sign_in_works(api, target, new_context):
    teacher = api.register("teacher", "Expiry")
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    target.expire("session", teacher.email)

    page.get_by_role("button", name="Refresh connections").click()
    expect(page.locator("#session")).to_have_text("Sign in to continue. Unfinished changes will not be sent automatically.")
    expect(page.locator("#workspace")).to_be_hidden()
    assert page.evaluate("() => localStorage.getItem('tutorbridge_access_token')") is None
    assert api.call("GET", "/api/v1/users/me", teacher.token)[0] == 401
    assert api.call("GET", "/api/v1/assignments", teacher.token)[0] == 401

    pages.sign_in_with_form(page, teacher)
    pages.finish_sign_in(page, teacher)


def test_an_unfinished_form_is_not_sent_after_the_session_ends(api, target, new_context):
    teacher = api.register("teacher", "Unsent")
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    target.expire("session", teacher.email)
    posts = []
    page.on("request", lambda request: posts.append(request.url) if request.method == "POST" else None)
    page.locator("#invite").get_by_label("Student email").fill("late@e2e.example.test")
    page.locator("#invite").get_by_role("button", name="Create invitation").click()
    expect(page.locator("#workspace")).to_be_hidden()
    assert len(posts) == 1 and posts[0].endswith("/api/v1/invitations")             # one attempt, no automatic retry
    expect(page.locator("#invite input")).to_have_value("")                          # nothing is left on the screen


def test_invitation_failures_never_create_a_connection(api, target, connected, new_context):
    teacher, student = connected
    page = new_context().new_page()
    pages.open_workspace(page, student)
    alert = page.locator("#accept [role=alert]")

    def attempt(code):
        pages.accept_invitation(page, code)

    attempt(secrets.token_urlsafe(32))                                   # well-formed but never issued
    expect(alert).to_have_text("The item or backend endpoint is unavailable.")
    attempt("short")                                                     # malformed
    expect(alert).to_have_text("Geçerli bir davet kodu girin.")
    attempt("x" * 129)
    expect(alert).to_have_text("Geçerli bir davet kodu girin.")

    stranger_student = api.register("student", "Stranger")
    other_teacher = api.register("teacher", "Other")
    invitation = api.json("POST", "/invitations", other_teacher.token, {"studentEmail": stranger_student.email},
                          expect=201)[1]
    attempt(invitation["code"])                                          # issued for someone else
    expect(alert).to_have_text("You do not have access to this action.")

    stale = api.json("POST", "/invitations", other_teacher.token, {"studentEmail": student.email}, expect=201)[1]
    target.expire("invitation", student.email)
    attempt(stale["code"])                                               # expired
    expect(alert).to_have_text("This changed while you were working. Refresh and try again.")

    assert api.json("GET", "/students/me/teachers", student.token, expect=200)[1]["items"] == [
        {"id": teacher.id, "name": teacher.name, "email": teacher.email, "role": "teacher"}]
    assert api.json("GET", "/teachers/me/students", other_teacher.token, expect=200)[1] == {"items": []}
    assert api.json("GET", "/students/me/teachers", stranger_student.token, expect=200)[1] == {"items": []}


def test_a_used_code_cannot_be_used_again_and_a_connected_student_cannot_be_invited_again(api, new_context):
    teacher, student, late = api.register("teacher", "Inviter"), api.register("student", "Invitee"), api.register("student", "Late")
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    code = pages.create_invitation(page, student.email)
    api.json("POST", "/invitations/accept", student.token, {"code": code}, expect=201)

    api.json("POST", "/invitations/accept", student.token, {"code": code}, expect=409)       # already consumed
    api.json("POST", "/invitations/accept", late.token, {"code": code}, expect=403)          # and not theirs anyway

    form = page.locator("#invite")
    form.get_by_label("Student email").fill(student.email)
    form.get_by_role("button", name="Create invitation").click()
    expect(form.locator("[role=alert]")).to_have_text("This changed while you were working. Refresh and try again.")
    assert api.json("GET", "/teachers/me/students", teacher.token, expect=200)[1]["items"][0]["id"] == student.id


def test_invitation_form_rejects_an_invalid_address_and_a_student_cannot_invite(api, new_context):
    teacher, student = api.register("teacher", "Strict"), api.register("student", "Strict")
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    form = page.locator("#invite")
    form.get_by_label("Student email").fill("not-an-address")
    form.get_by_role("button", name="Create invitation").click()
    message = form.get_by_label("Student email").evaluate("input => input.validationMessage")
    assert message, "the browser must block an invalid address before sending"
    assert api.json("POST", "/invitations", student.token, {"studentEmail": "a@e2e.example.test"})[0] == 403
    assert api.json("POST", "/invitations", None, {"studentEmail": "a@e2e.example.test"})[0] == 401
