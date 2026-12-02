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
from urllib.parse import urlparse

MAX_FILE = 10 * 1024 * 1024
MAX_REQUEST = MAX_FILE + 64 * 1024
MAX_PNG_SCANLINES = 32 * 1024 * 1024
ROUTE = "/api/v1/assignments"
WORKSPACE_ASSETS = frozenset({"/workspace.html", "/workspace.js", "/workspace.css"})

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


def png_rows(header):
    width = int.from_bytes(header[:4], "big")
    height = int.from_bytes(header[4:8], "big")
    depth, color, compression, filtering, interlace = header[8:]
    formats = {0: (1, {1, 2, 4, 8, 16}), 2: (3, {8, 16}), 3: (1, {1, 2, 4, 8}),
               4: (2, {8, 16}), 6: (4, {8, 16})}
    channels, depths = formats.get(color, (0, set()))
    if not width or not height or depth not in depths or compression or filtering or interlace not in {0, 1}:
        return []
    passes = ((0, 0, 1, 1),) if interlace == 0 else (
        (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
        (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2),
    )
    rows = []
    for x, y, dx, dy in passes:
        columns = (width - x + dx - 1) // dx
        lines = (height - y + dy - 1) // dy
        if columns > 0 and lines > 0:
            rows.append((1 + (columns * channels * depth + 7) // 8, lines))
    return rows


def png_scanlines(compressed, rows):
    expected = sum(row_size * count for row_size, count in rows)
    if not 0 < expected <= MAX_PNG_SCANLINES:
        return False
    decoder = zlib.decompressobj()
    try:
        pixels = decoder.decompress(compressed, expected + 1)
    except zlib.error:
        return False
    if len(pixels) != expected or not decoder.eof or decoder.unused_data:
        return False
    offset = 0
    for row_size, count in rows:
        end = offset + row_size * count
        if any(pixels[i] > 4 for i in range(offset, end, row_size)):
            return False
        offset = end
    return True


def png_content(data):
    offset = 8
    rows = None
    palette = False
    indexed = False
    image_data = bytearray()
    idat_started = False
    idat_closed = False
    while offset + 12 <= len(data):
        size = int.from_bytes(data[offset:offset + 4], "big")
        end = offset + 8 + size
        if end + 4 > len(data):
            return False
        kind = data[offset + 4:offset + 8]
        crc = int.from_bytes(data[end:end + 4], "big")
        if zlib.crc32(memoryview(data)[offset + 4:end]) != crc:
            return False
        payload = memoryview(data)[offset + 8:end]
        if kind == b"IHDR":
            if offset != 8 or size != 13:
                return False
            rows = png_rows(payload)
            indexed = payload[9] == 3
            if not rows:
                return False
        elif rows is None:
            return False
        elif kind == b"PLTE":
            if palette or idat_started or not 0 < size <= 768 or size % 3:
                return False
            palette = True
        elif kind == b"IDAT":
            if idat_closed or (indexed and not palette):
                return False
            idat_started = True
            image_data.extend(payload)
        elif kind == b"IEND":
            return size == 0 and end + 4 == len(data) and png_scanlines(image_data, rows)
        elif not kind[0] & 32:
            return False
        elif idat_started:
            idat_closed = True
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
    def do_GET(self):
        path = urlparse(self.path).path
        if path == ROUTE or path.startswith(ROUTE + "/"):
            self.read_assignments(path)
        else:
            super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path == ROUTE:
            self.create_assignment()
        else:
            super().do_POST()

    def translate_path(self, path):
        asset = urlparse(path).path
        if asset in WORKSPACE_ASSETS:
            return str(self.workspace_root / asset[1:])
        return super().translate_path(path)

    def assignment_user(self):
        # Prefer the shared production guard once the invitation API is integrated.
        guard = getattr(self, "authenticated_user", None)
        return guard() if guard is not None else self.session_user()

    def create_assignment(self):
        teacher = self.assignment_user()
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
        user = self.assignment_user()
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
