"""Authenticated assignment storage and HTTP endpoints."""

import re
import shutil
import sqlite3
import uuid
import zlib
from contextlib import closing
from email import policy
from email.message import Message
from email.parser import BytesParser

MAX_FILE = 10 * 1024 * 1024
MAX_REQUEST = MAX_FILE + 64 * 1024
ROUTE = "/api/v1/assignments"

SCHEMA = """
CREATE TABLE IF NOT EXISTS assignments (
    id TEXT NOT NULL UNIQUE,
    teacher_id TEXT NOT NULL REFERENCES users(id),
    student_id TEXT NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    instructions TEXT NOT NULL,
    file_name TEXT NOT NULL,
    media_type TEXT NOT NULL,
    content BLOB NOT NULL CHECK(length(content) BETWEEN 1 AND 10485760)
);
CREATE INDEX IF NOT EXISTS assignments_teacher ON assignments(teacher_id);
CREATE INDEX IF NOT EXISTS assignments_student ON assignments(student_id);
"""

METADATA = """
id, teacher_id AS teacherId, student_id AS studentId, title, instructions,
file_name AS fileName, media_type AS mediaType, length(content) AS sizeBytes
"""


class AssignmentError(Exception):
    def __init__(self, status, code, message):
        self.status = status
        self.payload = {"code": code, "message": message}


def invalid(message):
    return AssignmentError(400, "invalid_input", message)


def identifier(value):
    if not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", value):
        raise invalid("Enter a valid identifier.")
    return str(uuid.UUID(value))


def png_content(data):
    offset = 8
    first = True
    image_data = False
    while offset + 12 <= len(data):
        size = int.from_bytes(data[offset:offset + 4], "big")
        end = offset + 8 + size
        if end + 4 > len(data):
            return False
        kind = data[offset + 4:offset + 8]
        crc = int.from_bytes(data[end:end + 4], "big")
        if zlib.crc32(memoryview(data)[offset + 4:end]) != crc:
            return False
        if first and (kind != b"IHDR" or size != 13
                      or not int.from_bytes(data[offset + 8:offset + 12], "big")
                      or not int.from_bytes(data[offset + 12:offset + 16], "big")):
            return False
        first = False
        if kind == b"IDAT" and size:
            image_data = True
        if kind == b"IEND":
            return size == 0 and image_data and end + 4 == len(data)
        offset = end + 4
    return False


def jpeg_content(data):
    offset = 2
    frame = False
    while offset + 4 <= len(data) and data[offset] == 255:
        marker = data[offset + 1]
        if marker == 255:
            offset += 1
            continue
        length = int.from_bytes(data[offset + 2:offset + 4], "big")
        end = offset + 2 + length
        if length < 2 or end >= len(data):
            return False
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                      0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            frame = length >= 8 and bool(int.from_bytes(data[offset + 5:offset + 7], "big")) and bool(
                int.from_bytes(data[offset + 7:offset + 9], "big")
            )
        if marker == 0xDA:
            return frame and length >= 6 and end < len(data) - 2 and data.endswith(b"\xff\xd9")
        offset = end
    return False


def file_format(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n") and png_content(data):
        return "image/png", ".png"
    if data.startswith(b"\xff\xd8") and jpeg_content(data):
        return "image/jpeg", ".jpg"
    if (re.match(rb"%PDF-(?:1\.[0-7]|2\.0)[\r\n]", data)
            and re.search(rb"startxref\s+\d+\s+%%EOF\s*\Z", data[-1024:])):
        return "application/pdf", ".pdf"
    raise AssignmentError(415, "unsupported_media", "Choose a valid PDF, JPEG or PNG file.")


def read_upload(handler):
    header = Message()
    header["Content-Type"] = handler.headers.get("Content-Type", "")
    if header.get_content_type() != "multipart/form-data":
        raise AssignmentError(415, "unsupported_media", "Send the assignment as multipart/form-data.")
    boundary = header.get_boundary()
    if not boundary or not re.fullmatch(r"[A-Za-z0-9'()+_,./:=? -]{1,70}", boundary) or boundary.endswith(" "):
        raise invalid("Missing or invalid multipart boundary.")
    sizes = handler.headers.get_all("Content-Length", [])
    if handler.headers.get("Transfer-Encoding") or len(sizes) != 1 or not re.fullmatch(r"[0-9]{1,20}", sizes[0]):
        raise invalid("A valid Content-Length is required.")
    length = int(sizes[0])
    if length > MAX_REQUEST:
        raise AssignmentError(413, "too_large", "Files must be at most 10 MiB.")
    body = handler.rfile.read(length)
    if len(body) != length:
        raise invalid("Incomplete upload.")
    message = BytesParser(policy=policy.default).parsebytes(
        f'Content-Type: multipart/form-data; boundary="{boundary}"\r\n\r\n'.encode("ascii") + body
    )
    fields = {}
    if message.defects or not message.is_multipart():
        raise invalid("Invalid multipart upload.")
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if (name not in {"studentId", "title", "instructions", "file"} or name in fields
                or part.get_content_disposition() != "form-data" or part.is_multipart()
                or part.defects or part.get("Content-Transfer-Encoding")):
            raise invalid("Unexpected or duplicate upload field.")
        fields[name] = (part.get_payload(decode=True), part.get_filename())
    if not {"studentId", "title", "file"} <= fields.keys():
        raise invalid("Student, title and file are required.")
    data, filename = fields["file"]
    if not data or not filename:
        raise invalid("Choose an assignment file.")
    if len(data) > MAX_FILE:
        raise AssignmentError(413, "too_large", "Files must be at most 10 MiB.")
    try:
        student = identifier(fields["studentId"][0].decode("utf-8"))
        title = fields["title"][0].decode("utf-8").strip()
        instructions = fields.get("instructions", (b"", None))[0].decode("utf-8")
    except UnicodeDecodeError:
        raise invalid("Text fields must use UTF-8.") from None
    if not 1 <= len(title) <= 120 or len(instructions) > 2000:
        raise invalid("Use a title of 1–120 characters and instructions of at most 2000 characters.")
    media, suffix = file_format(data)
    leaf = filename.replace("\\", "/").rsplit("/", 1)[-1]
    stem = re.sub(r"[^a-zA-Z0-9_-]", "_", leaf.rsplit(".", 1)[0]).strip("_-")[:90]
    return student, title, instructions, (stem or "assignment") + suffix, media, data


class AssignmentEndpoints:
    def create_assignment(self):
        teacher = self.session_user()
        if teacher is None:
            return
        if teacher["role"] != "teacher":
            self.send_json(403, {"code": "forbidden", "message": "Teacher access is required."})
            return
        try:
            student, title, instructions, filename, media, data = read_upload(self)
            with closing(self.assignment_database()) as database, database:
                database.execute("BEGIN IMMEDIATE")
                if not database.execute("SELECT 1 FROM users WHERE id = ? AND role = 'student'", (student,)).fetchone():
                    raise AssignmentError(404, "not_found", "Student not found.")
                if not database.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'relationships'").fetchone():
                    raise AssignmentError(503, "unavailable", "Student connections are not available yet.")
                if not database.execute(
                    "SELECT 1 FROM relationships WHERE teacher_id = ? AND student_id = ?", (teacher["id"], student)
                ).fetchone():
                    raise AssignmentError(403, "forbidden", "You can only assign homework to a connected student.")
                assignment = str(uuid.uuid4())
                database.execute(
                    "INSERT INTO assignments (id, teacher_id, student_id, title, instructions, file_name, media_type, content) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (assignment, teacher["id"], student, title, instructions, filename, media, data),
                )
                row = database.execute(f"SELECT {METADATA} FROM assignments WHERE id = ?", (assignment,)).fetchone()
        except AssignmentError as error:
            self.send_json(error.status, error.payload)
            return
        self.send_json(201, dict(row))

    def read_assignments(self, path):
        user = self.session_user()
        if user is None:
            return
        owner = "teacher_id" if user["role"] == "teacher" else "student_id"
        try:
            with closing(self.assignment_database()) as database:
                if path == ROUTE:
                    rows = database.execute(
                        f"SELECT {METADATA} FROM assignments WHERE {owner} = ? ORDER BY rowid DESC LIMIT 200",
                        (user["id"],),
                    ).fetchall()
                    self.send_json(200, {"items": [dict(row) for row in rows]})
                    return
                parts = path[len(ROUTE) + 1:].split("/")
                if len(parts) > 1 and parts[1:] != ["file"]:
                    raise AssignmentError(404, "not_found", "Endpoint not found.")
                assignment = identifier(parts[0])
                row = database.execute(
                    f"SELECT rowid, {owner} AS owner, {METADATA} FROM assignments WHERE id = ?", (assignment,)
                ).fetchone()
                if row is None:
                    raise AssignmentError(404, "not_found", "Assignment not found.")
                if row["owner"] != user["id"]:
                    raise AssignmentError(403, "forbidden", "You do not have access to this assignment.")
                if len(parts) == 1:
                    self.send_json(200, {key: row[key] for key in row.keys() if key not in {"rowid", "owner"}})
                    return
                with database.blobopen("assignments", "content", row["rowid"], readonly=True) as file:
                    self.send_response(200)
                    self.send_header("Content-Type", row["mediaType"])
                    self.send_header("Content-Length", str(len(file)))
                    self.send_header("Content-Disposition", f'attachment; filename="{row["fileName"]}"')
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("X-Content-Type-Options", "nosniff")
                    self.end_headers()
                    shutil.copyfileobj(file, self.wfile)
        except AssignmentError as error:
            self.send_json(error.status, error.payload)
