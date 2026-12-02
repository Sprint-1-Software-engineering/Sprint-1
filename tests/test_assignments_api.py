import json
import struct
import tempfile
import threading
import unittest
import uuid
import zlib
from contextlib import closing
from datetime import timedelta
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from src import server
from src.assignments import MAX_FILE, ROUTE


def sample_png(compressed=None):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0\xff\x00\x00") if compressed is None else compressed)
            + chunk(b"IEND", b""))


class AssignmentApiTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        override = patch.object(server, "DATABASE_PATH", Path(temporary.name) / "db.sqlite")
        override.start()
        self.addCleanup(override.stop)
        server.initialize_database()
        self.ids = {name: str(uuid.uuid4()) for name in ("teacher", "student", "outsider", "other-teacher")}
        now = server.utc_now()
        password_hash = server.hash_password("Synthetic-test-123")
        with closing(server.connect_database()) as database, database:
            for name, user in self.ids.items():
                role = "teacher" if name.endswith("teacher") else "student"
                database.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?, ?)",
                                 (user, name, name + "@example.test", password_hash, role, now.isoformat()))
                database.execute("INSERT INTO auth_tokens VALUES (?, ?, ?)",
                                 (name, user, (now + timedelta(hours=1)).isoformat()))
        app = ThreadingHTTPServer(("127.0.0.1", 0), server.TutorBridgeHandler)
        worker = threading.Thread(target=app.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(app.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(app.shutdown)
        self.port = app.server_port

    def connect_student(self):
        # The unmerged invitation dependency owns this table in production.
        with closing(server.connect_database()) as database, database:
            database.execute("CREATE TABLE IF NOT EXISTS relationships "
                             "(teacher_id TEXT, student_id TEXT, PRIMARY KEY (teacher_id, student_id))")
            database.execute("INSERT INTO relationships VALUES (?, ?)", (self.ids["teacher"], self.ids["student"]))

    def request(self, method, path, actor=None, data=None, headers=None):
        headers = dict(headers or {})
        if actor:
            headers["Authorization"] = "Bearer " + actor
        with closing(HTTPConnection("127.0.0.1", self.port, timeout=10)) as connection:
            connection.request(method, path, body=data, headers=headers)
            response = connection.getresponse()
            body = response.read()
            return response.status, response.headers, body

    def upload(self, actor="teacher", student=None, data=None):
        data = sample_png() if data is None else data
        body = (
            b'--test\r\nContent-Disposition: form-data; name="studentId"\r\n\r\n'
            + (student or self.ids["student"]).encode() +
            b'\r\n--test\r\nContent-Disposition: form-data; name="title"\r\n\r\nPractice'
            b'\r\n--test\r\nContent-Disposition: form-data; name="file"; filename="../work.pdf"'
            b'\r\nContent-Type: application/pdf\r\n\r\n' + data + b'\r\n--test--\r\n'
        )
        return self.request("POST", ROUTE, actor, body, {"Content-Type": "multipart/form-data; boundary=test"})

    def test_upload_list_detail_and_real_download(self):
        self.connect_student()
        tokens = {}
        for actor in ("teacher", "student"):
            request = json.dumps({"email": actor + "@example.test", "password": "Synthetic-test-123"})
            status, _, payload = self.request(
                "POST", "/api/v1/auth/login", data=request, headers={"Content-Type": "application/json"}
            )
            self.assertEqual(status, 200)
            tokens[actor] = json.loads(payload)["accessToken"]
        status, _, body = self.upload(actor=tokens["teacher"])
        self.assertEqual(status, 201, body)
        item = json.loads(body)
        self.assertEqual((item["fileName"], item["mediaType"]), ("work.png", "image/png"))
        self.assertEqual(item["sizeBytes"], len(sample_png()))
        path = ROUTE + "/" + item["id"]
        for actor in tokens.values():
            self.assertEqual(json.loads(self.request("GET", ROUTE, actor)[2]), {"items": [item]})
            self.assertEqual(json.loads(self.request("GET", path, actor)[2]), item)
            status, headers, content = self.request("GET", path + "/file", actor)
            self.assertEqual(status, 200)
            self.assertEqual(headers["Content-Disposition"], 'attachment; filename="work.png"')
            self.assertEqual(content, sample_png())
        for actor in ("outsider", "other-teacher"):
            self.assertEqual(json.loads(self.request("GET", ROUTE, actor)[2]), {"items": []})
            for suffix in ("", "/file"):
                status, _, response = self.request("GET", path + suffix, actor)
                self.assertEqual(status, 403)
                self.assertNotIn(b"Practice", response)
        self.assertEqual(self.request("GET", path + "/file")[0], 401)

    def test_creation_failures(self):
        self.connect_student()
        self.assertEqual(self.upload(actor="student")[0], 403)
        self.assertEqual(self.upload(student=self.ids["outsider"])[0], 403)
        self.assertEqual(self.upload(student=str(uuid.uuid4()))[0], 404)
        self.assertEqual(self.upload(student="wrong")[0], 400)
        self.assertEqual(self.upload(data=b"not a PDF")[0], 415)
        self.assertEqual(self.upload(data=sample_png()[:-1])[0], 415)
        self.assertEqual(self.upload(data=b"x" * (MAX_FILE + 1))[0], 413)
        self.assertEqual(json.loads(self.request("GET", ROUTE, "teacher")[2]), {"items": []})

    def test_missing_relationship_service(self):
        with closing(server.connect_database()) as database, database:
            database.execute("DROP TABLE IF EXISTS relationships")
        self.assertEqual(self.upload()[0], 503)

    def test_rejects_invalid_png_image_data(self):
        self.connect_student()
        for data in (b"not-zlib-data", zlib.compress(b"\x05\x00\x00\x00"),
                     zlib.compress(b"\0" * 65536), zlib.compress(b"\0\xff\x00\x00")[:-1]):
            with self.subTest(data=data[:16]):
                self.assertEqual(self.upload(data=sample_png(data))[0], 415)

    def test_detail_validates_identifier(self):
        self.assertEqual(self.request("GET", ROUTE + "/not-uuid", "teacher")[0], 400)
        self.assertEqual(self.request("GET", ROUTE + "/" + str(uuid.uuid4()), "teacher")[0], 404)
