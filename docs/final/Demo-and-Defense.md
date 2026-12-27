# Final live demo and architectural defense runbook

Prepared by Toprak Daldal, 16 December 2026; [#116](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/116).
Status: planned runbook, **no final rehearsal or jury performance recorded**.
The process task has moved from Arda to Toprak. Jury date, allotted duration and speaker
order must be confirmed; 27 December is the supplied submission deadline, not an announced
jury appointment. Adapt the sequence below to the actual allotted time.

## Before the demonstration

1. Freeze the reviewed candidate SHA. Ensure reports/diagrams identify that source and
   the actual product-owner [Acceptance Checklist](Acceptance-Checklist.md) is executed.
2. Use Berke's reviewed Docker/run instructions and a clearly disposable demo project/volume.
   Confirm Docker is running and the host port is available. Do not assume a product start
   command is implemented merely because the proposed command is `docker compose up --build`.
3. Prepare separate teacher/student browser profiles or isolated contexts; same-origin tabs
   share storage. Use synthetic accounts/files and future offset-aware slots. Confirm file
   upload/download with a small known hash. Keep tokens and invitation codes out of evidence.
4. Keep the exact release checkout/image, documentation, test artifacts and actual Sonar
   exports locally available. These are evidence/fallback references, not a substitute for
   the required live product demo or real scan.
5. Rehearse real start, restart/persistence and consistent backup/restore using the actual
   tested recovery instructions. Never wipe a live volume or improvise destructive cleanup.

## Demonstration sequence

| Step | Driver / explanation lead | Observable result |
| --- | --- | --- |
| Clean start | Berke | One documented product Docker/Compose command; real readiness and app URL |
| Product problem and scope | Toprak | Existing tutor/student coordination; explicit first-release boundary |
| Accounts and invitation | Toprak with Kemal | Real matching-role login, teacher creates code, intended student accepts, own connections visible |
| Lesson flow | Kemal; Mehmet explains backend | Future slot, student request, teacher decision; both calendars agree |
| Cancellation/error | Kemal; Berke explains own cancellation contribution | Participant-before-start cancellation and clear rejected/terminal outcomes; no duplicate action |
| Assignment | Kemal | Teacher shares valid file; recipient opens protected detail/download; actual saved bytes/hash |
| Data/recovery | Berke | Restart/recreate preserves data; show actual consistent-backup/restore evidence and limits |
| Architecture | Mehmet | Current C4/UML/DB/deployment and actual transaction/auth decisions match code |
| Quality evidence | Berat; Mehmet for Sonar | Exact-SHA automated integration/E2E/coverage and real scan/debt/gate results |
| Traceability and individual evidence | Toprak; each actual contributor | One FR->AC->code->test->PR chain and personally explained work |

Time-bound/negative/concurrency cases may be shown through the actual automated reports
when a live setup cannot safely reproduce them in the allotted slot. Do not represent a
recorded or injected test as the just-demonstrated live behavior. Product scope excludes
AI/parents/payments/marketplace/OBS, integrated video/chat and student homework submission.

## Individual defense preparation

| Member | Own work to show | Questions to answer accurately |
| --- | --- | --- |
| Toprak | Invitation/connection #95; acceptance/process #115 and current backlog | How does FR-04 reach an AC, handler, test and PR? Why hash invitation codes and consume atomically? What is still unaccepted? |
| Mehmet | Booking/availability #104/#106; final architecture/Sonar when actually published | What runs in each component? Why SQLite/BLOB and serialized transactions? What is the token/IP-limiter scope? How was Sonar debt measured and which findings remain? |
| Berke | Availability/cancellation #98/#110; final Docker/CI/recovery when published | What differs between container bind and browser URL? Where does SQLite persist? Why is the backup consistent, and how was restore verified? |
| Berat | Unit/QA #101/#105; final automated suite when published | Unit vs integration vs E2E? Which production files are in coverage? What is mocked, how does a failing case fail, and which SHA was tested? |
| Kemal | Assignment/workspace #99/#108; final UI readiness when published | How are requests authenticated? How do role/error/hidden states behave? Why disable competing actions and not replay a successful write after refresh failure? |
| Arda | No authored work verified in this snapshot | Process preparation is Toprak's takeover, not Arda's work. Add only actual personally performed evidence if supplied; do not rehearse another member's work as authored contribution. |

Existing implementation: opaque database-backed one-hour bearer tokens, not JWT;
passwords use salted PBKDF2; private detail and download each require authorization.
Login replaces the account's previous session. Teacher conflicts are protected; no new
cross-teacher student-clash guarantee is added. Local HTTP/SQLite and process-memory
throttling have limits; do not claim a production-security or performance certification.
Each member must verify explanations against their actual current code and demonstrate
understanding themselves. Reading a generated script alone is not architectural defense.

## Planned rehearsal and actual record

Suggested internal target: 24 December, subject to availability and the announced jury slot.
This is not a scheduled event, attendance record or completed rehearsal.

| Actual rehearsal field | Value |
| --- | --- |
| Date/time, duration/limit, attendees and real speakers | Not performed / unknown |
| Product SHA/image, host and volume | Pending |
| Clean start/readiness and primary-journey outcome | Pending |
| Restart/persistence and recovery outcome | Pending |
| Failure/blocked step, actual defect link, owner and retest | Pending |
| Questions not answered and assigned preparation | Pending |

When a live step fails, state what failed and preserve its evidence. Use only the reviewed
restart/recovery procedure with the agreed disposable data. A screenshot/report fallback
must be labeled; it does not turn a failing live product into a passed demonstration.
