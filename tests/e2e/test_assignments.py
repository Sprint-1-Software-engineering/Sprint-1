"""Assignments in the browser: file types, byte-exact download, third-party access and invalid files.

The teacher's upload and the student's download go through the real page and the real server.
Access checks use the real API with other accounts' real tokens.
"""
import struct

import pytest
from playwright.sync_api import expect

import pages
from support import pdf_bytes, png_bytes, sha256


def jpeg_bytes():
    return (b"\xff\xd8" + b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, 1, 1, 1) + b"\x01\x11\x00"
            + b"\xff\xda" + struct.pack(">HB", 8, 1) + b"\x01\x00\x00\x3f\x00" + b"\x12\x34" + b"\xff\xd9")


FILES = {
    "pdf": ("homework.pdf", pdf_bytes, "application/pdf"),
    "png": ("scan.png", lambda: png_bytes(size=64), "image/png"),
    "jpeg": ("photo.jpg", jpeg_bytes, "image/jpeg"),
}


def share_in_browser(page, student, title, path, instructions=""):
    pages.share_assignment(page, student.name, title, path, instructions)


@pytest.mark.parametrize("kind", sorted(FILES))
def test_each_allowed_type_downloads_byte_for_byte(api, connected, new_context, tmp_path, kind):
    teacher, student = connected
    name, make, media = FILES[kind]
    original = make()
    source = tmp_path / name
    source.write_bytes(original)

    teacher_page = new_context().new_page()
    pages.open_workspace(teacher_page, teacher)
    share_in_browser(teacher_page, student, "Reading " + kind, source, "Read and summarise.")
    expect(teacher_page.locator("#share [role=status]")).to_have_text("Assignment shared.")

    student_page = new_context().new_page()
    pages.open_workspace(student_page, student)
    student_page.locator("#assignment-list").get_by_role("button", name="Reading " + kind).click()
    detail = student_page.locator("#assignment-detail")
    expect(detail).to_contain_text("Read and summarise.")
    with student_page.expect_download() as download:
        detail.get_by_role("button", name="Download " + name).click()
    saved = open(download.value.path(), "rb").read()
    assert (len(saved), sha256(saved)) == (len(original), sha256(original))

    # The same bytes and headers come from the API, which is what a browser download uses.
    _, listing = api.json("GET", "/assignments", student.token, expect=200)
    status, headers, body = api.call("GET", f"/api/v1/assignments/{listing['items'][0]['id']}/file", student.token)
    assert (status, headers["Content-Type"], sha256(body)) == (200, media, sha256(original))
    assert headers["Content-Disposition"].startswith("attachment;")
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_third_accounts_cannot_read_or_download_and_anonymous_users_are_refused(api, connected, new_context):
    teacher, student = connected
    outsider_student, outsider_teacher = api.register("student", "Outsider"), api.register("teacher", "Outsider")
    status, created = api.share(teacher, student, "Private sheet", "private.pdf", pdf_bytes())
    assert status == 201
    base = f"/api/v1/assignments/{created['id']}"

    for outsider in (outsider_student, outsider_teacher):
        for path in (base, base + "/file"):
            assert api.call("GET", path, outsider.token)[0] == 403, (outsider.role, path)
    for path in (base, base + "/file", "/api/v1/assignments"):
        assert api.call("GET", path)[0] == 401
        assert api.call("GET", path, "not-a-real-token")[0] == 401
    assert api.call("GET", "/api/v1/assignments/not-an-id", teacher.token)[0] == 400
    assert api.call("GET", "/api/v1/assignments/00000000-0000-4000-8000-000000000000", teacher.token)[0] == 404
    assert api.call("GET", base + "/other", teacher.token)[0] == 404
    # The owner and the recipient can; the lists of outsiders stay empty.
    for owner in (teacher, student):
        assert api.call("GET", base, owner.token)[0] == 200
        assert api.call("GET", base + "/file", owner.token)[0] == 200
    for outsider in (outsider_student, outsider_teacher):
        assert api.json("GET", "/assignments", outsider.token, expect=200)[1] == {"items": []}

    page = new_context().new_page()
    pages.open_workspace(page, outsider_student)
    expect(page.locator("#assignments-state")).to_have_text("No results.")
    expect(page.locator("#assignment-list li")).to_have_count(0)


def test_teacher_can_only_pick_connected_students_and_the_api_agrees(api, connected, new_context):
    teacher, student = connected
    stranger = api.register("student", "Stranger")
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    options = page.locator("#share select[name=studentId] option")
    expect(options).to_have_text(["Choose a connection", student.name])
    status, _ = api.share(teacher, stranger, "Not allowed", "x.pdf", pdf_bytes())
    assert status == 403
    status, _ = api.share(teacher, type(stranger)("00000000-0000-4000-8000-000000000000", "student", "", "", ""),
                          "Nobody", "x.pdf", pdf_bytes())
    assert status == 404
    status, _ = api.share(student, teacher, "Reverse", "x.pdf", pdf_bytes())     # a student cannot assign
    assert status == 403


def test_invalid_files_are_refused_in_the_form_and_nothing_is_stored(api, connected, new_context, tmp_path):
    teacher, student = connected
    page = new_context().new_page()
    pages.open_workspace(page, teacher)
    alert = page.locator("#share [role=alert]")
    invalid = {
        "notes.png": b"this is plain text pretending to be a picture",
        "fake.pdf": b"MZ\x90\x00 not a document",
        "corrupt.png": png_bytes()[:-20],
        "script.jpg": b"<script>alert(1)</script>",
    }
    for name, content in invalid.items():
        source = tmp_path / name
        source.write_bytes(content)
        share_in_browser(page, student, "Invalid " + name, source)
        expect(alert).to_have_text("Choose a valid PDF, JPEG or PNG file.")
        expect(page.get_by_role("button", name="Share assignment")).to_be_enabled()
    assert api.json("GET", "/assignments", teacher.token, expect=200)[1] == {"items": []}
    assert api.json("GET", "/assignments", student.token, expect=200)[1] == {"items": []}

    # The same form still works afterwards.
    good = tmp_path / "good.png"
    good.write_bytes(png_bytes())
    share_in_browser(page, student, "Valid sheet", good)
    expect(page.locator("#share [role=status]")).to_have_text("Assignment shared.")
    assert len(api.json("GET", "/assignments", student.token, expect=200)[1]["items"]) == 1


def test_file_size_limit_is_ten_mebibytes(api, connected):
    teacher, student = connected
    limit = 10 * 1024 * 1024

    def pdf_of(size):
        head, tail = b"%PDF-1.4\n", b"\nstartxref\n9\n%%EOF"
        return head + b"x" * (size - len(head) - len(tail)) + tail

    status, created = api.share(teacher, student, "Exactly at the limit", "big.pdf", pdf_of(limit))
    assert status == 201 and created["sizeBytes"] == limit
    status, body = api.share(teacher, student, "One byte too large", "big.pdf", pdf_of(limit + 1))
    assert (status, body["code"]) == (413, "too_large")
    assert len(api.json("GET", "/assignments", student.token, expect=200)[1]["items"]) == 1
