"""Helpers for the browser end-to-end tests: a small HTTP client for test setup, synthetic data and files.

Setup goes through the real public API of the app under test; nothing here fakes a response.
All data is synthetic (example.test addresses, generated files). Credentials never leave the process.
"""
import hashlib
import json
import re
import secrets
import struct
import urllib.error
import urllib.request
import uuid
import zlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

PASSWORD = "Synthetic-e2e-pass-1"


@dataclass
class Account:
    id: str
    role: str
    first: str
    last: str
    email: str
    token: str = ""

    @property
    def name(self):
        return f"{self.first} {self.last}"

    @classmethod
    def fresh(cls, role, label=None):
        """An account that does not exist yet (for tests that register through the page)."""
        suffix = uuid.uuid4().hex[:8]
        return cls("", role, (label or role.title()) + suffix[:4].upper(), "Tester",
                   f"{role}.{suffix}@e2e.example.test")


class Api:
    """Minimal JSON/multipart client for the app's /api/v1 (no cookies, bearer tokens only)."""

    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")

    def call(self, method, path, token=None, payload=None, body=None, headers=None):
        headers = dict(headers or {})
        data = body
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = "Bearer " + token
        request = urllib.request.Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as error:
            return error.code, dict(error.headers), error.read()

    def json(self, method, path, token=None, payload=None, expect=None):
        status, _, raw = self.call(method, "/api/v1" + path, token, payload)
        parsed = json.loads(raw) if raw else None
        if expect is not None and status != expect:
            raise AssertionError(f"{method} {path}: expected {expect}, got {status}: {parsed}")
        return status, parsed

    def register(self, role, label=None):
        account = Account.fresh(role, label)
        self.register_account(account)
        return account

    def adopt(self, account, token):
        """Learn the id of an account that registered through the page, using the token of its browser session.
        (Signing in again here would end that session: a new sign-in replaces the earlier token.)"""
        account.token = token
        _, profile = self.json("GET", "/users/me", account.token, expect=200)
        account.id = profile["id"]

    def register_account(self, account):
        _, created = self.json("POST", "/auth/register", payload={
            "name": account.name, "email": account.email, "password": PASSWORD, "role": account.role,
        }, expect=201)
        account.id = created["id"]
        self.sign_in(account)

    def sign_in(self, account):
        _, session = self.json("POST", "/auth/login",
                               payload={"email": account.email, "password": PASSWORD}, expect=200)
        account.token = session["accessToken"]

    def connect(self, teacher, student):
        _, invitation = self.json("POST", "/invitations", teacher.token,
                                  {"studentEmail": student.email}, expect=201)
        self.json("POST", "/invitations/accept", student.token, {"code": invitation["code"]}, expect=201)

    def publish(self, teacher, start, end):
        _, slot = self.json("POST", "/availability", teacher.token,
                            {"startTime": iso(start), "endTime": iso(end)}, expect=201)
        return slot

    def request_lesson(self, student, slot):
        _, booking = self.json("POST", "/bookings", student.token, {"availabilityId": slot["id"]}, expect=201)
        return booking

    def set_status(self, account, booking, status, expect=200):
        return self.json("PATCH", f"/bookings/{booking['id']}/status", account.token, {"status": status},
                         expect=expect)

    def bookings(self, account):
        _, listing = self.json("GET", "/bookings", account.token, expect=200)
        return listing["items"]

    def share(self, teacher, student, title, filename, content, instructions=""):
        boundary = "e2e" + secrets.token_hex(8)
        status, _, raw = self.call("POST", "/api/v1/assignments", teacher.token,
                                   body=multipart(boundary, student.id, title, instructions, filename, content),
                                   headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        return status, (json.loads(raw) if raw else None)


def multipart(boundary, student_id, title, instructions, filename, content):
    def field(name, value):
        return (f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n').encode() + value + b"\r\n"

    return (field("studentId", student_id.encode()) + field("title", title.encode())
            + field("instructions", instructions.encode())
            + (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
               "Content-Type: application/octet-stream\r\n\r\n").encode() + content
            + f"\r\n--{boundary}--\r\n".encode())


def iso(moment):
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds")


def local_input(moment):
    """Value for an <input type=datetime-local>. The browser context runs in UTC, so UTC wall time is right."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M")


def day_at(days_ahead, hour, minute=0):
    base = datetime.now(timezone.utc) + timedelta(days=days_ahead)
    return base.replace(hour=hour, minute=minute, second=0, microsecond=0)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def png_bytes(seed=None, size=16):
    """A valid RGB PNG whose pixels (and so its hash) are unique per call."""
    rng = secrets.token_bytes if seed is None else (lambda n: hashlib.sha256(seed).digest() * (n // 32 + 1))
    rows = b"".join(b"\x00" + rng(size * 3)[: size * 3] for _ in range(size))

    def chunk(kind, data=b""):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND"))


def pdf_bytes(note=None):
    note = note or secrets.token_hex(8)
    return (b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Note (" + note.encode() + b") >>\nendobj\n"
            b"trailer\n<< /Root 1 0 R >>\nstartxref\n9\n%%EOF\n")


SHARE_CODE = re.compile(r"Share code (\S+) yourself")
