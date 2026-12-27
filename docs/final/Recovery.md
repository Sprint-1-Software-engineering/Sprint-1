# SQLite backup and restore

Use a shell that preserves binary streams (for example Bash). This backup contains
accounts, sessions, connections and original assignment bytes. Store it privately
outside the checkout and protect it as application data.

## Back up a running instance

```sh
umask 077
backup="$(mktemp "${TMPDIR:-/tmp}/tutorbridge-backup.XXXXXX")"
docker compose exec -T app python /app/tools/sqlite_recovery.py backup > "$backup"
```

Keep the file only if the command succeeds. The tool uses SQLite's online backup
API and checks the snapshot before emitting it. The snapshot includes committed
data across the database, including BLOBs. Avoid copying a live database file
directly because its sidecar files and main file may represent different states.

## Restore into a new, stopped project

Choose an unused project name. If you want to verify in the browser, stop the
original app with `docker compose down` first so the recovered app can bind
port 8000. Retain the original volume.

```sh
docker compose -p tutorbridge-recovery build app
docker compose -p tutorbridge-recovery run --rm --no-deps -T app \
  python /app/tools/sqlite_recovery.py restore < "$backup"
docker compose -p tutorbridge-recovery up --wait
```

The restore checks SQLite integrity and the expected schema, then installs the verified
file atomically. It requires an empty data volume and refuses to replace an existing
database or its sidecars. Verify using the original accounts and check connections and
a saved download. A snapshot includes session rows, so plan session invalidation
separately when restoring real data. Stop the rehearsal with
`docker compose -p tutorbridge-recovery down` to retain the restored data.

The CI rehearsal uses a small synthetic dataset and measures backup and restore
verification on its runner. Its timings do not establish production recovery objectives.

See the [host-port check](Docker-Port-Acceptance.md) for a separate test of
account persistence across recreation and a repeat of the backup command.
