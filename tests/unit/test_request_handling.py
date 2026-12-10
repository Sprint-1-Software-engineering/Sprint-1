"""Unit tests for body parsing, routing and session/role decisions (no HTTP, no SQLite)."""
import unittest
from unittest.mock import Mock, patch

from src import server

from .handler_support import BEARER, FIXED_NOW, STUDENT, TEACHER, ScriptedDatabase, make_handler, sent


class ReadJsonTests(unittest.TestCase):
    def test_returns_the_parsed_body_and_reads_only_content_length_bytes(self):
        handler = make_handler(raw=b'{"a": 1}EXTRA', headers={"Content-Length": "8"})
        self.assertEqual(handler.read_json(), {"a": 1})
        self.assertEqual(handler.rfile.read(), b"EXTRA")

    def test_non_object_json_is_returned_for_the_caller_to_reject(self):
        self.assertEqual(make_handler(raw=b"[1, 2]").read_json(), [1, 2])

    def test_missing_zero_negative_or_non_numeric_length_means_no_body(self):
        body = b'{"a": 1}'
        for label, headers in (("zero", {"Content-Length": "0"}), ("negative", {"Content-Length": "-1"}),
                               ("text", {"Content-Length": "abc"}), ("blank", {"Content-Length": ""})):
            with self.subTest(label):
                self.assertIsNone(make_handler(raw=body, headers=headers).read_json())
        handler = make_handler(raw=body)
        del handler.headers["Content-Length"]
        self.assertIsNone(handler.read_json())

    def test_malformed_json_or_invalid_utf8_means_no_body(self):
        for raw in (b"{", b"not json", b"\xff\xfe\x00", b'{"a": }'):
            with self.subTest(raw=raw):
                self.assertIsNone(make_handler(raw=raw).read_json())


class RoutingTests(unittest.TestCase):
    def routed(self, method, path):
        handler = make_handler(path=path)
        for name in ("register_user", "login_user", "create_availability", "delete_availability",
                     "get_current_user", "serve_static"):
            setattr(handler, name, Mock(name=name))
        getattr(handler, method)()
        return handler

    def test_post_routes_each_known_path_to_exactly_one_handler(self):
        expected = {"/api/v1/auth/register": "register_user", "/api/v1/auth/login": "login_user",
                    "/api/v1/availability": "create_availability"}
        for path, target in expected.items():
            with self.subTest(path=path):
                handler = self.routed("do_POST", path)
                for name in ("register_user", "login_user", "create_availability", "delete_availability"):
                    self.assertEqual(getattr(handler, name).call_count, 1 if name == target else 0, name)
                handler.send_response.assert_not_called()

    def test_post_ignores_the_query_string_when_routing(self):
        handler = self.routed("do_POST", "/api/v1/auth/login?x=1")
        handler.login_user.assert_called_once_with()

    def test_post_unknown_or_near_miss_path_is_a_json_404(self):
        for path in ("/", "/api/v1/auth/login/", "/api/v1/availability/extra", "/api/v1/auth", "/API/V1/AUTH/LOGIN"):
            with self.subTest(path=path):
                handler = self.routed("do_POST", path)
                self.assertEqual(sent(handler, 404)["code"], "not_found")
                self.assertEqual(handler.login_user.call_count + handler.register_user.call_count
                                 + handler.create_availability.call_count, 0)

    def test_delete_passes_the_id_after_the_availability_prefix(self):
        handler = self.routed("do_DELETE", "/api/v1/availability/abc")
        handler.delete_availability.assert_called_once_with("abc")

    def test_delete_with_an_empty_id_still_reaches_id_validation(self):
        handler = self.routed("do_DELETE", "/api/v1/availability/")
        handler.delete_availability.assert_called_once_with("")

    def test_delete_on_other_paths_is_a_json_404(self):
        for path in ("/api/v1/availability", "/api/v1/auth/login", "/"):
            with self.subTest(path=path):
                handler = self.routed("do_DELETE", path)
                self.assertEqual(sent(handler, 404)["code"], "not_found")
                handler.delete_availability.assert_not_called()

    def test_get_profile_path_is_handled_by_the_api_other_paths_fall_through_to_static(self):
        handler = self.routed("do_GET", "/api/v1/users/me?cache=0")
        handler.get_current_user.assert_called_once_with()
        other = self.routed("do_GET", "/login.html")
        other.get_current_user.assert_not_called()
        other.serve_static.assert_called_once_with("/login.html")

    def test_static_routes_reject_source_database_and_unknown_paths(self):
        for path in ("/server.py", "/../data/tutorbridge.db", "/data/tutorbridge.db", "/main_page.html"):
            with self.subTest(path=path):
                handler = make_handler(path=path)
                handler.serve_static(path)
                self.assertEqual(sent(handler, 404)["code"], "not_found")

    def test_head_uses_the_same_allowlist_as_get_and_never_writes_a_body(self):
        for path in ("/server.py", "/../data/tutorbridge.db", "/data/tutorbridge.db", "/main_page.html"):
            with self.subTest(path=path):
                handler = make_handler(path=path)
                handler.do_HEAD()
                names = {call.args[0] for call in handler.send_header.call_args_list}
                self.assertIn("Content-Length", names)
                self.assertEqual(handler.wfile.getvalue(), b"")

        handler = make_handler(path="/workspace.html")
        handler.do_HEAD()
        handler.send_response.assert_called_with(200)
        self.assertEqual(handler.wfile.getvalue(), b"")

    def test_options_preflight_is_an_empty_204_with_cors_headers(self):
        handler = make_handler()
        handler.do_OPTIONS()
        handler.send_response.assert_called_once_with(204)
        names = {call.args[0] for call in handler.send_header.call_args_list}
        self.assertTrue({"Access-Control-Allow-Methods", "Access-Control-Allow-Headers"} <= names)
        self.assertEqual(handler.wfile.getvalue(), b"")


class SendJsonTests(unittest.TestCase):
    def test_body_is_utf8_with_matching_content_length_and_no_store(self):
        handler = make_handler()
        handler.send_json(200, {"message": "Giriş yapın ğüşiöç"})
        body = handler.wfile.getvalue()
        self.assertEqual(body.decode("utf-8"), '{"message": "Giriş yapın ğüşiöç"}')
        headers = {call.args[0]: call.args[1] for call in handler.send_header.call_args_list}
        self.assertEqual(headers["Content-Length"], str(len(body)))
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertTrue(headers["Content-Type"].startswith("application/json"))


class SessionDecisionTests(unittest.TestCase):
    """Session checks observed through GET /users/me, the public entry point to the session lookup."""

    def profile_request(self, authorization, user=None):
        handler = make_handler(headers={} if authorization is None else {"Authorization": authorization})
        database = ScriptedDatabase(user=user)
        with (patch.object(server, "connect_database", return_value=database.connection) as connect,
              patch.object(server, "utc_now", return_value=FIXED_NOW)):
            handler.get_current_user()
        return handler, database, connect

    def test_malformed_credentials_are_401_without_touching_the_database(self):
        for header in (None, "", "Bearer", "Bearer ", "Basic abc", "Token abc", "abc"):
            with self.subTest(header=header):
                handler, _, connect = self.profile_request(header, user=TEACHER)
                self.assertEqual(sent(handler, 401)["code"], "unauthorized")
                connect.assert_not_called()

    def test_scheme_is_case_insensitive_and_the_token_is_passed_unchanged(self):
        handler, database, _ = self.profile_request("bEaReR Opaque-Token_1", user=TEACHER)
        self.assertEqual(sent(handler, 200), TEACHER)
        self.assertEqual(database.statements[0][1][0], "Opaque-Token_1")

    def test_expiry_is_compared_with_the_server_clock_and_is_exclusive(self):
        # AC-02.3: the session is invalid at its expiry time, so only expires_at > now may match.
        _, database, _ = self.profile_request("Bearer t", user=TEACHER)
        sql, params = database.statements[0]
        self.assertIn("auth_tokens.expires_at > ?", sql)
        self.assertEqual(params, ("t", FIXED_NOW.isoformat()))

    def test_unknown_or_expired_token_is_401_with_the_same_code(self):
        handler, _, _ = self.profile_request("Bearer unknown", user=None)
        self.assertEqual(sent(handler, 401)["code"], "unauthorized")

    def test_session_query_selects_only_public_profile_columns(self):
        _, database, _ = self.profile_request("Bearer t", user=TEACHER)
        sql = database.statements[0][0]
        self.assertIn("SELECT users.id, users.name, users.email, users.role", sql)
        self.assertNotIn("password_hash", sql)


class AvailabilityRoleTests(unittest.TestCase):
    def teacher_id_for(self, user):
        handler = make_handler(headers=BEARER)
        database = ScriptedDatabase(user=user)
        with patch.object(server, "connect_database", return_value=database.connection):
            return handler, handler.availability_teacher()

    def test_teacher_session_yields_the_teacher_id(self):
        handler, teacher_id = self.teacher_id_for(TEACHER)
        self.assertEqual(teacher_id, TEACHER["id"])
        handler.send_response.assert_not_called()

    def test_student_session_is_403_forbidden(self):
        handler, teacher_id = self.teacher_id_for(STUDENT)
        self.assertIsNone(teacher_id)
        self.assertEqual(sent(handler, 403)["code"], "forbidden")

    def test_unknown_session_is_a_single_401(self):
        handler, teacher_id = self.teacher_id_for(None)
        self.assertIsNone(teacher_id)
        self.assertEqual(sent(handler, 401)["code"], "unauthorized")


if __name__ == "__main__":
    unittest.main()
