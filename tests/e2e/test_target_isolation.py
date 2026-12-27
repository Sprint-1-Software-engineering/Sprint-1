"""Checks of the test fixtures themselves (no browser): the expiry edit must follow the app under test.

If an app runs in a Docker Compose project, the edit must go into that container's database, never into a
database file on the host, even when E2E_DATABASE_PATH is also set in the shell.
"""
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

import conftest
from conftest import Target, database_override


def test_a_compose_project_wins_over_a_database_path():
    assert database_override({"E2E_COMPOSE_PROJECT": "tbe2e-1", "E2E_DATABASE_PATH": "/host/app.db"}) == (None, "tbe2e-1")
    assert database_override({"E2E_DATABASE_PATH": "/host/app.db"}) == ("/host/app.db", None)
    assert database_override({"E2E_COMPOSE_PROJECT": "tbe2e-1"}) == (None, "tbe2e-1")
    assert database_override({}) == (None, None)


def test_the_expiry_edit_goes_into_the_container_and_not_the_host_file_when_both_are_set():
    target = Target("http://127.0.0.1:1", "external", "/host/app.db", "tbe2e-1")
    assert target.database_path is None

    class Done:
        returncode, stdout, stderr = 0, "1\n", ""

    with patch.object(conftest.subprocess, "run", return_value=Done()) as docker, \
            patch.object(conftest.sqlite3, "connect", side_effect=AssertionError("the host database was opened")):
        assert target.execute("UPDATE auth_tokens SET expires_at = ?", ("2000",)) == 1
    command = docker.call_args.args[0]
    assert command[:5] == ["docker", "compose", "-p", "tbe2e-1", "-f"]
    assert "exec" in command and "tests/e2e/compose.e2e.yaml" in command


def test_a_local_database_file_is_edited_directly_when_no_project_is_set():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        path = str(Path(folder) / "app.db")
        connection = sqlite3.connect(path)
        connection.execute("CREATE TABLE t (v TEXT)")
        connection.execute("INSERT INTO t VALUES ('a')")
        connection.commit()
        connection.close()
        target = Target("http://127.0.0.1:1", "local process", path)
        with patch.object(conftest.subprocess, "run", side_effect=AssertionError("docker must not be used")):
            assert target.execute("UPDATE t SET v = ?", ("b",)) == 1
        check = sqlite3.connect(path)
        try:
            assert check.execute("SELECT v FROM t").fetchone() == ("b",)
        finally:
            check.close()


def test_an_edit_without_any_database_target_fails_loudly():
    with pytest.raises(RuntimeError, match="E2E_COMPOSE_PROJECT"):
        Target("http://127.0.0.1:1", "external").execute("UPDATE t SET v = 1")
