"""Run within the app container. Fixture state contains only synthetic IDs."""
import base64
from contextlib import closing
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import sys

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
)
PASSWORD = "Synthetic-Compose-test-123"


def request(method, path, expected, *, token=None, data=None, headers=None):
    headers = dict(headers or {})
    if isinstance(data, dict):
        data = json.dumps(data)
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with closing(HTTPConnection("127.0.0.1", 8000, timeout=5)) as client:
        client.request(method, path, data, headers)
        response = client.getresponse()
        body = response.read()
        if response.status != expected:
            raise RuntimeError(f"{method} {path}: expected {expected}, received {response.status}")
        return json.loads(body) if "application/json" in response.headers.get("Content-Type", "") else body


def credentials(role):
    return {"email": f"{role}@container-smoke.example.test", "password": PASSWORD}


def login(role):
    return request("POST", "/api/v1/auth/login", 200, data=credentials(role))["accessToken"]


def run(phase):
    assert os.getuid() == 10001, "unexpected container UID"
    database = Path(os.environ["TUTORBRIDGE_DATABASE_PATH"])
    assert database.is_file() and database.stat().st_uid == os.getuid()
    for path in ("/login.html", "/workspace.html", "/workspace.js"):
        request("GET", path, 200)
    for path in ("/server.py", "/assignments.py", "/data/tutorbridge.db", "/.env", "/.git/config"):
        request("GET", path, 404)
    for path in ("/app/.env", "/app/.git", "/app/tests", "/app/.venv"):
        assert not Path(path).exists(), f"unexpected image path: {path}"

    if phase == "seed":
        users = {
            role: request("POST", "/api/v1/auth/register", 201,
                          data=dict(credentials(role), name=f"Smoke {role}", role=role))["id"]
            for role in ("teacher", "student")
        }
    else:
        users = json.load(sys.stdin)

    teacher, student = login("teacher"), login("student")
    if phase == "seed":
        invite = request("POST", "/api/v1/invitations", 201, token=teacher,
                         data={"studentEmail": credentials("student")["email"]})
        request("POST", "/api/v1/invitations/accept", 201, token=student, data={"code": invite["code"]})
        data = (
            b'--smoke\r\nContent-Disposition: form-data; name="studentId"\r\n\r\n'
            + users["student"].encode("ascii")
            + b'\r\n--smoke\r\nContent-Disposition: form-data; name="title"\r\n\r\nCompose smoke'
            + b'\r\n--smoke\r\nContent-Disposition: form-data; name="file"; filename="fixture.png"'
            + b'\r\nContent-Type: image/png\r\n\r\n' + PNG + b'\r\n--smoke--\r\n'
        )
        assignment = request("POST", "/api/v1/assignments", 201, token=teacher, data=data,
                             headers={"Content-Type": "multipart/form-data; boundary=smoke"})
        users["assignment"] = assignment["id"]

    for role, token in (("teacher", teacher), ("student", student)):
        profile = request("GET", "/api/v1/users/me", 200, token=token)
        assert (profile["id"], profile["role"]) == (users[role], role)
    for path, token, role in (("/api/v1/teachers/me/students", teacher, "student"),
                              ("/api/v1/students/me/teachers", student, "teacher")):
        contacts = request("GET", path, 200, token=token)
        assert [row["id"] for row in contacts["items"]] == [users[role]]
    item = "/api/v1/assignments/" + users["assignment"]
    details = request("GET", item, 200, token=student)
    assert details["id"] == users["assignment"]
    assert request("GET", item + "/file", 200, token=student) == PNG
    request("GET", item + "/file", 401)
    print(f"{phase}: verified non-root writes, accounts, connection, exact file bytes and private paths", file=sys.stderr)
    if phase == "seed":
        print(json.dumps(users))


if __name__ == "__main__":
    run(sys.argv[1])
