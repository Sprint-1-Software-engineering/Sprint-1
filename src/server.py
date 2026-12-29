import hashlib
import hmac
import json
import mimetypes
import math
import os
import posixpath
import re
import secrets
import sqlite3
import threading
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

if __name__ == "__main__" and not __package__:
    from assignments import AssignmentEndpoints, SCHEMA
else:
    from src.assignments import AssignmentEndpoints, SCHEMA


ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "tutorbridge.db"
EMAIL_LOCAL_PATTERN = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+$")
EMAIL_DOMAIN_PATTERN = re.compile(r"^[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
LOGIN_FAILURE_WINDOW = timedelta(minutes=15)
LOGIN_THROTTLE_DURATION = timedelta(minutes=15)
LOGIN_IDENTIFIER_FAILURE_LIMIT = 5


API_DATETIME = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:[.][0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)
BOOKING_STATUSES = frozenset({"pending", "approved", "rejected", "cancelled"})


def parse_availability_interval(data):
    """Validate the request and return aware UTC endpoints."""
    if not isinstance(data, dict) or data.keys() != {"startTime", "endTime"}:
        raise ValueError("Supply only startTime and endTime.")
    start = parse_api_datetime(data["startTime"], "startTime")
    end = parse_api_datetime(data["endTime"], "endTime")
    if end <= start:
        raise ValueError("endTime must be after startTime.")
    return start, end


def parse_api_datetime(value, field):
    if not isinstance(value, str) or not API_DATETIME.fullmatch(value):
        raise ValueError(f"{field} must be a date-time with a timezone.")
    try:
        return datetime.fromisoformat(value.upper().replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise ValueError(f"{field} is not a valid date-time.") from None


def parse_availability_filters(query):
    try:
        filters = parse_qs(query, keep_blank_values=True, strict_parsing=True, max_num_fields=3)
    except ValueError:
        raise ValueError("Invalid availability filters.") from None
    if (set(filters) - {"teacherId", "from", "to"}
            or any(len(values) != 1 for values in filters.values())
            or "teacherId" not in filters):
        raise ValueError("Supply one teacherId and optional from/to filters.")
    try:
        teacher_id = str(uuid.UUID(filters["teacherId"][0]))
    except ValueError:
        raise ValueError("teacherId must be a UUID.") from None
    start = parse_api_datetime(filters["from"][0], "from") if "from" in filters else None
    end = parse_api_datetime(filters["to"][0], "to") if "to" in filters else None
    if start is not None and end is not None and start >= end:
        raise ValueError("from must be earlier than to.")
    return teacher_id, start, end


def utc_storage(value):
    # Fixed fractional precision makes SQLite TEXT comparisons chronological.
    return value.isoformat(timespec="microseconds")


def connect_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with closing(connect_database()) as database, database:
        database.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('teacher', 'student')),
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS auth_tokens (
                token TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_auth_tokens_user
                ON auth_tokens(user_id);

            CREATE TABLE IF NOT EXISTS availability (
                id TEXT PRIMARY KEY,
                teacher_id TEXT NOT NULL REFERENCES users(id),
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL CHECK (end_time > start_time),
                deleted_at TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_availability_teacher_start
                ON availability(teacher_id, start_time) WHERE deleted_at IS NULL;

            CREATE TABLE IF NOT EXISTS bookings (
                id TEXT PRIMARY KEY,
                teacher_id TEXT NOT NULL REFERENCES users(id),
                student_id TEXT NOT NULL REFERENCES users(id),
                availability_id TEXT NOT NULL REFERENCES availability(id),
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL CHECK (end_time > start_time),
                status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled'))
            );

            CREATE INDEX IF NOT EXISTS idx_bookings_student_slot_status
                ON bookings(student_id, availability_id, status);
            CREATE UNIQUE INDEX IF NOT EXISTS idx_bookings_active_student_slot
                ON bookings(student_id, availability_id)
                WHERE status IN ('pending', 'approved');
            CREATE INDEX IF NOT EXISTS idx_bookings_teacher_status_interval
                ON bookings(teacher_id, status, start_time, end_time);
            CREATE INDEX IF NOT EXISTS idx_bookings_student_start
                ON bookings(student_id, start_time, id);

            CREATE TABLE IF NOT EXISTS teacher_subjects (
                teacher_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                PRIMARY KEY (teacher_id, name)
            );
            CREATE TABLE IF NOT EXISTS booking_details (
                booking_id TEXT PRIMARY KEY REFERENCES bookings(id) ON DELETE CASCADE,
                subject TEXT,
                student_note TEXT,
                rejection_reason TEXT,
                cancelled_by TEXT,
                cancelled_at TEXT
            );

            CREATE TABLE IF NOT EXISTS teacher_applications (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS invitations (
                id TEXT PRIMARY KEY,
                teacher_id TEXT NOT NULL REFERENCES users(id),
                student_email TEXT NOT NULL,
                code_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                consumed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS relationships (
                teacher_id TEXT NOT NULL REFERENCES users(id),
                student_id TEXT NOT NULL REFERENCES users(id),
                PRIMARY KEY (teacher_id, student_id)
            );
            """
        )
        database.executescript(SCHEMA)
        detail_cols = {row["name"] for row in database.execute("PRAGMA table_info(booking_details)")}
        if "cancelled_by" not in detail_cols:
            database.execute("ALTER TABLE booking_details ADD COLUMN cancelled_by TEXT")
        if "cancelled_at" not in detail_cols:
            database.execute("ALTER TABLE booking_details ADD COLUMN cancelled_at TEXT")


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("ascii"), 200_000
    )
    return f"pbkdf2_sha256${salt}${digest.hex()}"


def verify_password(password, stored_hash):
    try:
        algorithm, salt, expected = stored_hash.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("ascii"), 200_000
        )
        return hmac.compare_digest(actual.hex(), expected)
    except (TypeError, ValueError):
        return False


DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


def utc_now():
    return datetime.now(timezone.utc)


class LoginAttemptLimiter:
    def __init__(self, clock=utc_now):
        self._clock = clock
        self._lock = threading.Lock()
        self._pair_failures = {}
        self._pair_blocked_until = {}
        self._next_cleanup = clock() + timedelta(minutes=1)

    @staticmethod
    def _active_failures(failures, key, cutoff):
        active = [
            attempted_at
            for attempted_at in failures.get(key, ())
            if attempted_at > cutoff
        ]
        if active:
            failures[key] = active
        else:
            failures.pop(key, None)
        return active

    @staticmethod
    def _active_block(blocked_until, key, now):
        until = blocked_until.get(key)
        if until is not None and until <= now:
            blocked_until.pop(key, None)
            return None
        return until

    @staticmethod
    def _retry_after(until, now):
        return max(1, math.ceil((until - now).total_seconds()))

    def _cleanup(self, now):
        if now < self._next_cleanup:
            return

        cutoff = now - LOGIN_FAILURE_WINDOW
        for key in tuple(self._pair_failures):
            self._active_failures(self._pair_failures, key, cutoff)
        for key in tuple(self._pair_blocked_until):
            self._active_block(self._pair_blocked_until, key, now)
        self._next_cleanup = now + timedelta(minutes=1)

    def retry_after(self, identifier, ip_address):
        key = (identifier, ip_address)
        with self._lock:
            now = self._clock()
            self._cleanup(now)
            until = self._active_block(self._pair_blocked_until, key, now)
            return self._retry_after(until, now) if until is not None else None

    def record_failure(self, identifier, ip_address):
        key = (identifier, ip_address)
        with self._lock:
            now = self._clock()
            self._cleanup(now)
            until = self._active_block(self._pair_blocked_until, key, now)
            if until is not None:
                return self._retry_after(until, now)

            cutoff = now - LOGIN_FAILURE_WINDOW
            failures = self._active_failures(self._pair_failures, key, cutoff)
            failures.append(now)
            self._pair_failures[key] = failures
            if len(failures) >= LOGIN_IDENTIFIER_FAILURE_LIMIT:
                self._pair_blocked_until[key] = now + LOGIN_THROTTLE_DURATION
            return None

    def record_success(self, identifier, ip_address):
        key = (identifier, ip_address)
        with self._lock:
            self._pair_failures.pop(key, None)
            self._pair_blocked_until.pop(key, None)


LOGIN_ATTEMPT_LIMITER = LoginAttemptLimiter()


def normalize_email(value):
    if not isinstance(value, str):
        return None
    value = value.strip().lower()
    if not 3 <= len(value) <= 254 or value.count("@") != 1:
        return None
    local, domain = value.rsplit("@", 1)
    if (not 1 <= len(local) <= 64 or local.startswith(".")
            or local.endswith(".") or ".." in local
            or not EMAIL_LOCAL_PATTERN.fullmatch(local)
            or not EMAIL_DOMAIN_PATTERN.fullmatch(domain)):
        return None
    if any(len(label) > 63 or label.startswith("-") or label.endswith("-")
           for label in domain.split(".")):
        return None
    return value


def has_active_bookings(database, slot_id):
    return database.execute(
        "SELECT 1 FROM bookings WHERE availability_id = ? AND status IN ('pending', 'approved') LIMIT 1",
        (slot_id,),
    ).fetchone() is not None


def subjects_for(database, teacher_id):
    rows = database.execute(
        "SELECT name FROM teacher_subjects WHERE teacher_id = ? ORDER BY rowid", (teacher_id,)
    )
    return [row["name"] for row in rows]


BOOKING_SELECT = """
    SELECT b.*, d.subject, d.student_note, d.rejection_reason, d.cancelled_by, d.cancelled_at
    FROM bookings b LEFT JOIN booking_details d ON d.booking_id = b.id
"""


def booking_payload(booking):
    payload = {
        "id": booking["id"],
        "teacherId": booking["teacher_id"],
        "studentId": booking["student_id"],
        "availabilityId": booking["availability_id"],
        "startTime": booking["start_time"],
        "endTime": booking["end_time"],
        "status": booking["status"],
    }
    for field, key in (
        ("subject", "subject"),
        ("student_note", "studentNote"),
        ("rejection_reason", "rejectionReason"),
        ("cancelled_by", "cancelledBy"),
        ("cancelled_at", "cancelledAt"),
    ):
        if booking[field]:
            payload[key] = booking[field]
    return payload


def transition_booking_status(database, booking_id, actor, target_status, reason=""):
    database.execute("BEGIN IMMEDIATE")
    booking = database.execute(
        "SELECT * FROM bookings WHERE id = ?", (booking_id,)
    ).fetchone()
    if booking is None:
        return 404, {"code": "not_found", "message": "Booking not found."}
    if target_status == "cancelled":
        is_participant = (
            (actor["role"] == "teacher" and actor["id"] == booking["teacher_id"])
            or (actor["role"] == "student" and actor["id"] == booking["student_id"])
        )
        if not is_participant:
            return 403, {"code": "forbidden", "message": "Only booking participants can cancel this lesson."}
        if booking["status"] not in {"pending", "approved"} or booking["start_time"] <= utc_storage(utc_now()):
            return 409, {"code": "conflict", "message": "Only pending or approved lessons can be cancelled before they start."}
    else:
        if actor["role"] != "teacher" or booking["teacher_id"] != actor["id"]:
            return 403, {"code": "forbidden", "message": "Only the owning teacher can change this status."}
        if booking["status"] != "pending" or target_status not in {"approved", "rejected"}:
            return 409, {"code": "conflict", "message": "This booking cannot transition to that status."}

    if target_status == "approved":
        slot = database.execute(
            """
            SELECT teacher_id, start_time, end_time
            FROM availability
            WHERE id = ? AND teacher_id = ? AND deleted_at IS NULL
            """,
            (booking["availability_id"], booking["teacher_id"]),
        ).fetchone()
        if (
            slot is None
            or slot["start_time"] != booking["start_time"]
            or slot["end_time"] != booking["end_time"]
        ):
            return 409, {"code": "conflict", "message": "The requested slot is no longer available."}
        overlap = database.execute(
            """
            SELECT 1 FROM bookings
            WHERE teacher_id = ? AND status = 'approved' AND id != ?
              AND start_time < ? AND end_time > ?
            LIMIT 1
            """,
            (booking["teacher_id"], booking_id, booking["end_time"], booking["start_time"]),
        ).fetchone()
        if overlap is not None:
            return 409, {"code": "conflict", "message": "This approval overlaps another lesson."}

    database.execute("UPDATE bookings SET status = ? WHERE id = ?", (target_status, booking_id))
    if target_status == "rejected" and reason:
        database.execute(
            """INSERT INTO booking_details (booking_id, rejection_reason) VALUES (?, ?)
               ON CONFLICT(booking_id) DO UPDATE SET rejection_reason = excluded.rejection_reason""",
            (booking_id, reason),
        )
    elif target_status == "cancelled":
        database.execute(
            """INSERT INTO booking_details (booking_id, cancelled_by, cancelled_at) VALUES (?, ?, ?)
               ON CONFLICT(booking_id) DO UPDATE SET
                   cancelled_by = excluded.cancelled_by,
                   cancelled_at = excluded.cancelled_at""",
            (booking_id, actor["role"], utc_storage(utc_now())),
        )
    updated = database.execute(BOOKING_SELECT + " WHERE b.id = ?", (booking_id,)).fetchone()
    return 200, booking_payload(updated)


class TutorBridgeHandler(SimpleHTTPRequestHandler):
    ALLOWED_STATIC_PATHS = {
        "/",
        "/login.html",
        "/register.html",
        "/style.css",
        "/i18n.js",
        "/script.js",
        "/workspace.html",
        "/workspace.js",
        "/workspace.css",
        "/teacher_main_page.html",
        "/teacher_courses.html",
        "/teacher_schedule.html",
        "/teacher_students.html",
        "/teacher_announcements.html",
        "/teacher_materials.html",
        "/student_main_page.html",
        "/courses.html",
        "/schedule.html",
        "/announcements.html",
        "/documents.html",
    }

    def do_GET(self):
        parsed_url = urlparse(self.path)
        if parsed_url.path == "/api/v1/users/me":
            self.get_current_user()
            return
        if parsed_url.path == "/api/v1/bookings":
            self.list_bookings()
            return
        if parsed_url.path == "/api/v1/subjects":
            self.list_subjects(parsed_url.query)
            return
        if parsed_url.path == "/api/v1/availability":
            self.list_availability(parsed_url.query)
            return
        if parsed_url.path in ("/api/v1/teachers/me/students", "/api/v1/students/me/teachers"):
            self.list_connections("teacher" if parsed_url.path.endswith("/students") else "student")
            return
        self.serve_static(parsed_url.path)

    def do_HEAD(self):
        parsed_url = urlparse(self.path)
        self.serve_static(parsed_url.path, include_body=False)

    def serve_static(self, request_path, include_body=True):
        try:
            decoded_path = unquote(request_path)
        except (TypeError, UnicodeDecodeError):
            decoded_path = ""
        if ("\x00" in decoded_path or "\\" in decoded_path
                or decoded_path != posixpath.normpath(decoded_path)):
            if include_body:
                self.send_json(404, {"code": "not_found", "message": "Sayfa bulunamadı."})
            else:
                self.send_status_only(404)
            return
        if decoded_path not in self.ALLOWED_STATIC_PATHS:
            if include_body:
                self.send_json(404, {"code": "not_found", "message": "Sayfa bulunamadı."})
            else:
                self.send_status_only(404)
            return

        relative_path = "login.html" if decoded_path == "/" else decoded_path.lstrip("/")
        file_path = ROOT / relative_path
        if not file_path.is_file():
            if include_body:
                self.send_json(404, {"code": "not_found", "message": "Sayfa bulunamadı."})
            else:
                self.send_status_only(404)
            return

        content = file_path.read_bytes()
        content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        if content_type.startswith("text/"):
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if include_body:
            self.wfile.write(content)

    def send_status_only(self, status):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def send_json(self, status, payload, extra_headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def send_login_error(self, retry_after=None):
        if retry_after is None:
            self.send_json(
                401,
                {"code": "unauthorized", "message": "E-posta veya şifre hatalı."},
            )
        else:
            self.send_json(
                429,
                {
                    "code": "too_many_attempts",
                    "message": "Giriş denemeleri geçici olarak sınırlandı.",
                },
                {"Retry-After": str(retry_after)},
            )

    def do_OPTIONS(self):
        self.send_no_content()


    def send_no_content(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.end_headers()


    def authenticated_user(self, role=None):
        scheme, separator, token = self.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not separator or not token:
            self.send_json(401, {"code": "unauthorized", "message": "Giriş yapmanız gerekiyor."})
            return

        with closing(connect_database()) as database:
            user = database.execute(
                """
                SELECT users.id, users.name, users.email, users.role
                FROM auth_tokens
                JOIN users ON users.id = auth_tokens.user_id
                WHERE auth_tokens.token = ? AND auth_tokens.expires_at > ?
                """,
                (token, utc_now().isoformat()),
            ).fetchone()

        if user is None:
            self.send_json(401, {"code": "unauthorized", "message": "Oturum süreniz dolmuş. Yeniden giriş yapın."})
            return

        if role is not None and user["role"] != role:
            self.send_json(403, {"code": "forbidden", "message": "Bu işlem için yetkiniz yok."})
            return
        return user

    def get_current_user(self):
        user = self.authenticated_user()
        if user is None:
            return
        self.send_json(
            200,
            {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]},
        )

    def list_availability(self, query):
        user = self.session_user()
        if user is None:
            return
        try:
            teacher_id, start, end = parse_availability_filters(query)
        except ValueError as error:
            self.send_json(400, {"code": "invalid_input", "message": str(error)})
            return

        with closing(connect_database()) as database:
            teacher = database.execute(
                "SELECT id FROM users WHERE id = ? AND role = 'teacher'", (teacher_id,)
            ).fetchone()
            if teacher is None:
                self.send_json(404, {"code": "not_found", "message": "Teacher not found."})
                return

            if user["role"] == "teacher":
                if user["id"] != teacher_id:
                    self.send_json(403, {"code": "forbidden", "message": "You may only view your own availability."})
                    return
            else:
                relationships_exist = database.execute(
                    "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'relationships'"
                ).fetchone()
                if relationships_exist is None:
                    self.send_json(503, {
                        "code": "dependency_unavailable",
                        "message": "The connection schema is not installed.",
                    })
                    return
                connected = database.execute(
                    "SELECT 1 FROM relationships WHERE teacher_id = ? AND student_id = ?",
                    (teacher_id, user["id"]),
                ).fetchone()
                if connected is None:
                    self.send_json(403, {"code": "forbidden", "message": "You are not connected to this teacher."})
                    return

            bookings_exist = database.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'bookings'"
            ).fetchone()
            if bookings_exist is None:
                self.send_json(503, {
                    "code": "dependency_unavailable",
                    "message": "The booking schema is not installed.",
                })
                return

            conditions = [
                "a.teacher_id = ?",
                "a.deleted_at IS NULL",
                "a.start_time > ?",
            ]
            parameters = [teacher_id, utc_storage(utc_now())]
            if start is not None:
                conditions.append("a.end_time > ?")
                parameters.append(utc_storage(start))
            if end is not None:
                conditions.append("a.start_time < ?")
                parameters.append(utc_storage(end))
            conditions.append(
                """
                NOT EXISTS (
                    SELECT 1 FROM bookings b
                    WHERE b.teacher_id = a.teacher_id
                      AND b.status = 'approved'
                      AND b.start_time < a.end_time
                      AND b.end_time > a.start_time
                )
                """
            )
            slots = database.execute(
                f"""
                SELECT a.id, a.teacher_id AS teacherId,
                       a.start_time AS startTime, a.end_time AS endTime
                FROM availability a
                WHERE {" AND ".join(conditions)}
                ORDER BY a.start_time, a.id
                LIMIT 200
                """,
                parameters,
            ).fetchall()
        self.send_json(200, {"items": [dict(slot) for slot in slots]})

    def session_user(self):
        """Compatibility guard for domain modules using the earlier helper name."""
        return self.authenticated_user()

    def booking_user(self, role=None):
        user = self.session_user()
        if user is None:
            return None
        if role is not None and user["role"] != role:
            self.send_json(403, {"code": "forbidden", "message": f"{role.capitalize()} access is required."})
            return None
        return user

    def read_json(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if content_length <= 0:
            return None
        try:
            raw_body = self.rfile.read(content_length)
            return json.loads(raw_body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/v1/auth/register":
            self.register_user()
        elif path == "/api/v1/auth/teacher-applications":
            self.submit_teacher_application()
        elif path == "/api/v1/auth/login":
            self.login_user()
        elif path == "/api/v1/invitations":
            self.create_invitation()
        elif path == "/api/v1/invitations/accept":
            self.accept_invitation()
        elif path == "/api/v1/availability":
            self.create_availability()
        elif path == "/api/v1/bookings":
            self.create_booking()
        elif path == "/api/v1/subjects":
            self.save_subjects()
        else:
            self.send_json(404, {"code": "not_found", "message": "Endpoint bulunamadı."})

    def do_PATCH(self):
        path = urlparse(self.path).path
        prefix = "/api/v1/bookings/"
        suffix = "/status"
        if path.startswith(prefix) and path.endswith(suffix):
            self.change_booking_status(path[len(prefix):-len(suffix)])
        else:
            self.send_json(404, {"code": "not_found", "message": "Endpoint not found."})

    def availability_teacher(self):
        user = self.authenticated_user("teacher")
        return user["id"] if user is not None else None

    def do_DELETE(self):
        path = urlparse(self.path).path
        prefix = "/api/v1/availability/"
        if path.startswith(prefix):
            self.delete_availability(path[len(prefix):])
        else:
            self.send_json(404, {"code": "not_found", "message": "Endpoint not found."})

    def list_subjects(self, query):
        actor = self.authenticated_user()
        if actor is None:
            return
        teacher_id = parse_qs(query).get("teacherId", [actor["id"]])[0]
        with closing(connect_database()) as database:
            allowed = actor["role"] == "teacher" and teacher_id == actor["id"]
            if actor["role"] == "student":
                allowed = database.execute(
                    "SELECT 1 FROM relationships WHERE teacher_id = ? AND student_id = ?",
                    (teacher_id, actor["id"]),
                ).fetchone()
            if not allowed:
                self.send_json(403, {"code": "forbidden", "message": "Bu ders listesine erişiminiz yok."})
                return
            self.send_json(200, {"subjects": subjects_for(database, teacher_id)})

    def save_subjects(self):
        teacher = self.authenticated_user("teacher")
        if teacher is None:
            return
        data = self.read_json()
        names = data.get("subjects") if isinstance(data, dict) else None
        if (not isinstance(names, list) or len(names) > 30
                or any(not isinstance(name, str) or not 1 <= len(name.strip()) <= 80 for name in names)):
            self.send_json(400, {"code": "invalid_input", "message": "En fazla 30 ders, her biri 1–80 karakter olmalı."})
            return
        names = [name.strip() for name in names]
        if len({name.casefold() for name in names}) != len(names):
            self.send_json(400, {"code": "invalid_input", "message": "Aynı ders iki kez eklenemez."})
            return
        with closing(connect_database()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            current = subjects_for(database, teacher["id"])
            if current != names and current != data.get("previous"):
                self.send_json(409, {"code": "conflict", "message": "Ders listesi değişti. Yeniden açın."})
                return
            database.execute("DELETE FROM teacher_subjects WHERE teacher_id = ?", (teacher["id"],))
            database.executemany(
                "INSERT INTO teacher_subjects (teacher_id, name) VALUES (?, ?)",
                [(teacher["id"], name) for name in names],
            )
        self.send_json(200, {"subjects": names})

    def create_booking(self):
        student = self.booking_user("student")
        if student is None:
            return
        data = self.read_json()
        if (not isinstance(data, dict) or "availabilityId" not in data
                or data.keys() - {"availabilityId", "subject", "studentNote"}):
            self.send_json(400, {"code": "invalid_input", "message": "Invalid booking fields."})
            return
        subject = data.get("subject", "")
        note = data.get("studentNote", "")
        if not isinstance(subject, str) or not isinstance(note, str) or len(note) > 300:
            self.send_json(400, {"code": "invalid_input", "message": "Ders veya öğrenci notu geçersiz."})
            return
        raw_slot_id = data["availabilityId"]
        if not isinstance(raw_slot_id, str):
            self.send_json(400, {"code": "invalid_input", "message": "availabilityId must be a UUID."})
            return
        try:
            slot_id = str(uuid.UUID(raw_slot_id))
            if slot_id != raw_slot_id.lower():
                raise ValueError
        except ValueError:
            self.send_json(400, {"code": "invalid_input", "message": "availabilityId must be a UUID."})
            return

        with closing(connect_database()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            slot = database.execute(
                """
                SELECT id, teacher_id, start_time, end_time, deleted_at
                FROM availability WHERE id = ?
                """,
                (slot_id,),
            ).fetchone()
            relationships_exist = database.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'relationships'"
            ).fetchone()
            if slot is None:
                status, payload = 404, {"code": "not_found", "message": "Availability not found."}
            elif not relationships_exist:
                status, payload = 503, {
                    "code": "dependency_unavailable",
                    "message": "The connection schema is not installed; booking requests are temporarily unavailable.",
                }
            elif slot["deleted_at"] is not None or slot["start_time"] <= utc_storage(utc_now()):
                status, payload = 409, {"code": "conflict", "message": "This slot is no longer available."}
            elif database.execute(
                """
                SELECT 1 FROM relationships
                WHERE teacher_id = ? AND student_id = ?
                """,
                (slot["teacher_id"], student["id"]),
            ).fetchone() is None:
                status, payload = 403, {"code": "forbidden", "message": "You are not connected to this teacher."}
            elif database.execute(
                """
                SELECT 1 FROM bookings
                WHERE student_id = ? AND availability_id = ? AND status IN ('pending', 'approved')
                LIMIT 1
                """,
                (student["id"], slot_id),
            ).fetchone():
                status, payload = 409, {"code": "conflict", "message": "You already have an active request for this slot."}
            elif database.execute(
                """
                SELECT 1 FROM bookings
                WHERE teacher_id = ? AND status = 'approved'
                  AND start_time < ? AND end_time > ?
                LIMIT 1
                """,
                (slot["teacher_id"], slot["end_time"], slot["start_time"]),
            ).fetchone():
                status, payload = 409, {"code": "conflict", "message": "This slot overlaps an approved lesson."}
            elif subject not in (subjects_for(database, slot["teacher_id"]) or [""]):
                status, payload = 409, {"code": "conflict", "message": "Öğretmenin listesinden bir ders seçin."}
            else:
                booking_id = str(uuid.uuid4())
                database.execute(
                    """
                    INSERT INTO bookings
                        (id, teacher_id, student_id, availability_id, start_time, end_time, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'pending')
                    """,
                    (
                        booking_id,
                        slot["teacher_id"],
                        student["id"],
                        slot["id"],
                        slot["start_time"],
                        slot["end_time"],
                    ),
                )
                if subject or note.strip():
                    database.execute(
                        "INSERT INTO booking_details (booking_id, subject, student_note) VALUES (?, ?, ?)",
                        (booking_id, subject, note.strip()),
                    )
                status = 201
                payload = booking_payload(database.execute(
                    BOOKING_SELECT + " WHERE b.id = ?", (booking_id,)
                ).fetchone())
        self.send_json(status, payload)

    def parse_booking_id(self, raw_booking_id):
        try:
            booking_id = str(uuid.UUID(raw_booking_id))
            if booking_id != raw_booking_id.lower():
                raise ValueError
            return booking_id
        except (ValueError, AttributeError):
            self.send_json(400, {"code": "invalid_input", "message": "Booking ID must be a UUID."})
            return None

    def list_bookings(self):
        user = self.booking_user()
        if user is None:
            return
        query = urlparse(self.path).query
        try:
            filters = parse_qs(query, keep_blank_values=True, strict_parsing=True)
            if set(filters) - {"from", "to", "status"} or any(len(values) != 1 for values in filters.values()):
                raise ValueError
            start = parse_api_datetime(filters["from"][0], "from") if "from" in filters else None
            end = parse_api_datetime(filters["to"][0], "to") if "to" in filters else None
            booking_status = filters.get("status", [None])[0]
            if booking_status is not None and booking_status not in BOOKING_STATUSES:
                raise ValueError("status must be a valid booking status.")
            if start is not None and end is not None and start >= end:
                raise ValueError("from must be earlier than to.")
        except ValueError as error:
            message = str(error) or "Invalid booking filters."
            self.send_json(400, {"code": "invalid_input", "message": message})
            return

        conditions = ["(teacher_id = ? OR student_id = ?)"]
        parameters = [user["id"], user["id"]]
        if start is not None:
            conditions.append("end_time > ?")
            parameters.append(utc_storage(start))
        if end is not None:
            conditions.append("start_time < ?")
            parameters.append(utc_storage(end))
        if booking_status is not None:
            conditions.append("status = ?")
            parameters.append(booking_status)
        with closing(connect_database()) as database:
            bookings = database.execute(
                f"""
                {BOOKING_SELECT} WHERE {' AND '.join(conditions)}
                ORDER BY start_time, id
                LIMIT 200
                """,
                parameters,
            ).fetchall()
        self.send_json(200, {"items": [booking_payload(booking) for booking in bookings]})

    def change_booking_status(self, raw_booking_id):
        actor = self.booking_user()
        if actor is None:
            return
        booking_id = self.parse_booking_id(raw_booking_id)
        if booking_id is None:
            return
        data = self.read_json()
        if not isinstance(data, dict) or "status" not in data or data.keys() - {"status", "rejectionReason"}:
            self.send_json(400, {"code": "invalid_input", "message": "Invalid booking status fields."})
            return
        target_status = data["status"]
        reason = data.get("rejectionReason", "")
        if (not isinstance(reason, str) or len(reason) > 300
                or ("rejectionReason" in data and target_status != "rejected")):
            self.send_json(400, {"code": "invalid_input", "message": "Ret açıklaması geçersiz."})
            return
        if not isinstance(target_status, str) or target_status not in BOOKING_STATUSES:
            self.send_json(400, {"code": "invalid_input", "message": "status must be a valid booking status."})
            return
        with closing(connect_database()) as database, database:
            status, payload = transition_booking_status(database, booking_id, actor, target_status, reason.strip())
        self.send_json(status, payload)

    def create_availability(self):
        teacher_id = self.availability_teacher()
        if teacher_id is None:
            return
        try:
            interval = parse_availability_interval(self.read_json())
        except ValueError as error:
            self.send_json(400, {"code": "invalid_input", "message": str(error)})
            return

        start, end = map(utc_storage, interval)
        slot_id = str(uuid.uuid4())
        with closing(connect_database()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            if interval[0] <= utc_now():
                status, payload = 400, {"code": "invalid_input", "message": "startTime must be in the future."}
            elif database.execute(
                """
                SELECT 1 FROM availability
                WHERE teacher_id = ? AND deleted_at IS NULL AND start_time < ? AND end_time > ?
                LIMIT 1
                """, (teacher_id, end, start)
            ).fetchone():
                status, payload = 409, {"code": "conflict", "message": "This slot overlaps your availability."}
            else:
                database.execute(
                    "INSERT INTO availability (id, teacher_id, start_time, end_time) VALUES (?, ?, ?, ?)",
                    (slot_id, teacher_id, start, end),
                )
                status, payload = 201, {"id": slot_id, "teacherId": teacher_id, "startTime": start, "endTime": end}
        self.send_json(status, payload)


    def delete_availability(self, raw_slot_id):
        teacher_id = self.availability_teacher()
        if teacher_id is None:
            return
        try:
            slot_id = str(uuid.UUID(raw_slot_id))
            if slot_id != raw_slot_id.lower():
                raise ValueError
        except ValueError:
            self.send_json(400, {"code": "invalid_input", "message": "Availability ID must be a UUID."})
            return

        with closing(connect_database()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            slot = database.execute(
                "SELECT teacher_id FROM availability WHERE id = ? AND deleted_at IS NULL", (slot_id,)
            ).fetchone()
            if slot is None:
                status, payload = 404, {"code": "not_found", "message": "Availability not found."}
            elif slot["teacher_id"] != teacher_id:
                status, payload = 403, {"code": "forbidden", "message": "This slot belongs to another teacher."}
            elif has_active_bookings(database, slot_id):
                status, payload = 409, {"code": "conflict", "message": "Cancel active bookings before removing this slot."}
            else:
                # Keep the slot ID available to terminal booking history.
                database.execute("UPDATE availability SET deleted_at = ? WHERE id = ?", (utc_storage(utc_now()), slot_id))
                status, payload = 204, None
        if status == 204:
            self.send_no_content()
        else:
            self.send_json(status, payload)


    def create_invitation(self):
        teacher = self.authenticated_user("teacher")
        if teacher is None:
            return
        data = self.read_json()
        email = normalize_email(data.get("studentEmail")) if isinstance(data, dict) else None
        if not email or set(data) != {"studentEmail"}:
            self.send_json(400, {"code": "invalid_input", "message": "Geçerli bir öğrenci e-postası girin."})
            return

        invitation_id = str(uuid.uuid4())
        code = secrets.token_urlsafe(32)
        expires_at = (utc_now() + timedelta(days=7)).isoformat()
        with closing(connect_database()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            connected = database.execute(
                "SELECT 1 FROM relationships r JOIN users u ON u.id = r.student_id "
                "WHERE r.teacher_id = ? AND u.email = ?", (teacher["id"], email)
            ).fetchone()
            if connected:
                self.send_json(409, {"code": "conflict", "message": "Öğrenci zaten bağlantılarınızda."})
                return
            database.execute(
                "INSERT INTO invitations (id, teacher_id, student_email, code_hash, expires_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (invitation_id, teacher["id"], email, hashlib.sha256(code.encode()).hexdigest(), expires_at),
            )
        self.send_json(201, {"id": invitation_id, "teacherId": teacher["id"],
                             "studentEmail": email, "code": code, "expiresAt": expires_at})

    def accept_invitation(self):
        student = self.authenticated_user("student")
        if student is None:
            return
        data = self.read_json()
        code = data.get("code") if isinstance(data, dict) else None
        if (not isinstance(code, str) or not 16 <= len(code) <= 128
                or set(data) != {"code"}):
            self.send_json(400, {"code": "invalid_input", "message": "Geçerli bir davet kodu girin."})
            return

        with closing(connect_database()) as database, database:
            # Lock before reading so concurrent accepts cannot consume the same code.
            database.execute("BEGIN IMMEDIATE")
            invitation = database.execute(
                "SELECT * FROM invitations WHERE code_hash = ?",
                (hashlib.sha256(code.encode()).hexdigest(),),
            ).fetchone()
            if invitation is None:
                self.send_json(404, {"code": "not_found", "message": "Davet bulunamadı."})
                return
            if invitation["student_email"] != student["email"]:
                self.send_json(403, {"code": "forbidden", "message": "Davet bu hesaba ait değil."})
                return
            now = utc_now().isoformat()
            if invitation["consumed_at"] is not None or invitation["expires_at"] <= now:
                self.send_json(409, {"code": "conflict", "message": "Davet kullanılmış veya süresi dolmuş."})
                return
            try:
                database.execute(
                    "INSERT INTO relationships (teacher_id, student_id) VALUES (?, ?)",
                    (invitation["teacher_id"], student["id"]),
                )
            except sqlite3.IntegrityError:
                self.send_json(409, {"code": "conflict", "message": "Bu bağlantı zaten mevcut."})
                return
            database.execute("UPDATE invitations SET consumed_at = ? WHERE id = ?",
                             (now, invitation["id"]))
        self.send_json(201, {"teacherId": invitation["teacher_id"], "studentId": student["id"]})

    def list_connections(self, role):
        user = self.authenticated_user(role)
        if user is None:
            return
        if role == "teacher":
            query = ("SELECT u.id, u.name, u.email, u.role FROM relationships r "
                     "JOIN users u ON u.id = r.student_id WHERE r.teacher_id = ? ")
        else:
            query = ("SELECT u.id, u.name, u.email, u.role FROM relationships r "
                     "JOIN users u ON u.id = r.teacher_id WHERE r.student_id = ? ")
        with closing(connect_database()) as database:
            rows = database.execute(query + "ORDER BY u.name, u.id LIMIT 200", (user["id"],)).fetchall()
        self.send_json(200, {"items": [dict(row) for row in rows]})

    def register_user(self):
        data = self.read_json()
        if not isinstance(data, dict):
            self.send_json(400, {"code": "invalid_input", "message": "Geçersiz istek."})
            return

        unknown_fields = set(data) - {"name", "email", "password", "role"}
        if unknown_fields:
            self.send_json(400, {"code": "invalid_input", "message": "Desteklenmeyen istek alanı."})
            return

        name = data.get("name")
        email = data.get("email")
        password = data.get("password")
        role = data.get("role")

        if not isinstance(name, str):
            self.send_json(400, {"code": "invalid_input", "message": "Ad ve soyadı metin olarak girin."})
            return
        name = name.strip()
        if not 1 <= len(name) <= 100:
            self.send_json(400, {"code": "invalid_input", "message": "Ad ve soyadı girin."})
            return
        email = normalize_email(email)
        if email is None:
            self.send_json(400, {"code": "invalid_input", "message": "Geçerli bir e-posta girin."})
            return
        if not isinstance(password, str):
            self.send_json(400, {"code": "invalid_input", "message": "Şifre metin olarak girilmelidir."})
            return
        if not 12 <= len(password) <= 128:
            self.send_json(400, {"code": "invalid_input", "message": "Şifre 12 ile 128 karakter arasında olmalıdır."})
            return
        if not isinstance(role, str):
            self.send_json(400, {"code": "invalid_input", "message": "Geçerli bir hesap türü seçin."})
            return
        if role not in ("teacher", "student"):
            self.send_json(400, {"code": "invalid_input", "message": "Geçerli bir hesap türü seçin."})
            return

        user_id = str(uuid.uuid4())
        created_at = utc_now().isoformat()

        try:
            with closing(connect_database()) as database, database:
                if type(database) is sqlite3.Connection and database.execute(
                    "SELECT 1 FROM teacher_applications WHERE email = ?", (email,)
                ).fetchone():
                    self.send_json(409, {"code": "conflict", "message": "Bu e-posta zaten kayıtlı."})
                    return
                database.execute(
                    """
                    INSERT INTO users (id, name, email, password_hash, role, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (user_id, name, email, hash_password(password), role, created_at),
                )
        except sqlite3.IntegrityError:
            self.send_json(409, {"code": "conflict", "message": "Bu e-posta zaten kayıtlı."})
            return

        self.send_json(
            201,
            {"id": user_id, "name": name, "email": email, "role": role},
        )

    def submit_teacher_application(self):
        data = self.read_json()
        if not isinstance(data, dict):
            self.send_json(400, {"code": "invalid_input", "message": "Geçersiz istek."})
            return

        unknown_fields = set(data) - {"name", "email", "password"}
        if unknown_fields:
            self.send_json(400, {"code": "invalid_input", "message": "Desteklenmeyen istek alanı."})
            return

        name = data.get("name")
        email = data.get("email")
        password = data.get("password")

        if not isinstance(name, str):
            self.send_json(400, {"code": "invalid_input", "message": "Ad ve soyadı metin olarak girin."})
            return
        name = name.strip()
        if not 1 <= len(name) <= 100:
            self.send_json(400, {"code": "invalid_input", "message": "Ad ve soyadı girin."})
            return
        email = normalize_email(email)
        if email is None:
            self.send_json(400, {"code": "invalid_input", "message": "Geçerli bir e-posta girin."})
            return
        if not isinstance(password, str) or not 12 <= len(password) <= 128:
            self.send_json(400, {"code": "invalid_input", "message": "Şifre 12 ile 128 karakter arasında olmalıdır."})
            return

        app_id = str(uuid.uuid4())
        created_at = utc_now().isoformat()

        try:
            with closing(connect_database()) as database, database:
                if database.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
                    self.send_json(409, {"code": "conflict", "message": "Bu e-posta zaten kayıtlı."})
                    return
                database.execute(
                    """
                    INSERT INTO teacher_applications (id, name, email, password_hash, status, created_at)
                    VALUES (?, ?, ?, ?, 'pending', ?)
                    """,
                    (app_id, name, email, hash_password(password), created_at),
                )
        except sqlite3.IntegrityError:
            self.send_json(409, {"code": "conflict", "message": "Bu e-posta için zaten bekleyen bir başvuru var."})
            return

        self.send_json(
            202,
            {"id": app_id, "name": name, "email": email, "role": "teacher", "status": "pending"},
        )

    def login_user(self):
        data = self.read_json()
        if not isinstance(data, dict):
            self.send_json(400, {"code": "invalid_input", "message": "Geçersiz istek."})
            return

        unknown_fields = set(data) - {"email", "password"}
        if unknown_fields:
            self.send_json(400, {"code": "invalid_input", "message": "Desteklenmeyen istek alanı."})
            return

        email = data.get("email")
        password = data.get("password")
        if not isinstance(email, str) or not isinstance(password, str):
            self.send_json(400, {"code": "invalid_input", "message": "Geçersiz giriş bilgileri."})
            return
        email = email.strip().lower()
        ip_address = self.client_address[0]
        retry_after = LOGIN_ATTEMPT_LIMITER.retry_after(email, ip_address)
        if retry_after is not None:
            self.send_login_error(retry_after)
            return

        with closing(connect_database()) as database, database:
            user = database.execute(
                """
                SELECT id, name, email, password_hash, role, 'approved' AS approval_status
                FROM users WHERE email = ?1
                UNION ALL
                SELECT id, name, email, password_hash, 'teacher' AS role, status AS approval_status
                FROM teacher_applications WHERE email = ?1
                LIMIT 1
                """,
                (email,),
            ).fetchone()

            password_hash = user["password_hash"] if user is not None else DUMMY_PASSWORD_HASH
            password_valid = verify_password(password, password_hash)
            if user is None or not password_valid:
                retry_after = LOGIN_ATTEMPT_LIMITER.record_failure(email, ip_address)
                self.send_login_error(retry_after)
                return

            approval_status = user["approval_status"] if "approval_status" in user.keys() else "approved"
            if approval_status == "pending":
                LOGIN_ATTEMPT_LIMITER.record_success(email, ip_address)
                self.send_json(
                    403,
                    {
                        "code": "approval_pending",
                        "message": "Öğretmen hesabınız onay bekliyor. Yönetici onayından sonra giriş yapabilirsiniz.",
                    },
                )
                return
            if approval_status == "rejected":
                LOGIN_ATTEMPT_LIMITER.record_success(email, ip_address)
                self.send_json(
                    403,
                    {
                        "code": "approval_rejected",
                        "message": "Öğretmen başvurunuz onaylanmadı.",
                    },
                )
                return

            database.execute(
                "DELETE FROM auth_tokens WHERE user_id = ? OR expires_at <= ?",
                (user["id"], utc_now().isoformat()),
            )
            access_token = secrets.token_urlsafe(32)
            expires_at = utc_now() + timedelta(hours=1)
            database.execute(
                "INSERT INTO auth_tokens (token, user_id, expires_at) VALUES (?, ?, ?)",
                (access_token, user["id"], expires_at.isoformat()),
            )

        LOGIN_ATTEMPT_LIMITER.record_success(email, ip_address)
        self.send_json(
            200,
            {
                "accessToken": access_token,
                "tokenType": "Bearer",
                "expiresIn": 3600,
            },
        )


class AssignmentTutorBridgeHandler(AssignmentEndpoints, TutorBridgeHandler):
    workspace_root = ROOT

    @staticmethod
    def assignment_database():
        return connect_database()


TutorBridgeHandler = AssignmentTutorBridgeHandler


def main():
    global DATABASE_PATH
    host = os.environ.get("TUTORBRIDGE_HOST", "127.0.0.1")
    try:
        port = int(os.environ.get("TUTORBRIDGE_PORT", "8000"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise SystemExit("TUTORBRIDGE_PORT must be an integer from 1 to 65535.") from None
    database_path = os.environ.get("TUTORBRIDGE_DATABASE_PATH")
    if database_path is not None:
        if not database_path.strip():
            raise SystemExit("TUTORBRIDGE_DATABASE_PATH must not be empty.")
        DATABASE_PATH = Path(database_path).expanduser().resolve()
    initialize_database()
    os.chdir(ROOT)
    with ThreadingHTTPServer((host, port), TutorBridgeHandler) as server:
        print(f"TutorBridge listening on {host}:{port}", flush=True)
        print(f"Database: {DATABASE_PATH}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
