# Final TutorBridge Architecture

Status: this document describes the implemented Sprint 3/final code at `9513ef24a969ae9017b74c41456ca709af447ddf` and its remaining deployment blockers. It replaces proposal language in the Sprint 2 architecture document for final delivery; the Sprint 2 proposal remains a dated design record.

## 1. Runtime and boundary

TutorBridge is a single process containing a Python standard-library `ThreadingHTTPServer`, HTML/CSS/JavaScript browser assets, domain handlers and SQLite persistence. It is not a microservice system and does not use JWT, an external file store or server-side logout. The browser receives an opaque bearer token. Local startup is `python src/server.py`; the server binds `127.0.0.1:8000` unless Berke's separately owned environment contract is integrated.

The live English entry point is the workspace. The older dashboard HTML remains sample or legacy UI and is not the core journey.

## 2. C4 context

![TutorBridge system context](diagrams/context.svg)

Editable source: [context.mmd](diagrams/context.mmd).

## 3. C4 container

![TutorBridge containers](diagrams/container.svg)

Editable source: [container.mmd](diagrams/container.mmd).

SQLite stores account, token, invitation, relationship, availability, booking and assignment metadata. Assignment file bytes are stored in the `content` column of the existing `assignments` table, not in a separate storage container or public static directory. The API streams authorized BLOB content as a download.

## 4. C4 component

![TutorBridge components](diagrams/component.svg)

Editable source: [component.mmd](diagrams/component.mmd).

`TutorBridgeHandler` owns routing and HTTP responses. Account/session and connection/scheduling logic are in `src/server.py`; assignment upload, detail and download logic are in `src/assignments.py`. The assignment module uses the shared production authentication guard.

## 5. Domain model

![TutorBridge domain model](diagrams/domain.svg)

Editable source: [domain.mmd](diagrams/domain.mmd).

`users` stores normalized email, role and PBKDF2-HMAC-SHA256 password hash. `auth_tokens` stores opaque token, user and expiry. `invitations` stores a SHA-256 code hash and one-time consumption timestamp; `relationships` is the teacher/student pair. `availability` can be soft-deleted. `bookings` has `pending`, `approved`, `rejected` or `cancelled` status. `assignments` stores owner IDs, metadata and a valid supported file up to 10 MiB in a SQLite `BLOB`.

## 6. Authentication and invitation

Registration validates role and identity fields. Login normalizes email, performs a dummy hash when the account is unknown, and issues a random bearer token valid for one hour. A login limiter keeps failures by normalized email plus actual client IP. Its dictionaries are process-local, protected by a lock and cleared on successful login or throttle expiry. They reset with process restart and are not shared across container replicas.

Teacher invitations are email-bound and expire after seven days. Acceptance verifies the stored code hash, intended email, expiry and consumed state inside a transaction, then inserts the relationship and marks the invitation consumed. The implemented code does not send email; the teacher communicates the code out of band.

## 7. Booking decisions

A student creates a pending booking only for a future undeleted connected teacher slot. `BEGIN IMMEDIATE` serializes the write decision. The owning teacher may approve or reject only pending bookings; participant identity is checked separately for cancellation.

Before approval, the server verifies the availability interval and executes an overlap query for all approved bookings with an overlapping interval. Adjacency is allowed because it uses strict `<`/`>` interval boundaries. Pending and rejected bookings do not reserve the slot. A participant can cancel only pending or approved bookings before `start_time`; terminal and started bookings are rejected.

## 8. Protected assignments

Upload validates `multipart/form-data`, a single valid `Content-Length`, required fields, title/instruction lengths and PDF/JPEG/PNG content. Files are at most 10 MiB. The teacher must be connected to the selected student. Metadata and BLOB are inserted in the SQLite transaction.

Detail and file routes first authenticate and derive role/identity from the bearer token. The route checks that the assignment's teacher or student ID matches the caller. A file download is not public and uses `blobopen`, `no-store`, `X-Content-Type-Options: nosniff` and the stored media type.

## 9. Deployment and recovery

The product has a single-instance Docker Compose configuration. `Dockerfile` builds from `python:3.12-slim`, runs as UID/GID `10001:10001`, and copies the SQLite recovery utility into the image. `compose.yaml` sets `TUTORBRIDGE_HOST=0.0.0.0`, port `8000` and database path `/app/data/tutorbridge.db`; it publishes the app only on host loopback (`127.0.0.1:8000`), persists `/app/data` in the `tutorbridge-data` named volume, makes the root filesystem read-only, provides `/tmp` as tmpfs, drops Linux capabilities, disables privilege escalation and checks `/workspace.html` for health. Start it with `docker compose up --build`. Direct Python startup remains a separate mode with its own checkout database; the Compose and direct-Python databases are not shared.

The SQLite database contains assignment BLOBs, so the database snapshot preserves both metadata and file bytes. For a running container, `scripts/final/sqlite_recovery.py backup` uses SQLite's online backup API, checks integrity, and streams a snapshot; do not copy the open database file directly. Restore into a new, stopped project with an empty volume: the utility verifies integrity and the expected schema, then installs the file atomically and refuses to replace existing database files or sidecars. The Docker smoke/CI rehearsal recreates the container and checks persistence and recovery with synthetic data. Its results do not establish production recovery objectives. See [Docker run instructions](Docker-and-Run.md) and [SQLite recovery](Recovery.md).

This is a local, single-instance deployment, not an internet production guarantee. The app has no multi-instance state, HTTPS termination or hosted secret-management layer; those remain production infrastructure work.

## 10. Sequence views

- [Booking request and approval](diagrams/booking-sequence.mmd)
- [Protected assignment upload and download](diagrams/assignment-sequence.mmd)

## 11. Architecture risks

- The standard-library server and process-local login limiter are suitable for a controlled local demo, not horizontal deployment.
- SQLite is a single-writer database; the Compose named volume and recovery procedure support one app instance, not shared multi-instance state.
- The one-hour opaque session has no logout/revocation endpoint, though successful login replaces prior tokens and expiry is enforced.
- Invitations require out-of-band code delivery.
- Assignment size and database backup/recovery are bounded by SQLite and the available persistent volume.
- Password/identifier throttling, HTTPS and hosted secret/backup operations require production infrastructure work.
