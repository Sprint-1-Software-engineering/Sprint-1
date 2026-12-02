"""Run explicitly on a candidate that includes invitation and static-asset support."""

import json
import tempfile
import threading
import unittest
from contextlib import closing
from functools import partial
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from src import server
from src.assignments import ROUTE
from test_assignments_api import sample_png


class CombinedAssignmentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        override = patch.object(server, "DATABASE_PATH", Path(temp.name) / "tutorbridge.db")
        override.start()
        self.addCleanup(override.stop)
        server.initialize_database()
        handler = partial(server.TutorBridgeHandler, directory=str(server.ROOT))
        app = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=app.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(app.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(app.shutdown)
        self.port = app.server_port

    def request(self, method, path, token=None, body=None, content_type="application/json"):
        headers = {"Content-Type": content_type}
        if token:
            headers["Authorization"] = "Bearer " + token
        if isinstance(body, dict):
            body = json.dumps(body)
        with closing(HTTPConnection("127.0.0.1", self.port, timeout=5)) as connection:
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            return response.status, response.read()

    def account(self, role, name):
        credentials = {"email": name + "@example.test", "password": "Synthetic-test-123"}
        status, body = self.request("POST", "/api/v1/auth/register",
                                    body=dict(credentials, name=name, role=role))
        self.assertEqual(status, 201, body)
        user = json.loads(body)
        status, body = self.request("POST", "/api/v1/auth/login", body=credentials)
        self.assertEqual(status, 200, body)
        return user, json.loads(body)["accessToken"]

    def test_invitation_acceptance_unlocks_assignment(self):
        teacher, teacher_token = self.account("teacher", "Tutor")
        student, student_token = self.account("student", "Learner")
        _, outsider_token = self.account("student", "Unrelated")
        status, body = self.request("POST", "/api/v1/invitations", teacher_token,
                                    {"studentEmail": student["email"]})
        self.assertEqual(status, 201, body)
        status, body = self.request("POST", "/api/v1/invitations/accept", student_token,
                                    {"code": json.loads(body)["code"]})
        self.assertEqual(status, 201, body)
        self.assertEqual(json.loads(body), {"teacherId": teacher["id"], "studentId": student["id"]})
        for path, token, identifier in (
            ("/api/v1/teachers/me/students", teacher_token, student["id"]),
            ("/api/v1/students/me/teachers", student_token, teacher["id"]),
        ):
            status, body = self.request("GET", path, token)
            self.assertEqual(status, 200, body)
            self.assertEqual([record["id"] for record in json.loads(body)["items"]], [identifier])
        image = sample_png()
        body = (b'--fixture\r\nContent-Disposition: form-data; name="studentId"\r\n\r\n'
                + student["id"].encode() +
                b'\r\n--fixture\r\nContent-Disposition: form-data; name="title"\r\n\r\nPractice'
                b'\r\n--fixture\r\nContent-Disposition: form-data; name="file"; filename="practice.png"'
                b'\r\nContent-Type: image/png\r\n\r\n' + image + b'\r\n--fixture--\r\n')
        status, body = self.request("POST", ROUTE, teacher_token, body,
                                    "multipart/form-data; boundary=fixture")
        self.assertEqual(status, 201, body)
        assignment = json.loads(body)
        detail = ROUTE + "/" + assignment["id"]
        status, body = self.request("GET", detail, student_token)
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body), assignment)
        self.assertEqual(self.request("GET", detail + "/file", student_token), (200, image))
        self.assertEqual(self.request("GET", detail, outsider_token)[0], 403)
        self.assertEqual(self.request("GET", detail + "/file", outsider_token)[0], 403)

    def test_workspace_and_private_paths_under_allowlist(self):
        for asset in ("workspace.html", "workspace.js", "workspace.css"):
            for method in ("GET", "HEAD"):
                with self.subTest(asset=asset, method=method):
                    self.assertEqual(self.request(method, "/" + asset)[0], 200)
        for private in ("assignments.py", "server.py", "data/tutorbridge.db", "../data/tutorbridge.db",
                        "workspace.html/../server.py", "private/sample.png"):
            for method in ("GET", "HEAD"):
                with self.subTest(private=private, method=method):
                    self.assertEqual(self.request(method, "/" + private)[0], 404)
