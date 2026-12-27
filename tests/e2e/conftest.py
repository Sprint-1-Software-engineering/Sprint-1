"""Fixtures for the browser end-to-end tests.

Target selection (the first one that applies):

* BASE_URL or --base-url: an already running app, normally the Docker Compose app started by
  tests/e2e/run_docker.sh or the final-tests workflow. The tests never start or stop it.
* nothing set: a throw-away local `python src/server.py` on a free port with a temporary
  SQLite file. That is a developer convenience; reports record which target was used.

A few tests need a clock that is "later" than the app's real one (an expired session, an expired
invitation). The app has no test hook for that and must not get one, so those tests edit the one
expiry value directly in the app's own SQLite database through `expire`. For Docker that edit runs
inside the app container (E2E_COMPOSE_PROJECT); locally it uses the temporary database file
(E2E_DATABASE_PATH is also accepted). Every other test uses only HTTP and the browser.
"""
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from urllib.parse import unquote, urlsplit
from contextlib import closing
from pathlib import Path

import pytest

from support import PASSWORD, Api  # noqa: F401  (PASSWORD re-exported for the tests)

ROOT = Path(__file__).resolve().parents[2]
LONG_AGO = "2000-01-01T00:00:00+00:00"

_CONTAINER_SCRIPT = (
    "import json, os, sqlite3, sys\n"
    "q = json.load(sys.stdin)\n"
    "c = sqlite3.connect(os.environ['TUTORBRIDGE_DATABASE_PATH'])\n"
    "n = c.execute(q['sql'], q['params']).rowcount\n"
    "c.commit()\n"
    "print(n)\n"
)


def pytest_addoption(parser):
    parser.addoption("--app-log", default=None, help="file that receives the local app's output")
    parser.addoption("--js-coverage-raw", default=None, help="write Chromium coverage for LCOV conversion")


@pytest.fixture(scope="session")
def js_coverage(request, target):
    output = request.config.getoption("--js-coverage-raw")
    if not output:
        yield None
        return
    records = []
    yield records
    if not records:
        raise RuntimeError("No application JavaScript coverage was collected")
    Path(output).write_text(json.dumps(records), encoding="utf-8")


@pytest.fixture
def new_context(new_context, js_coverage, target, browser_name):
    if js_coverage is None:
        yield new_context
        return
    if browser_name != "chromium":
        raise RuntimeError("JavaScript coverage requires Chromium")
    contexts = []
    origin = urlsplit(target.base_url)

    def create_context(**kwargs):
        context = new_context(**kwargs)
        pages = []
        original_close = context.close

        def capture(page):
            if page.url != "about:blank":
                raise RuntimeError("Cannot start JavaScript coverage before navigation")
            session = context.new_cdp_session(page)
            sources = {}
            errors = []

            def parsed(event):
                url = urlsplit(event["url"])
                if (url.scheme, url.netloc) != (origin.scheme, origin.netloc):
                    return
                relative = Path(unquote(url.path).lstrip("/"))
                source = (ROOT / "src" / relative).resolve()
                if source.suffix != ".js":
                    return
                if not source.is_relative_to(ROOT / "src") or not source.is_file():
                    errors.append(f"Unknown application JavaScript source: {event['url']}")
                    return
                text = session.send("Debugger.getScriptSource", {"scriptId": event["scriptId"]})["scriptSource"]
                if source.read_bytes().decode("utf-8") != text:
                    errors.append(f"Browser JavaScript differs from source: {source}")
                    return
                sources[event["scriptId"]] = (source.relative_to(ROOT).as_posix(), text)

            def take():
                for entry in session.send("Profiler.takePreciseCoverage")["result"]:
                    if entry["scriptId"] in sources and entry["functions"]:
                        path, text = sources[entry["scriptId"]]
                        js_coverage.append({"path": path, "source": text, "functions": entry["functions"]})

            session.on("Debugger.scriptParsed", parsed)
            session.send("Debugger.enable")
            session.send("Profiler.enable")
            session.send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})
            session.send("Page.enable")
            session.on("Page.frameStartedNavigating", lambda _: take())
            page.on("load", lambda _: take())
            pages.append((page, session, take, errors))

        def collect():
            while pages:
                page, session, take, errors = pages.pop()
                if page.is_closed():
                    raise RuntimeError("A page closed before JavaScript coverage was collected")
                take()
                session.send("Profiler.stopPreciseCoverage")
                session.detach()
                if errors:
                    raise RuntimeError("; ".join(errors))

        def close(*args, **kwargs):
            collect()
            return original_close(*args, **kwargs)

        context.on("page", capture)
        context.close = close
        contexts.append(collect)
        return context

    yield create_context
    for collect in contexts:
        collect()


class Target:
    def __init__(self, base_url, kind, database_path=None, compose_project=None):
        self.base_url = base_url.rstrip("/")
        self.kind = kind
        self.database_path = database_path
        self.compose_project = compose_project
        if compose_project:
            self.database_path = None       # never edit a host file for an app that runs in a container

    def execute(self, sql, params=()):
        """Run one UPDATE in the app's database and return the number of rows it changed."""
        if self.database_path:
            with closing(sqlite3.connect(self.database_path, timeout=10)) as database:
                changed = database.execute(sql, params).rowcount
                database.commit()
                return changed
        if self.compose_project:
            command = ["docker", "compose", "-p", self.compose_project, "-f", "compose.yaml",
                       "-f", "tests/e2e/compose.e2e.yaml", "exec", "-T", "app", "python", "-c", _CONTAINER_SCRIPT]
            done = subprocess.run(command, cwd=ROOT, input=json.dumps({"sql": sql, "params": list(params)}),
                                  capture_output=True, text=True, timeout=60)
            if done.returncode != 0:
                raise RuntimeError("database edit in the container failed: " + done.stderr.strip()[-400:])
            return int(done.stdout.strip().splitlines()[-1])
        raise RuntimeError("This test edits an expiry time in the app's database. Set E2E_COMPOSE_PROJECT "
                           "(Docker) or E2E_DATABASE_PATH (local file), or leave BASE_URL unset to use a local app.")

    def expire(self, kind, email):
        if kind == "session":
            sql = ("UPDATE auth_tokens SET expires_at = ? "
                   "WHERE user_id IN (SELECT id FROM users WHERE email = ?)")
        elif kind == "invitation":
            sql = "UPDATE invitations SET expires_at = ? WHERE student_email = ?"
        else:
            raise ValueError(kind)
        changed = self.execute(sql, (LONG_AGO, email))
        assert changed >= 1, f"no {kind} row found for the test account"


def database_override(environ):
    """Where expiry edits go for an external app: (database file, Compose project).

    A Compose project wins. If both variables were set, the HTTP requests go to the container, so the
    edit must go there too and never to a database file on the host."""
    compose_project = environ.get("E2E_COMPOSE_PROJECT")
    return (None if compose_project else environ.get("E2E_DATABASE_PATH")), compose_project


def wait_until_ready(base_url, seconds=90):
    deadline = time.monotonic() + seconds
    last = "no answer"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(base_url + "/workspace.html", timeout=3) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, OSError) as error:
            last = str(error)
        time.sleep(0.25)
    raise RuntimeError(f"The app at {base_url} was not ready after {seconds} s ({last}).")


def free_port():
    with closing(socket.socket()) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.fixture(scope="session")
def target(request):
    configured = os.environ.get("BASE_URL") or request.config.getoption("base_url", default=None)
    if configured:
        wait_until_ready(configured.rstrip("/"))
        database_path, compose_project = database_override(os.environ)
        yield Target(configured, "external", database_path, compose_project)
        return
    workdir = Path(tempfile.mkdtemp(prefix="tb-e2e-"))
    port = free_port()
    environment = dict(os.environ, TUTORBRIDGE_HOST="127.0.0.1", TUTORBRIDGE_PORT=str(port),
                       TUTORBRIDGE_DATABASE_PATH=str(workdir / "tutorbridge.db"), PYTHONUNBUFFERED="1")
    log_path = Path(request.config.getoption("--app-log") or workdir / "app.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "wb") as log:
        process = subprocess.Popen([sys.executable, str(ROOT / "src" / "server.py")], cwd=ROOT, env=environment,
                                   stdout=log, stderr=subprocess.STDOUT)
        try:
            wait_until_ready(f"http://127.0.0.1:{port}")
            yield Target(f"http://127.0.0.1:{port}", "local process", str(workdir / "tutorbridge.db"))
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
    shutil.rmtree(workdir, ignore_errors=True)


@pytest.fixture(scope="session")
def base_url(target):
    return target.base_url


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    # UTC and English keep datetime-local values and date text identical on every machine.
    return {**browser_context_args, "timezone_id": "UTC", "locale": "en-US", "accept_downloads": True,
            "viewport": {"width": 1280, "height": 900}}


@pytest.fixture(scope="session")
def api(target):
    return Api(target.base_url)


@pytest.fixture
def teacher(api):
    return api.register("teacher", "Teacher")


@pytest.fixture
def student(api):
    return api.register("student", "Student")


@pytest.fixture
def connected(api, teacher, student):
    api.connect(teacher, student)
    return teacher, student
