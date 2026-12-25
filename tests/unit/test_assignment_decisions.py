"""Unit tests for the decisions in src/assignments.py (file format, limits, authorization).

Each class pins one rule from the assignment contract:

* content decides the file type, never the file name or the declared media type (PDF, JPEG, PNG only);
* the upload limits (10 MiB file, 120-character title, 2000-character instructions) are inclusive
  on the limit and rejected one past it;
* only the creating teacher or the recipient student can read an assignment or its file, and the
  decision is made before any file bytes are opened.

Nothing here opens a socket or a database file: requests are in-memory and the database is the
ScriptedDatabase double from handler_support. HTTP behaviour against the real server is covered
by tests/test_assignments_api.py and tests/integration_assignments.py, which are not unit tests.
"""
import io
import struct
import unittest
import zlib
from http.client import HTTPMessage
from types import SimpleNamespace
from unittest.mock import patch

from src import assignments, server

from .handler_support import STUDENT, TEACHER, ScriptedDatabase, make_handler, sent

STUDENT_ID = STUDENT["id"]
OTHER_STUDENT = {"id": "33333333-3333-4333-8333-333333333333", "name": "Other Student",
                 "email": "other@example.test", "role": "student"}
OTHER_TEACHER = {"id": "44444444-4444-4444-8444-444444444444", "name": "Other Teacher",
                 "email": "other-teacher@example.test", "role": "teacher"}
ASSIGNMENT_ID = "55555555-5555-4555-8555-555555555555"


def chunk(kind, data=b""):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png(*, width=1, height=1, depth=8, color=2, compression=0, filtering=0, interlace=0,
        raw=None, before=(), after=(), ihdr=None, idat=None, tail=b""):
    """Build a PNG. `raw` is the uncompressed scanline data (defaults to one RGB pixel)."""
    header = chunk(b"IHDR", ihdr if ihdr is not None else
                   struct.pack(">IIBBBBB", width, height, depth, color, compression, filtering, interlace))
    data = zlib.compress(b"\x00\xff\x00\x00" if raw is None else raw) if idat is None else idat
    return (b"\x89PNG\r\n\x1a\n" + header + b"".join(before) + chunk(b"IDAT", data)
            + b"".join(after) + chunk(b"IEND") + tail)


def jpeg(*, height=1, width=1, frame=True, scan=True, end=b"\xff\xd9", entropy=b"\x00"):
    out = b"\xff\xd8"
    if frame:
        out += b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, height, width, 1) + b"\x01\x11\x00"
    if scan:
        out += b"\xff\xda" + struct.pack(">HB", 8, 1) + b"\x01\x00" + b"\x00\x3f\x00" + entropy
    return out + end


def pdf(version=b"1.7", eol=b"\n", trailer=b"startxref\n9\n%%EOF\n"):
    return b"%PDF-" + version + eol + b"1 0 obj\n<<>>\nendobj\n" + trailer


class FileContentDecidesTypeTests(unittest.TestCase):
    def media(self, data):
        return assignments.file_format(data)

    def rejected(self, data):
        with self.assertRaises(assignments.AssignmentError) as caught:
            assignments.file_format(data)
        self.assertEqual((caught.exception.status, caught.exception.payload["code"]),
                         (415, "unsupported_media"))

    def test_the_three_allowed_types_are_recognised_by_content(self):
        self.assertEqual(self.media(png()), ("image/png", ".png"))
        self.assertEqual(self.media(jpeg()), ("image/jpeg", ".jpg"))
        self.assertEqual(self.media(pdf()), ("application/pdf", ".pdf"))

    def test_text_scripts_and_empty_data_are_not_accepted(self):
        for data in (b"", b"plain text", b"<html><script>alert(1)</script></html>", b"MZ\x90\x00",
                     b"GIF89a\x01\x00\x01\x00", b"PK\x03\x04", b"\x00" * 64):
            with self.subTest(data=data[:12]):
                self.rejected(data)

    def test_a_signature_alone_is_not_a_valid_file(self):
        for data in (b"\x89PNG\r\n\x1a\n", b"\xff\xd8", b"\xff\xd8\xff\xd9", b"%PDF-1.7\n"):
            with self.subTest(data=data):
                self.rejected(data)

    def test_pdf_versions_one_zero_to_one_seven_and_two_zero_only(self):
        for version in (b"1.0", b"1.4", b"1.7", b"2.0"):
            with self.subTest(version=version):
                self.assertEqual(self.media(pdf(version))[0], "application/pdf")
        for version in (b"1.8", b"2.1", b"3.0", b"0.9", b"1.10"):
            with self.subTest(version=version):
                self.rejected(pdf(version))

    def test_pdf_header_must_end_its_line_and_the_trailer_must_close_the_file(self):
        self.assertEqual(self.media(pdf(eol=b"\r\n"))[0], "application/pdf")
        self.rejected(pdf(eol=b" "))
        self.rejected(pdf(trailer=b"startxref\n9\n"))
        self.rejected(pdf(trailer=b"startxref\n9\n%%EOF\nextra"))
        self.rejected(pdf(trailer=b"startxref\nabc\n%%EOF\n"))
        self.assertEqual(self.media(pdf(trailer=b"startxref\n9\n%%EOF"))[0], "application/pdf")
        self.assertEqual(self.media(pdf(trailer=b"startxref\n9\n%%EOF\r\n\r\n"))[0], "application/pdf")


class PngContentTests(unittest.TestCase):
    def valid(self, data):
        self.assertTrue(assignments.png_content(data))

    def invalid(self, data):
        self.assertFalse(assignments.png_content(data))

    def test_every_valid_colour_type_and_depth_pair_is_accepted(self):
        samples = [
            (0, 1, b"\x00\x80"), (0, 8, b"\x00\x7f"), (0, 16, b"\x00\x00\x7f"),
            (2, 8, b"\x00\x01\x02\x03"), (2, 16, b"\x00" + b"\x01" * 6),
            (4, 8, b"\x00\x01\x02"), (4, 16, b"\x00\x01\x02\x03\x04"),
            (6, 8, b"\x00\x01\x02\x03\x04"), (6, 16, b"\x00" + b"\x01" * 8),
        ]
        for color, depth, raw in samples:
            with self.subTest(color=color, depth=depth):
                self.valid(png(color=color, depth=depth, raw=raw))

    def test_depth_must_match_the_colour_type(self):
        for color, depth in ((2, 4), (2, 1), (4, 4), (6, 4), (0, 3), (3, 16), (1, 8), (5, 8), (0, 0)):
            with self.subTest(color=color, depth=depth):
                self.invalid(png(color=color, depth=depth))

    def test_header_fields_are_validated(self):
        self.invalid(png(width=0))
        self.invalid(png(height=0))
        self.invalid(png(compression=1))
        self.invalid(png(filtering=1))
        self.invalid(png(interlace=2))
        self.invalid(png(ihdr=b"\x00" * 12))      # wrong IHDR size
        self.invalid(png(ihdr=b"\x00" * 14))

    def test_pixel_data_must_decode_to_exactly_the_expected_size(self):
        self.invalid(png(raw=b"\x00\xff\x00"))               # one byte short
        self.invalid(png(raw=b"\x00\xff\x00\x00\x00"))       # one byte too many
        self.invalid(png(idat=b"not zlib data"))
        self.invalid(png(idat=zlib.compress(b"\x00\xff\x00\x00") + b"junk"))   # trailing bytes after the stream
        self.invalid(png(idat=zlib.compress(b"\x00\xff\x00\x00")[:-3]))        # truncated stream

    def test_filter_type_byte_of_each_row_must_be_known(self):
        self.valid(png(raw=b"\x04\xff\x00\x00"))
        self.invalid(png(raw=b"\x05\xff\x00\x00"))
        two_rows = png(height=2, raw=b"\x00\xff\x00\x00" + b"\x09\x00\x00\x00")
        self.invalid(two_rows)

    def test_interlaced_images_use_the_adam7_row_sizes(self):
        # A 2x2 grey image has three non-empty Adam7 passes: 1x1, 1x1 and 2x1 pixels = 2 + 2 + 3 bytes.
        self.valid(png(width=2, height=2, color=0, interlace=1, raw=b"\x00\x01" + b"\x00\x02" + b"\x00\x03\x04"))
        self.invalid(png(width=2, height=2, color=0, interlace=1, raw=b"\x00" * 6))
        self.invalid(png(width=2, height=2, color=0, interlace=1, raw=b"\x00" * 8))

    def test_a_declared_size_far_beyond_the_limit_is_rejected_before_decompression(self):
        huge = png(width=65535, height=65535, color=0, raw=b"\x00")
        with patch.object(assignments.zlib, "decompressobj") as decoder:
            self.invalid(huge)
        decoder.assert_not_called()

    def test_decompressed_data_is_capped_at_one_more_byte_than_declared(self):
        # A small stream that expands far beyond the declared size must not be fully inflated.
        bomb = zlib.compress(b"\x00" * (4 * 1024 * 1024))
        self.invalid(png(idat=bomb))

    def test_chunk_checksums_and_structure_are_checked(self):
        good = png()
        self.invalid(good[:-1])                                   # truncated
        self.invalid(good + b"\x00")                              # data after IEND
        corrupted = bytearray(good)
        corrupted[32] ^= 0xFF                                     # last byte of the IHDR checksum
        self.invalid(bytes(corrupted))
        self.invalid(b"\x89PNG\r\n\x1a\n" + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND"))
        self.invalid(png()[:8] + chunk(b"tEXt", b"a\x00b") + png()[8:])   # IHDR must come first
        self.invalid(png()[:-12] + chunk(b"IEND", b"\x00"))       # IEND must be empty
        # A chunk that declares more data than the file holds.
        self.invalid(b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 1000) + b"IHDR" + b"\x00" * 20)

    def test_a_missing_iend_is_rejected(self):
        without_end = png()[:-12]
        self.invalid(without_end)

    def test_unknown_critical_chunks_are_rejected_but_ancillary_chunks_are_allowed(self):
        self.valid(png(before=[chunk(b"tEXt", b"Comment\x00synthetic")]))
        self.invalid(png(before=[chunk(b"ABCD", b"x")]))          # upper-case first letter = critical

    def test_ancillary_chunk_between_image_data_chunks_ends_the_image_data(self):
        data = zlib.compress(b"\x00\xff\x00\x00")
        split = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", data[:5]) + chunk(b"tEXt", b"a\x00b") + chunk(b"IDAT", data[5:])
                 + chunk(b"IEND"))
        self.invalid(split)

    def test_image_data_may_be_split_across_consecutive_chunks(self):
        data = zlib.compress(b"\x00\xff\x00\x00")
        split = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", data[:5]) + chunk(b"IDAT", data[5:]) + chunk(b"IEND"))
        self.valid(split)

    def test_indexed_images_need_one_palette_before_the_image_data(self):
        palette = chunk(b"PLTE", b"\x00\x00\x00\xff\xff\xff")
        indexed = dict(color=3, depth=8, raw=b"\x00\x01")
        self.valid(png(before=[palette], **indexed))
        self.invalid(png(**indexed))                              # no palette at all
        self.invalid(png(before=[palette, palette], **indexed))   # two palettes
        self.invalid(png(after=[palette], **indexed))             # palette after the image data
        self.invalid(png(before=[chunk(b"PLTE", b"\x00\x00")], **indexed))        # not a multiple of 3
        self.invalid(png(before=[chunk(b"PLTE", b"")], **indexed))                # empty palette
        self.invalid(png(before=[chunk(b"PLTE", b"\x00" * 771)], **indexed))      # more than 256 entries


class JpegContentTests(unittest.TestCase):
    def test_a_frame_and_a_scan_that_ends_with_eoi_are_accepted(self):
        self.assertTrue(assignments.jpeg_content(jpeg()))
        self.assertTrue(assignments.jpeg_content(jpeg(entropy=b"\x12\x34\x56")))

    def test_every_start_of_frame_marker_variant_counts_as_a_frame(self):
        for marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xCF):
            with self.subTest(marker=hex(marker)):
                data = jpeg().replace(b"\xff\xc0", bytes([0xFF, marker]), 1)
                self.assertTrue(assignments.jpeg_content(data))

    def test_missing_frame_scan_or_end_marker_is_rejected(self):
        self.assertFalse(assignments.jpeg_content(jpeg(frame=False)))
        self.assertFalse(assignments.jpeg_content(jpeg(scan=False)))
        self.assertFalse(assignments.jpeg_content(jpeg(end=b"\xff\xd8")))
        self.assertFalse(assignments.jpeg_content(jpeg(end=b"")))

    def test_zero_width_or_height_is_rejected(self):
        self.assertFalse(assignments.jpeg_content(jpeg(width=0)))
        self.assertFalse(assignments.jpeg_content(jpeg(height=0)))

    def test_segment_lengths_must_fit_inside_the_file(self):
        data = jpeg()
        self.assertFalse(assignments.jpeg_content(data[:6]))                        # frame cut short
        self.assertFalse(assignments.jpeg_content(b"\xff\xd8\xff\xe0\x00\x01" + data[2:]))   # length below 2
        self.assertFalse(assignments.jpeg_content(b"\xff\xd8\xff\xe0\xff\xff" + data[2:]))   # beyond the file

    def test_fill_bytes_and_application_segments_before_the_frame_are_skipped(self):
        data = b"\xff\xd8\xff\xff\xe0\x00\x04ab" + jpeg()[2:]
        self.assertTrue(assignments.jpeg_content(data))

    def test_scan_must_leave_room_for_image_data(self):
        short = jpeg(entropy=b"")
        self.assertFalse(assignments.jpeg_content(short))


class IdentifierTests(unittest.TestCase):
    def test_canonical_form_is_lower_case_with_hyphens(self):
        self.assertEqual(assignments.identifier("AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA"),
                         "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        self.assertEqual(assignments.identifier(ASSIGNMENT_ID), ASSIGNMENT_ID)

    def test_anything_but_a_hyphenated_uuid_is_rejected(self):
        for value in ("", "1", "../../etc/passwd", ASSIGNMENT_ID + "\n", " " + ASSIGNMENT_ID,
                      ASSIGNMENT_ID.replace("-", ""), "{" + ASSIGNMENT_ID + "}",
                      "urn:uuid:" + ASSIGNMENT_ID, ASSIGNMENT_ID + "0", "g" + ASSIGNMENT_ID[1:],
                      ASSIGNMENT_ID[:-1], "%00"):
            with self.subTest(value=value):
                with self.assertRaises(assignments.AssignmentError) as caught:
                    assignments.identifier(value)
                self.assertEqual(caught.exception.status, 400)


def multipart(*parts, boundary="tb"):
    """parts: (name, filename or None, content bytes, extra header lines)."""
    body = b""
    for name, filename, content, extra in parts:
        disposition = f'form-data; name="{name}"' + (f'; filename="{filename}"' if filename is not None else "")
        body += (f"--{boundary}\r\nContent-Disposition: {disposition}\r\n").encode()
        body += b"".join(line.encode() + b"\r\n" for line in extra) + b"\r\n" + content + b"\r\n"
    return body + f"--{boundary}--\r\n".encode()


def upload_parts(*, student=STUDENT_ID, title="Practice sheet", instructions=None,
                 filename="work.pdf", content=None):
    parts = [("studentId", None, student.encode(), ()), ("title", None, title.encode(), ())]
    if instructions is not None:
        parts.append(("instructions", None, instructions.encode(), ()))
    parts.append(("file", filename, pdf() if content is None else content, ()))
    return parts


def upload_request(body, *, content_type="multipart/form-data; boundary=tb", length=None, extra=()):
    headers = HTTPMessage()
    if content_type is not None:
        headers["Content-Type"] = content_type
    for value in ([str(len(body) if length is None else length)] if length != "" else []):
        headers["Content-Length"] = value
    for name, value in extra:
        headers[name] = value
    return SimpleNamespace(headers=headers, rfile=io.BytesIO(body))


class ReadUploadTests(unittest.TestCase):
    def read(self, body=None, **options):
        body = multipart(*upload_parts()) if body is None else body
        request = upload_request(body, **options)
        return assignments.read_upload(request), request

    def failure(self, status, body=None, **options):
        request = upload_request(multipart(*upload_parts()) if body is None else body, **options)
        with self.assertRaises(assignments.AssignmentError) as caught:
            assignments.read_upload(request)
        self.assertEqual(caught.exception.status, status, caught.exception.payload)
        return caught.exception, request

    def test_a_complete_upload_returns_normalised_values(self):
        (student, title, instructions, name, media, data), _ = self.read(
            multipart(*upload_parts(student=STUDENT_ID.upper(), title="  Fractions  ", instructions="Pages 3-4")))
        self.assertEqual((student, title, instructions, name, media),
                         (STUDENT_ID, "Fractions", "Pages 3-4", "work.pdf", "application/pdf"))
        self.assertEqual(data, pdf())

    def test_instructions_are_optional(self):
        (_, _, instructions, *_), _ = self.read()
        self.assertEqual(instructions, "")

    def test_non_multipart_requests_are_unsupported_media(self):
        for content_type in ("application/json", "text/plain", "multipart/mixed; boundary=tb", None):
            with self.subTest(content_type=content_type):
                error, _ = self.failure(415, content_type=content_type)
                self.assertEqual(error.payload["code"], "unsupported_media")

    def test_the_boundary_must_be_present_and_use_allowed_characters(self):
        self.failure(400, content_type="multipart/form-data")
        self.failure(400, multipart(*upload_parts(), boundary="a#b"), content_type='multipart/form-data; boundary="a#b"')
        self.failure(400, multipart(*upload_parts(), boundary="a" * 71), content_type='multipart/form-data; boundary=' + "a" * 71)
        self.read(multipart(*upload_parts(), boundary="a" * 70), content_type="multipart/form-data; boundary=" + "a" * 70)

    def test_exactly_one_numeric_content_length_is_required(self):
        body = multipart(*upload_parts())
        self.failure(400, body, length="")                                  # missing
        self.failure(400, body, length="12abc")
        self.failure(400, body, length="-5")
        self.failure(400, body, length="1" * 21)
        doubled = upload_request(body)
        doubled.headers["Content-Length"] = str(len(body))
        with self.assertRaises(assignments.AssignmentError) as caught:
            assignments.read_upload(doubled)
        self.assertEqual(caught.exception.status, 400)
        self.failure(400, body, extra=[("Transfer-Encoding", "chunked")])

    def test_a_request_one_byte_over_the_limit_is_refused_without_reading_the_body(self):
        error, request = self.failure(413, length=str(assignments.MAX_REQUEST + 1))
        self.assertEqual(error.payload["code"], "too_large")
        self.assertEqual(request.rfile.tell(), 0)

    def test_a_request_exactly_at_the_request_limit_is_read(self):
        request = upload_request(multipart(*upload_parts()), length=str(assignments.MAX_REQUEST))
        with self.assertRaises(assignments.AssignmentError) as caught:
            assignments.read_upload(request)
        self.assertEqual((caught.exception.status, caught.exception.payload["message"]), (400, "Incomplete upload."))

    def test_a_body_shorter_than_declared_is_incomplete(self):
        error, _ = self.failure(400, length=str(len(multipart(*upload_parts())) + 10))
        self.assertEqual(error.payload["message"], "Incomplete upload.")

    def test_file_size_limit_is_inclusive(self):
        filler = b"\n" + b"x" * (assignments.MAX_FILE - len(pdf(trailer=b"startxref\n9\n%%EOF")) - 1)
        exact = pdf(trailer=b"") .replace(b"endobj\n", b"endobj\n" + filler) + b"startxref\n9\n%%EOF"
        self.assertEqual(len(exact), assignments.MAX_FILE)
        (_, _, _, _, media, data), _ = self.read(multipart(*upload_parts(content=exact)))
        self.assertEqual((media, len(data)), ("application/pdf", assignments.MAX_FILE))
        too_big = exact + b"\n"
        error, _ = self.failure(413, multipart(*upload_parts(content=too_big)))
        self.assertEqual(error.payload["code"], "too_large")

    def test_text_field_limits_are_inclusive(self):
        self.read(multipart(*upload_parts(title="t" * 120, instructions="i" * 2000)))
        for title, instructions in (("t" * 121, ""), ("   ", ""), ("", ""), ("ok", "i" * 2001)):
            with self.subTest(title=len(title), instructions=len(instructions)):
                self.failure(400, multipart(*upload_parts(title=title, instructions=instructions)))

    def test_title_length_counts_characters_not_bytes(self):
        self.read(multipart(*upload_parts(title="ğ" * 120)))
        self.failure(400, multipart(*upload_parts(title="ğ" * 121)))

    def test_text_fields_must_be_utf8(self):
        parts = upload_parts()
        parts[1] = ("title", None, b"\xff\xfe\xfa", ())
        error, _ = self.failure(400, multipart(*parts))
        self.assertEqual(error.payload["message"], "Text fields must use UTF-8.")

    def test_student_must_be_a_uuid(self):
        self.failure(400, multipart(*upload_parts(student="../../x")))
        self.failure(400, multipart(*upload_parts(student="")))

    def test_required_fields_and_file_name(self):
        for omitted in ("studentId", "title", "file"):
            with self.subTest(omitted=omitted):
                parts = [part for part in upload_parts() if part[0] != omitted]
                error, _ = self.failure(400, multipart(*parts))
                self.assertEqual(error.payload["message"], "Student, title and file are required.")
        self.failure(400, multipart(*upload_parts(content=b"")))
        no_name = upload_parts()
        no_name[-1] = ("file", "", pdf(), ())
        self.failure(400, multipart(*no_name))

    def test_unexpected_duplicate_or_encoded_fields_are_rejected(self):
        extra = upload_parts() + [("role", None, b"teacher", ())]
        self.failure(400, multipart(*extra))
        twice = upload_parts() + [("title", None, b"again", ())]
        self.failure(400, multipart(*twice))
        encoded = upload_parts()
        encoded[1] = ("title", None, b"WGVz", ("Content-Transfer-Encoding: base64",))
        self.failure(400, multipart(*encoded))
        self.failure(400, b"this is not a multipart body at all")

    def test_stored_name_comes_from_the_content_type_found_not_from_the_upload_name(self):
        cases = [("../../etc/passwd.pdf", pdf(), "passwd.pdf"),
                 ("evil.exe", png(), "evil.png"),
                 ("photo", jpeg(), "photo.jpg"),
                 ("a b&c;d.tar.gz", pdf(), "a_b_c_d_tar.pdf"),
                 ("???.pdf", pdf(), "assignment.pdf"),
                 ("__-name-__.png", png(), "name.png"),
                 ("x" * 200 + ".pdf", pdf(), "x" * 90 + ".pdf")]
        for upload_name, content, expected in cases:
            with self.subTest(upload_name=upload_name):
                (_, _, _, name, media, _), _ = self.read(multipart(*upload_parts(filename=upload_name, content=content)))
                self.assertEqual(name, expected)

    def test_declared_file_type_is_ignored_and_invalid_content_is_rejected(self):
        body = multipart(("studentId", None, STUDENT_ID.encode(), ()), ("title", None, b"Sheet", ()),
                         ("file", "sheet.pdf", b"MZ not a pdf", ("Content-Type: application/pdf",)))
        error, _ = self.failure(415, body)
        self.assertEqual(error.payload["code"], "unsupported_media")


class ListingDatabase(ScriptedDatabase):
    """ScriptedDatabase whose cursors also answer fetchall with no rows."""

    def _execute(self, sql, params=()):
        cursor = super()._execute(sql, params)
        cursor.fetchall.return_value = []
        return cursor


class BlobFile(io.BytesIO):
    """The object sqlite3.Connection.blobopen returns: sized, readable and a context manager."""

    def __len__(self):
        return len(self.getvalue())


class AssignmentAuthorizationTests(unittest.TestCase):
    """Who may create, list, read and download. The handler is driven without a socket or a database file."""

    def handler(self, user, *, path="/api/v1/assignments", body=b"", content_type=None, answers=None,
                headers=None):
        handler = make_handler(raw=body, path=path)
        message = HTTPMessage()
        message["Authorization"] = "Bearer synthetic-session-token"
        message["Content-Length"] = str(len(body))
        if content_type:
            message["Content-Type"] = content_type
        for name, value in (headers or {}).items():
            message[name] = value
        handler.headers = message
        database = ListingDatabase(answers, user=user)
        patches = (patch.object(server, "connect_database", return_value=database.connection),
                   patch.object(type(handler), "assignment_database", staticmethod(lambda: database.connection)))
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        return handler, database

    def create(self, user, *, answers=None, parts=None):
        body = multipart(*(parts or upload_parts()))
        base = {"FROM users WHERE id = ? AND role = 'student'": {"1": 1},
                "FROM sqlite_master": {"1": 1},
                "FROM relationships WHERE teacher_id": {"1": 1},
                "FROM assignments WHERE id = ?": {"id": ASSIGNMENT_ID, "title": "Practice sheet"}}
        base.update(answers or {})
        handler, database = self.handler(user, body=body, content_type="multipart/form-data; boundary=tb",
                                         answers=base)
        handler.create_assignment()
        return handler, database

    def test_unauthenticated_create_is_refused_and_touches_nothing(self):
        handler, database = self.create(None)
        self.assertEqual(sent(handler, 401)["code"], "unauthorized")
        self.assertEqual(database.domain_statements, [])

    def test_a_student_cannot_create_and_the_upload_is_not_read(self):
        handler, database = self.create(STUDENT)
        self.assertEqual(sent(handler, 403)["code"], "forbidden")
        self.assertEqual(handler.rfile.tell(), 0)
        self.assertEqual(database.domain_statements, [])

    def test_an_invalid_upload_writes_nothing(self):
        for parts in (upload_parts(content=b"MZ"), upload_parts(title="")):
            with self.subTest(title=parts[1][2]):
                handler, database = self.create(TEACHER, parts=parts)
                self.assertIn(sent(handler, handler.send_response.call_args.args[0])["code"],
                              {"invalid_input", "unsupported_media"})
                self.assertEqual(database.domain_statements, [])

    def test_the_recipient_must_exist_as_a_student(self):
        handler, database = self.create(TEACHER, answers={"FROM users WHERE id = ? AND role = 'student'": None})
        self.assertEqual(sent(handler, 404)["code"], "not_found")
        self.assertEqual(database.ran("INSERT INTO assignments"), [])

    def test_missing_connection_table_is_a_service_error_not_a_success(self):
        handler, database = self.create(TEACHER, answers={"FROM sqlite_master": None})
        self.assertEqual(sent(handler, 503)["code"], "unavailable")
        self.assertEqual(database.ran("INSERT INTO assignments"), [])

    def test_an_unconnected_student_cannot_receive_an_assignment(self):
        handler, database = self.create(TEACHER, answers={"FROM relationships WHERE teacher_id": None})
        self.assertEqual(sent(handler, 403)["code"], "forbidden")
        self.assertEqual(database.ran("INSERT INTO assignments"), [])

    def test_the_teacher_comes_from_the_session_and_the_connection_is_checked_for_that_pair(self):
        handler, database = self.create(TEACHER)
        self.assertEqual(sent(handler, 201)["id"], ASSIGNMENT_ID)
        (_, lookup), = database.ran("FROM relationships WHERE teacher_id")
        self.assertEqual(lookup, (TEACHER["id"], STUDENT_ID))
        (_, params), = database.ran("INSERT INTO assignments")
        self.assertEqual(params[1:3], (TEACHER["id"], STUDENT_ID))
        self.assertEqual(params[3:6], ("Practice sheet", "", "work.pdf"))
        self.assertEqual((params[6], params[7]), ("application/pdf", pdf()))

    def read(self, user, path, answers=None, blob=None):
        handler, database = self.handler(user, path=path, answers=answers)
        if blob is not None:
            database.connection.blobopen.return_value = BlobFile(blob)
        handler.read_assignments(path.split("?")[0])
        return handler, database

    def stored(self, **change):
        row = {"rowid": 7, "owner": TEACHER["id"], "id": ASSIGNMENT_ID, "teacherId": TEACHER["id"],
               "studentId": STUDENT_ID, "title": "Practice sheet", "instructions": "",
               "fileName": "work.pdf", "mediaType": "application/pdf", "sizeBytes": 10}
        row.update(change)
        return {"FROM assignments WHERE id = ?": row}

    def test_unauthenticated_reads_are_refused_before_any_lookup(self):
        for path in ("/api/v1/assignments", "/api/v1/assignments/" + ASSIGNMENT_ID,
                     "/api/v1/assignments/" + ASSIGNMENT_ID + "/file"):
            with self.subTest(path=path):
                handler, database = self.read(None, path)
                self.assertEqual(sent(handler, 401)["code"], "unauthorized")
                self.assertEqual(database.domain_statements, [])

    def test_lists_are_scoped_to_the_account_by_role(self):
        for user, column in ((TEACHER, "teacher_id"), (STUDENT, "student_id")):
            with self.subTest(role=user["role"]):
                handler, database = self.read(user, "/api/v1/assignments")
                self.assertEqual(sent(handler, 200), {"items": []})
                (sql, params), = database.domain_statements
                self.assertIn(f"WHERE {column} = ?", sql)
                self.assertIn("LIMIT 200", sql)
                self.assertEqual(params, (user["id"],))

    def test_detail_requires_a_valid_identifier_and_an_existing_assignment(self):
        handler, database = self.read(TEACHER, "/api/v1/assignments/not-a-uuid")
        self.assertEqual(sent(handler, 400)["code"], "invalid_input")
        self.assertEqual(database.domain_statements, [])
        handler, _ = self.read(TEACHER, "/api/v1/assignments/" + ASSIGNMENT_ID, answers={})
        self.assertEqual(sent(handler, 404)["code"], "not_found")

    def test_only_the_creating_teacher_and_the_recipient_student_may_read_the_detail(self):
        path = "/api/v1/assignments/" + ASSIGNMENT_ID
        allowed = ((TEACHER, self.stored(owner=TEACHER["id"])), (STUDENT, self.stored(owner=STUDENT_ID)))
        for user, answers in allowed:
            with self.subTest(allowed=user["role"]):
                handler, _ = self.read(user, path, answers)
                detail = sent(handler, 200)
                self.assertEqual(detail["id"], ASSIGNMENT_ID)
                self.assertNotIn("rowid", detail)
                self.assertNotIn("owner", detail)
        denied = ((OTHER_TEACHER, self.stored(owner=TEACHER["id"])), (OTHER_STUDENT, self.stored(owner=STUDENT_ID)))
        for user, answers in denied:
            with self.subTest(denied=user["role"]):
                handler, _ = self.read(user, path, answers)
                self.assertEqual(sent(handler, 403)["code"], "forbidden")

    def test_the_owner_column_follows_the_role_of_the_caller(self):
        handler, database = self.read(OTHER_STUDENT, "/api/v1/assignments/" + ASSIGNMENT_ID, self.stored())
        (sql, params), = database.domain_statements
        self.assertIn("student_id AS owner", sql)
        self.assertEqual(params, (ASSIGNMENT_ID,))
        handler, database = self.read(OTHER_TEACHER, "/api/v1/assignments/" + ASSIGNMENT_ID, self.stored())
        self.assertIn("teacher_id AS owner", database.domain_statements[0][0])

    def test_a_third_account_gets_no_file_bytes(self):
        content = b"%PDF-private"
        handler, database = self.read(OTHER_STUDENT, "/api/v1/assignments/" + ASSIGNMENT_ID + "/file",
                                      self.stored(owner=STUDENT_ID), blob=content)
        self.assertEqual(sent(handler, 403)["code"], "forbidden")
        database.connection.blobopen.assert_not_called()
        self.assertEqual(handler.wfile.getvalue().count(content), 0)

    def test_the_recipient_downloads_the_exact_bytes_as_an_attachment(self):
        content = pdf()
        handler, database = self.read(STUDENT, "/api/v1/assignments/" + ASSIGNMENT_ID + "/file",
                                      self.stored(owner=STUDENT_ID, sizeBytes=len(content)), blob=content)
        handler.send_response.assert_called_once_with(200)
        sent_headers = {call.args[0]: call.args[1] for call in handler.send_header.call_args_list}
        self.assertEqual(sent_headers, {
            "Content-Type": "application/pdf", "Content-Length": str(len(content)),
            "Content-Disposition": 'attachment; filename="work.pdf"',
            "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
        self.assertEqual(handler.wfile.getvalue(), content)
        database.connection.blobopen.assert_called_once_with("assignments", "content", 7, readonly=True)

    def test_unknown_sub_paths_are_not_found(self):
        for suffix in ("/other", "/file/more", "/files"):
            with self.subTest(suffix=suffix):
                handler, database = self.read(TEACHER, "/api/v1/assignments/" + ASSIGNMENT_ID + suffix, self.stored())
                self.assertEqual(sent(handler, 404)["code"], "not_found")
                database.connection.blobopen.assert_not_called()


class AssignmentRoutingTests(unittest.TestCase):
    """The mixin handles only its own paths and hands every other request to the main handler."""

    def test_assignment_paths_are_routed_and_look_alike_paths_are_not(self):
        base = server.AssignmentTutorBridgeHandler.__bases__[1]
        for path, routed in (("/api/v1/assignments", True), ("/api/v1/assignments/", True),
                             ("/api/v1/assignments/" + ASSIGNMENT_ID + "/file?x=1", True),
                             ("/api/v1/assignmentsx", False), ("/api/v1/assignment", False),
                             ("/api/v1/users/me", False), ("/", False)):
            with self.subTest(path=path):
                handler = make_handler(path=path)
                with patch.object(type(handler), "read_assignments") as reader, \
                        patch.object(base, "do_GET") as fallback:
                    handler.do_GET()
                self.assertEqual((reader.called, fallback.called), (routed, not routed))

    def test_only_the_exact_assignment_route_accepts_uploads(self):
        base = server.AssignmentTutorBridgeHandler.__bases__[1]
        for path, routed in (("/api/v1/assignments", True), ("/api/v1/assignments?x=1", True),
                             ("/api/v1/assignments/" + ASSIGNMENT_ID, False), ("/api/v1/invitations", False)):
            with self.subTest(path=path):
                handler = make_handler(path=path)
                with patch.object(type(handler), "create_assignment") as creator, \
                        patch.object(base, "do_POST") as fallback:
                    handler.do_POST()
                self.assertEqual((creator.called, fallback.called), (routed, not routed))

    def test_workspace_assets_are_served_from_the_workspace_folder(self):
        handler = make_handler()
        for asset in ("/workspace.html", "/workspace.js", "/workspace.css"):
            with self.subTest(asset=asset):
                self.assertEqual(handler.translate_path(asset + "?v=1"),
                                 str(server.AssignmentTutorBridgeHandler.workspace_root / asset[1:]))
        with patch.object(server.AssignmentTutorBridgeHandler.__bases__[1], "translate_path",
                          return_value="elsewhere") as fallback:
            self.assertEqual(handler.translate_path("/login.html"), "elsewhere")
        fallback.assert_called_once_with("/login.html")


if __name__ == "__main__":
    unittest.main()
