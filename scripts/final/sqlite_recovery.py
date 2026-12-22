"""Stream a consistent SQLite backup or restore into a stopped, empty data volume."""
import argparse
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile


def checked_database(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def verify(connection):
    if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite integrity check failed.")
    required = {"users", "relationships", "assignments"}
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not required <= tables:
        raise ValueError("Snapshot does not contain the TutorBridge schema.")


def backup(database):
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "backup.sqlite3"
        with closing(checked_database(database)) as source, closing(sqlite3.connect(snapshot)) as target:
            source.backup(target)
            verify(target)
        with snapshot.open("rb") as stream:
            shutil.copyfileobj(stream, sys.stdout.buffer)


def restore(database):
    # A new, stopped volume is required. Publish only a fully verified file.
    if any(database.with_name(database.name + suffix).exists() for suffix in ("", "-wal", "-shm", "-journal")):
        raise FileExistsError("Restore requires an empty data volume.")
    with tempfile.TemporaryDirectory(dir=database.parent) as directory:
        staged = Path(directory) / "restore.sqlite3"
        with staged.open("wb") as stream:
            shutil.copyfileobj(sys.stdin.buffer, stream)
            stream.flush()
            os.fsync(stream.fileno())
        staged.chmod(0o600)
        with closing(checked_database(staged)) as connection:
            verify(connection)
        os.link(staged, database)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("backup", "restore"))
    args = parser.parse_args()
    database = Path(os.environ.get("TUTORBRIDGE_DATABASE_PATH", "/app/data/tutorbridge.db"))
    try:
        (backup if args.operation == "backup" else restore)(database)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"{args.operation}: {error}\n")


if __name__ == "__main__":
    main()
