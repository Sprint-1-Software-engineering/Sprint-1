"""Repeatable QA checks for the local TutorBridge auth API (Sprint 2, Issue #72).

Scope: registration, login and the current-user profile of src/server.py. The
cases and their IDs match docs/sprint-2/Review-and-Test-Plan.md. Expected
values come from docs/sprint-2/SRS.md and docs/Openapi.yaml.

Each run uses a temporary SQLite database and a random localhost port. Only
synthetic accounts are used and no token, password or hash is printed. This is
an API check against the Python handler, not a browser or end-to-end test.
"""
import importlib.util
import json
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

SERVER_PATH = Path(__file__).resolve().parents[1] / "src" / "server.py"
SPEC = importlib.util.spec_from_file_location("tutorbridge_server_quality", SERVER_PATH)
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)

PASSWORD = "Example-only-123"  # synthetic value, not a credential
PUBLIC_USER_KEYS = ["email", "id", "name", "role"]


class FakeClock:
    def __init__(self):
        self.current = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def __call__(self):
        return self.current

    def advance(self, **kwargs):
        self.current += timedelta(**kwargs)


class QuietHandler(server.TutorBridgeHandler):
    def log_message(self, *args):
        pass


class QuietServer(ThreadingHTTPServer):
    # The DB race test launches eight clients; the default accept backlog is five.
    request_queue_size = 32
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # unhandled handler exceptions are asserted through responses, not stderr noise


class AuthQualityTests(unittest.TestCase):
    counter = 0
    counter_lock = threading.Lock()

    def setUp(self):
        server.LOGIN_ATTEMPT_LIMITER = server.LoginAttemptLimiter()

    @classmethod
    def setUpClass(cls):
        cls.temp_directory = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        server.DATABASE_PATH = Path(cls.temp_directory.name) / "data" / "tutorbridge.db"
        server.initialize_database()
        cls.http_server = QuietServer(("127.0.0.1", 0), QuietHandler)
        cls.thread = threading.Thread(target=cls.http_server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.http_server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.http_server.shutdown()
        cls.thread.join()
        cls.http_server.server_close()
        cls.temp_directory.cleanup()

    # ------------------------------------------------------------ helpers
    @classmethod
    def email(cls, prefix="qa"):
        with cls.counter_lock:
            AuthQualityTests.counter += 1
            return f"{prefix}{AuthQualityTests.counter}@example.test"

    def request(self, method, path, payload=None, headers=None, raw=None):
        status, parsed, _ = self.request_with_headers(
            method, path, payload=payload, headers=headers, raw=raw
        )
        return status, parsed

    def request_with_headers(self, method, path, payload=None, headers=None, raw=None):
        send_headers = dict(headers or {})
        body = raw
        if payload is not None:
            body = json.dumps(payload)
            send_headers["Content-Type"] = "application/json"
        elif raw is not None:
            send_headers["Content-Type"] = "application/json"
        connection = HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, path, body=body, headers=send_headers)
            response = connection.getresponse()
            data = response.read().decode("utf-8")
            try:
                parsed = json.loads(data)
            except ValueError:
                parsed = None
            response_headers = {name.lower(): value for name, value in response.getheaders()}
            return response.status, parsed, response_headers
        finally:
            connection.close()

    def register(self, **overrides):
        payload = {"name": "QA User", "email": self.email(), "password": PASSWORD, "role": "student"}
        payload.update(overrides)
        payload = {key: value for key, value in payload.items() if value is not Ellipsis}
        return self.request("POST", "/api/v1/auth/register", payload)

    def login(self, email, password=PASSWORD):
        return self.request("POST", "/api/v1/auth/login", {"email": email, "password": password})

    def profile(self, token=None, header=None):
        headers = {}
        if header is not None:
            headers["Authorization"] = header
        elif token is not None:
            headers["Authorization"] = "Bearer " + token
        return self.request("GET", "/api/v1/users/me", headers=headers)

    def new_session(self, role="student"):
        email = self.email()
        status, body = self.register(email=email, role=role)
        self.assertEqual(status, 201)
        status, body = self.login(email)
        self.assertEqual(status, 200)
        return email, body["accessToken"]

    def database(self):
        return sqlite3.connect(server.DATABASE_PATH)

    # ------------------------------------------------------------ registration (FR-01)
    def test_r01_r02_valid_registration_returns_public_fields_only(self):
        for case_id, role in (("R-01", "teacher"), ("R-02", "student")):
            with self.subTest(case=case_id):
                status, body = self.register(role=role)
                self.assertEqual(status, 201)
                self.assertEqual(sorted(body), PUBLIC_USER_KEYS)
                self.assertEqual(body["role"], role)

    def test_r03_r04_duplicate_email_is_rejected_without_second_account(self):
        email = self.email()
        self.assertEqual(self.register(email=email)[0], 201)
        for case_id, variant in (("R-03", email), ("R-04", "  " + email.upper() + "  ")):
            with self.subTest(case=case_id):
                self.assertEqual(self.register(email=variant)[0], 409)
        count = self.database().execute("SELECT COUNT(*) FROM users WHERE email = ?", (email,)).fetchone()[0]
        self.assertEqual(count, 1)

    def test_r05_r08_password_length_boundaries(self):
        for case_id, length, expected in (("R-05", 11, 400), ("R-06", 12, 201), ("R-07", 128, 201), ("R-08", 129, 400)):
            with self.subTest(case=case_id, length=length):
                self.assertEqual(self.register(password="p" * length)[0], expected)

    def test_r09_r25_role_must_be_teacher_or_student(self):
        for case_id, role in (("R-09", "admin"), ("R-25", 1)):
            with self.subTest(case=case_id):
                self.assertEqual(self.register(role=role)[0], 400)

    def test_r10_extra_malformed_emails(self):
        for case_id, email in (("R-10b", "no-at-sign.example.com"), ("R-10c", "@example.com"),
                               ("R-10d", "bad@example"), ("R-10e", "bad name@example.com")):
            with self.subTest(case=case_id, email=email):
                self.assertEqual(self.register(email=email)[0], 400)

    def test_r13_r16_name_boundaries_and_turkish_characters(self):
        for case_id, name, expected in (("R-13", "     ", 400), ("R-14", "n" * 100, 201), ("R-15", "n" * 101, 400),
                                        ("R-12", 123, 400)):
            with self.subTest(case=case_id):
                self.assertEqual(self.register(name=name)[0], expected)
        with self.subTest(case="R-16"):
            status, body = self.register(name="Berat Erdem Yalçın")
            self.assertEqual(status, 201)
            self.assertEqual(body["name"], "Berat Erdem Yalçın")

    def test_r17_r18_email_length_boundaries(self):
        local = "a" * 64
        valid_254 = f"{local}@{'x' * 63}.{'y' * 63}.{'z' * 61}"
        too_long_255 = f"{local}@{'x' * 63}.{'y' * 63}.{'z' * 62}"
        self.assertEqual(len(valid_254), 254)
        self.assertEqual(len(too_long_255), 255)
        with self.subTest(case="R-17"):
            self.assertEqual(self.register(email=valid_254)[0], 201)
        with self.subTest(case="R-18"):
            self.assertEqual(self.register(email=too_long_255)[0], 400)

    def test_r19_each_required_field_is_required(self):
        for case_id, field in (("R-19a", "name"), ("R-19b", "email"), ("R-19c", "password"), ("R-19d", "role")):
            with self.subTest(case=case_id, missing=field):
                self.assertEqual(self.register(**{field: Ellipsis})[0], 400)

    def test_r21_r23_request_body_shapes(self):
        for case_id, raw in (("R-21", ""), ("R-22", "{not json"), ("R-23", "[1, 2]")):
            with self.subTest(case=case_id):
                self.assertEqual(self.request("POST", "/api/v1/auth/register", raw=raw)[0], 400)

    def test_r24_password_null_is_rejected(self):
        self.assertEqual(self.register(password=None)[0], 400)

    # ------------------------------------------------------------ login (FR-02)
    def test_l01_valid_login_response_shape(self):
        email = self.email()
        self.assertEqual(self.register(email=email)[0], 201)
        status, body = self.login(email)
        self.assertEqual(status, 200)
        self.assertEqual(sorted(body), ["accessToken", "expiresIn", "tokenType"])
        self.assertEqual((body["tokenType"], body["expiresIn"]), ("Bearer", 3600))
        self.assertTrue(body["accessToken"])

    def test_l02_login_email_is_case_insensitive(self):
        email = self.email()
        self.assertEqual(self.register(email=email)[0], 201)
        self.assertEqual(self.login(email.upper())[0], 200)

    def test_l03_l04_failed_logins_are_generic_and_identical(self):
        email = self.email()
        self.assertEqual(self.register(email=email)[0], 201)
        wrong_status, wrong_body = self.login(email, "wrong-password-123")
        unknown_status, unknown_body = self.login("nobody-here@example.test")
        self.assertEqual((wrong_status, unknown_status), (401, 401))
        self.assertEqual(wrong_body, unknown_body)

    def test_login_failures_are_generic_for_known_and_unknown_identifiers(self):
        clock = FakeClock()
        server.LOGIN_ATTEMPT_LIMITER = server.LoginAttemptLimiter(clock=clock)
        email = self.email()
        self.assertEqual(self.register(email=email)[0], 201)

        outcomes = []
        for identifier in (email.upper(), "missing@example.test"):
            for attempt in range(server.LOGIN_IDENTIFIER_FAILURE_LIMIT):
                status, body, _ = self.request_with_headers(
                    "POST",
                    "/api/v1/auth/login",
                    {"email": identifier, "password": "wrong-password-123"},
                )
                self.assertEqual(status, 401)
                self.assertEqual(body["code"], "unauthorized")
                self.assertEqual(set(body), {"code", "message"})

            status, body, headers = self.request_with_headers(
                "POST",
                "/api/v1/auth/login",
                {"email": identifier, "password": "wrong-password-123"},
            )
            outcomes.append((status, body, headers.get("retry-after")))

        self.assertEqual(
            outcomes,
            [
                (
                    429,
                    {
                        "code": "too_many_attempts",
                        "message": "Giriş denemeleri geçici olarak sınırlandı.",
                    },
                    "900",
                ),
                (
                    429,
                    {
                        "code": "too_many_attempts",
                        "message": "Giriş denemeleri geçici olarak sınırlandı.",
                    },
                    "900",
                ),
            ],
        )

        status, body = self.login(email.upper())
        self.assertEqual(status, 429)
        self.assertEqual(body["code"], "too_many_attempts")

        status, body = self.login(email, password="wrong-password-123")
        self.assertEqual(status, 429)
        self.assertEqual(body["code"], "too_many_attempts")

        clock.advance(minutes=15)
        status, body = self.login("missing@example.test", password="wrong-password-123")
        self.assertEqual(status, 401)
        self.assertEqual(body["code"], "unauthorized")
        status, body = self.login(email)
        self.assertEqual(status, 200)
        self.assertIn("accessToken", body)

    def test_pair_throttle_expires_at_fixed_cooldown_boundary(self):
        clock = FakeClock()
        limiter = server.LoginAttemptLimiter(clock=clock)
        for _ in range(server.LOGIN_IDENTIFIER_FAILURE_LIMIT):
            self.assertIsNone(limiter.record_failure("person@example.test", "192.0.2.1"))

        self.assertEqual(limiter.retry_after("person@example.test", "192.0.2.1"), 900)
        clock.advance(seconds=899)
        self.assertEqual(limiter.retry_after("person@example.test", "192.0.2.1"), 1)
        clock.advance(seconds=1)
        self.assertIsNone(limiter.retry_after("person@example.test", "192.0.2.1"))

    def test_success_before_cooldown_resets_only_that_pair(self):
        clock = FakeClock()
        limiter = server.LoginAttemptLimiter(clock=clock)
        identifier = "person@example.test"
        ip_address = "192.0.2.1"
        for _ in range(server.LOGIN_IDENTIFIER_FAILURE_LIMIT - 1):
            self.assertIsNone(limiter.record_failure(identifier, ip_address))

        limiter.record_success(identifier, ip_address)
        for _ in range(server.LOGIN_IDENTIFIER_FAILURE_LIMIT - 1):
            self.assertIsNone(limiter.record_failure(identifier, ip_address))
        self.assertIsNone(limiter.retry_after(identifier, ip_address))
        self.assertIsNone(limiter.retry_after(identifier, "192.0.2.2"))

        self.assertIsNone(limiter.record_failure(identifier, ip_address))
        self.assertEqual(limiter.retry_after(identifier, ip_address), 900)

    def test_same_ip_does_not_throttle_a_different_account(self):
        clock = FakeClock()
        limiter = server.LoginAttemptLimiter(clock=clock)
        ip_address = "192.0.2.2"
        for _ in range(server.LOGIN_IDENTIFIER_FAILURE_LIMIT):
            self.assertIsNone(
                limiter.record_failure("person@example.test", ip_address)
            )

        self.assertEqual(limiter.retry_after("person@example.test", ip_address), 900)
        self.assertIsNone(limiter.retry_after("next@example.test", ip_address))
        for _ in range(server.LOGIN_IDENTIFIER_FAILURE_LIMIT):
            self.assertIsNone(limiter.record_failure("next@example.test", ip_address))
        self.assertEqual(limiter.retry_after("next@example.test", ip_address), 900)
        self.assertEqual(limiter.retry_after("person@example.test", ip_address), 900)

    def test_same_ip_different_account_can_still_log_in(self):
        clock = FakeClock()
        server.LOGIN_ATTEMPT_LIMITER = server.LoginAttemptLimiter(clock=clock)
        blocked_email = self.email()
        allowed_email = self.email()
        self.assertEqual(self.register(email=blocked_email)[0], 201)
        self.assertEqual(self.register(email=allowed_email)[0], 201)
        for _ in range(server.LOGIN_IDENTIFIER_FAILURE_LIMIT):
            self.login(blocked_email, password="wrong-password-123")

        status, body, headers = self.request_with_headers(
            "POST",
            "/api/v1/auth/login",
            {"email": allowed_email, "password": PASSWORD},
        )
        self.assertEqual(status, 200)
        self.assertIn("accessToken", body)
        self.assertNotIn("retry-after", headers)

    def test_active_pair_throttle_returns_429_even_for_valid_credentials(self):
        clock = FakeClock()
        server.LOGIN_ATTEMPT_LIMITER = server.LoginAttemptLimiter(clock=clock)
        email = self.email()
        self.assertEqual(self.register(email=email)[0], 201)
        for _ in range(server.LOGIN_IDENTIFIER_FAILURE_LIMIT):
            self.login(email, password="wrong-password-123")

        status, body, headers = self.request_with_headers(
            "POST",
            "/api/v1/auth/login",
            {"email": email, "password": PASSWORD},
        )
        self.assertEqual(status, 429)
        self.assertEqual(body["code"], "too_many_attempts")
        self.assertEqual(set(body), {"code", "message"})
        self.assertEqual(headers["retry-after"], "900")
        clock.advance(seconds=900)
        status, body, _ = self.request_with_headers(
            "POST",
            "/api/v1/auth/login",
            {"email": email, "password": PASSWORD},
        )
        self.assertEqual(status, 200)
        self.assertIn("accessToken", body)

    def test_l05_l08_login_input_validation(self):
        email = self.email()
        self.assertEqual(self.register(email=email)[0], 201)
        cases = (("L-05", {"email": email}), ("L-06", {"email": None, "password": PASSWORD}),
                 ("L-07", {"email": email, "password": PASSWORD, "extra": 1}))
        for case_id, payload in cases:
            with self.subTest(case=case_id):
                self.assertEqual(self.request("POST", "/api/v1/auth/login", payload)[0], 400)
        with self.subTest(case="L-08"):
            self.assertEqual(self.request("POST", "/api/v1/auth/login", raw="")[0], 400)

    # ------------------------------------------------------------ token and profile (FR-02, FR-15)
    def test_t01_valid_token_returns_own_profile_only(self):
        email, token = self.new_session("teacher")
        status, body = self.profile(token)
        self.assertEqual(status, 200)
        self.assertEqual(sorted(body), PUBLIC_USER_KEYS)
        self.assertEqual((body["email"], body["role"]), (email, "teacher"))

    def test_t02_t04_missing_malformed_and_unknown_credentials_get_401(self):
        cases = (("T-02", {}), ("T-03a", {"header": "Bearer"}), ("T-03b", {"header": "Bearer "}),
                 ("T-03c", {"header": "Token abc"}), ("T-03d", {"header": "abc"}),
                 ("T-03e", {"header": "Basic dXNlcjpwYXNz"}), ("T-04", {"token": "unknown-" + "x" * 40}))
        for case_id, kwargs in cases:
            with self.subTest(case=case_id):
                status, body = self.profile(**kwargs)
                self.assertEqual(status, 401)
                self.assertEqual(sorted(body), ["code", "message"])

    def test_t05_expired_token_gets_401(self):
        _, token = self.new_session()
        past = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        with self.database() as database:
            database.execute("UPDATE auth_tokens SET expires_at = ? WHERE token = ?", (past, token))
        self.assertEqual(self.profile(token)[0], 401)

    def test_t06_session_lifetime_is_one_hour(self):
        _, token = self.new_session()
        with self.database() as database:
            expires_at = database.execute("SELECT expires_at FROM auth_tokens WHERE token = ?", (token,)).fetchone()[0]
        remaining = (datetime.fromisoformat(expires_at) - datetime.now(timezone.utc)).total_seconds()
        self.assertTrue(3590 <= remaining <= 3600, f"remaining lifetime {remaining:.0f} s")

    def test_t07_token_works_before_expiry_and_fails_after(self):
        _, token = self.new_session()
        soon = (datetime.now(timezone.utc) + timedelta(seconds=3)).isoformat()
        with self.database() as database:
            database.execute("UPDATE auth_tokens SET expires_at = ? WHERE token = ?", (soon, token))
        before = self.profile(token)[0]
        time.sleep(3.3)
        after = self.profile(token)[0]
        self.assertEqual((before, after), (200, 401))

    def test_t08_profiles_follow_their_own_account_and_role(self):
        teacher_email, teacher_token = self.new_session("teacher")
        student_email, student_token = self.new_session("student")
        self.assertEqual(self.profile(teacher_token)[1]["role"], "teacher")
        self.assertEqual(self.profile(student_token)[1]["role"], "student")
        self.assertNotEqual(self.profile(teacher_token)[1]["email"], self.profile(student_token)[1]["email"])

    # ------------------------------------------------------------ storage and integrity
    def test_o07_password_is_stored_as_salted_hash(self):
        email = self.email()
        self.assertEqual(self.register(email=email)[0], 201)
        stored = self.database().execute("SELECT password_hash FROM users WHERE email = ?", (email,)).fetchone()[0]
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))
        self.assertNotIn(PASSWORD, stored)

    def test_p03_simultaneous_duplicate_registrations_create_one_account(self):
        email = self.email("race")
        statuses = []
        lock = threading.Lock()

        def attempt():
            status, _ = self.register(email=email)
            with lock:
                statuses.append(status)

        threads = [threading.Thread(target=attempt) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(statuses), [201] + [409] * 7)
        count = self.database().execute("SELECT COUNT(*) FROM users WHERE email = ?", (email,)).fetchone()[0]
        self.assertEqual(count, 1)

    def test_p01_invalid_content_length_returns_400_on_auth_endpoints(self):
        """Issue #71: invalid lengths return the documented JSON error.

        No body is sent and the connection remains open while awaiting the
        response, so a negative length must not trigger an unbounded body read.
        """
        endpoints = ("/api/v1/auth/register", "/api/v1/auth/login")
        for endpoint in endpoints:
            for content_length in ("abc", "-1"):
                with self.subTest(endpoint=endpoint, content_length=content_length):
                    raw = (
                        f"POST {endpoint} HTTP/1.1\r\n"
                        "Host: x\r\n"
                        "Content-Type: application/json\r\n"
                        f"Content-Length: {content_length}\r\n"
                        "Connection: close\r\n\r\n"
                    )
                    connection = socket.create_connection(("127.0.0.1", self.port), timeout=5)
                    connection.settimeout(5)
                    try:
                        connection.sendall(raw.encode("ascii"))
                        received = bytearray()
                        while b"\r\n\r\n" not in received:
                            chunk = connection.recv(4096)
                            if not chunk:
                                self.fail("Server closed the connection without an HTTP response")
                            received.extend(chunk)

                        headers, body = bytes(received).split(b"\r\n\r\n", 1)
                        response_headers = {}
                        for line in headers.split(b"\r\n")[1:]:
                            name, value = line.decode("ascii").split(":", 1)
                            response_headers[name.lower()] = value.strip()
                        response_content_length = int(response_headers["content-length"])

                        while len(body) < response_content_length:
                            chunk = connection.recv(4096)
                            if not chunk:
                                self.fail("Server closed the connection before completing its JSON body")
                            body += chunk

                        status_code = headers.split(b"\r\n", 1)[0].split()[1]
                        self.assertEqual(status_code, b"400")
                        self.assertEqual(
                            json.loads(body[:response_content_length].decode("utf-8")),
                            {"code": "invalid_input", "message": "Geçersiz istek."},
                        )
                    finally:
                        connection.close()


if __name__ == "__main__":
    unittest.main()
