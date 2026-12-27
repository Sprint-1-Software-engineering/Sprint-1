# TutorBridge in Docker

From a clean checkout, with Docker Engine running and Docker Compose v2 installed:

```sh
docker compose up --build
```

Open [TutorBridge sign-in](http://127.0.0.1:8000/login.html). Register a synthetic
teacher and student when rehearsing. The live workspace is at
`http://127.0.0.1:8000/workspace.html` and needs an active session.
The first build pulls the base image. Port 8000 must be available.

## Alternate host port for a disposable run

Use Compose v2.24.4 or later and an unused project name. The existing E2E override
replaces the published host port.

```sh
TB_E2E_PORT=18080 docker compose -p tutorbridge-port-check \
  -f compose.yaml -f tests/e2e/compose.e2e.yaml up --build --wait
```

Open [sign-in on port 18080](http://127.0.0.1:18080/login.html). See
[Docker host-port acceptance](Docker-Port-Acceptance.md) for the two-port evidence
and the project-specific cleanup command.

## Runtime contract

| Item | Value |
|---|---|
| Compose service | `app` |
| Application URL | `http://127.0.0.1:8000` |
| `TUTORBRIDGE_HOST` | `0.0.0.0` in the container; direct Python startup defaults to `127.0.0.1` |
| `TUTORBRIDGE_PORT` | `8000` in both modes by default |
| `TUTORBRIDGE_DATABASE_PATH` | `/app/data/tutorbridge.db` in Compose; direct Python startup uses `data/tutorbridge.db` in the checkout |
| Persistent volume | Compose key `tutorbridge-data`, mounted at `/app/data` |
| Runtime user | UID/GID `10001:10001` |

Host publishing is loopback-only. Root filesystem writes are disabled, with temporary
space at `/tmp` and a writable data volume. SQLite holds assignment bytes alongside
accounts and relationships. Use `docker compose down` to stop and retain the data.
The host's direct-Python database and the Compose database are separate. Use a single
app container for this local SQLite setup.

## Verification

`bash scripts/final/container-smoke.sh` requires Docker Compose v2.24.4 or later
for its test override. It builds and starts in an isolated project with host ports
removed, runs real HTTP requests inside the app container, recreates that container
and checks the same users, relationship and file again. It then restores a live
SQLite snapshot into a separate empty test project and repeats the checks. A CI
artifact records the tested commit, image size, backup/restore timings and logs
on failure. The temporary project volumes are removed on exit.
See [backup and restore](Recovery.md) and the
[Final Docker workflow](../../.github/workflows/final-docker.yml).
