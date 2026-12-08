# Sprint 3 - Working MVP

Planning baseline: 1 December 2026. Deadline: 14 December 2026.
Owner: Toprak Daldal. Suggested work sequence; peer acceptance is not claimed.

## Required evidence

The Sprint 3 Teams announcement supplied on 1 December requires:

1. A working first MVP demonstrating the core functionality.
2. An automated GitHub Actions CI pipeline.
3. Automated unit tests with at least 50% code coverage.

Include team information, repository URL, the submitted release/tag, named responsibilities,
Issue/PR links, test reports, CI results, technical documents and a working/deployed-system
link where applicable. Preserve all Git history. Sprint 3 is worth 25%.
The semester specification's Sprint 3 row agrees with these requirements. Its one-command
Docker deployment and SonarQube deliverables belong to the final submission; preparing them
early is useful but does not replace this sprint's MVP and coverage evidence.

Repository: https://github.com/Sprint-1-Software-engineering/Sprint-1

## Starting point

Sprint 2 is frozen at `v0.2.0-sprint2`. Do not move that tag.
The integrated runtime has registration, login and own-profile retrieval. The Figma prototype
is a design reference, not evidence that lesson and homework APIs run.

On 1 December, Mehmet's PRs [#91](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/91)
(form accessibility), [#92](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/92)
(static asset allowlist), [#93](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/93)
(login attempt limiting) and [#94](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/94)
(role-aware entry) are open. Automated checks pass, but no peer reviews are recorded.
That observation is not a code-review approval. Review the latest heads, resolve any overlap,
and rerun combined tests before merging. Review the new throttling policy against the contract.

## Small increments

| Order | Working increment | Existing requirements | Suggested lead and support |
|---|---|---|---|
| 1 | Teacher creates a code; the addressed student accepts it; each sees only their own connections. | FR-03..05; Issues #17..19, #31..33 | Toprak: API and acceptance criteria. Kemal: screens. |
| 2 | Teacher publishes slots; connected student views and requests a slot; teacher approves/rejects; participants view/cancel lessons. | FR-06..12; Issues #20..26, #34..40 | Mehmet: domain API and transactions. Berke: availability/cancellation tasks. Kemal: UI. |
| 3 | Teacher shares a valid file with a connected student; student sees details and downloads it through authorization checks. | FR-13..14; Issues #27..28, #41..42 | Kemal: UI and assignment task; Mehmet: backend review/integration. |
| Throughout | Unit tests, API regressions, measured coverage and CI reports. | Sprint 3 quality requirement; current NFR/test plan | Berat: test design and independent verification. Berke: CI and saved artifacts. |
| Before delivery | Fresh-start demo, current traceability/contributions, reviewed release and submission evidence. | All implemented stories | Toprak coordinates; everyone verifies and records their own work. |

These are proposed work packages, not a record of completed work or a reassignment already
accepted by teammates. Keep the canonical [team/RACI](../Team-Members-and-RACI.md) and
[backlog](../Initial-Product-Backlog.md) as the starting responsibility records.
Work completed by Toprak must be credited to Toprak, including any taken-over work.

Suggested pacing: accounts/connections on 1-4 December; lessons on 5-8 December; homework on
9-10 December; full-journey checks and coverage gaps on 11-12 December; reviewed release and
submission on 13-14 December. These dates are planning targets, not promises from teammates.

## First increment in this branch

- Implemented API: `POST /api/v1/invitations`, `POST /api/v1/invitations/accept`,
  `GET /api/v1/teachers/me/students`, `GET /api/v1/students/me/teachers`.
- SQLite migrations are additive. Existing accounts remain intact.
- Codes are random, email-bound, stored as SHA-256 digests and expire after seven days.
  Consumption and relationship creation share one write transaction.
- Role and authentication checks precede domain access. Lists contain only the caller's
  connections, sorted by name with a 200-item cap and no password/session fields.
- Several unused invitations for a pair can coexist; once connected, creation/acceptance
  of another invitation returns 409. This follows the current contract without adding a
  new pending-invitation policy.
- UI integration is **not implemented** in this branch. FR-03..05 are not closed as full
  user-facing stories. No automatic email is sent.

Focused check: `python -m unittest discover -s tests -p test_connections_api.py -v`.
The 13 new tests comprise eleven HTTP/SQLite integration tests and two email-validation unit
tests. They cover expiry boundaries, ownership, malformed requests, replay, simultaneous
acceptance, persisted rows after schema reinitialization, sorting and the list cap.
They are not a browser test or a measured unit-coverage result.

Local verification on 1 December 2026: all 55 tests in `python -m unittest discover -s tests -v`
passed on macOS / Python 3.14.5. Sprint 1 contract checks, Sprint 2 document checks and
`git diff --check` also passed. GitHub CI results must be checked separately on the PR head.

Integration follow-up on 1 December: PR #98 was independently reviewed, passed all 49 tests
and was merged into develop. The PR #95 branch then incorporated that reviewed availability
code without rewriting history. Shared session lookup and both route/schema sets were
preserved. The combined suite passed 62 tests, including registration/login, invitation
acceptance and availability creation/deletion through the same authenticated accounts.
PR #95 still needs independent review of its latest head before merging.

Historical 1 December baseline: PR #97 added the unit-only CI gate but measured 23.63%,
below the required 50%. By 8 December its own-head result is 65.20%; the newer combined
measurements and remaining gates are in the [8 December audit](Delivery-Audit-2026-12-08.md).
Individual PR results and passing-test counts do not establish final integrated coverage.

Database lifecycle follow-up on 2 December: a Windows combined run reported that the
connection tests could not remove their temporary SQLite database. Registration and login
used SQLite transaction contexts without explicitly closing their handles. Both now close
the connection after the transaction on success and failure. Two isolated lifecycle tests
cover successful/duplicate registration and successful/failed login; the full local suite
passes 64 tests. Windows re-verification is pending. This does not claim to fix the separate
previously deferred smoke-script cleanup issue or change authentication behavior.

## Definition of ready for submission

- A clean copy can start using documented steps without real personal data or secrets.
- Two separate accounts complete connection, scheduling/decision/cancellation and protected
  homework sharing through the actual browser UI and backend.
- Validate expiry, wrong account/role, overlapping slots, conflicting approvals, bad/oversize
  files and unauthorized file access. Preserve requirements for unimplemented paths.
- Run genuine unit tests and measure coverage of production application code. Enforce
  `>=50%` in GitHub Actions; save the report for the exact submitted commit. Do not label
  existing HTTP integration tests as unit tests or substitute their test count for coverage.
- Keep API regressions and document checks green after combining feature branches.
- Have a teammate review each final PR head. Record real contributors and evidence in
  [CONTRIBUTIONS.md](../../CONTRIBUTIONS.md).
- Create a new Sprint 3 release/tag only after integration and successful CI; link the exact
  commit, reports and demo instructions in Teams. Do not reuse the Sprint 2 ZIP as this delivery.
- Planned performance/usability/recovery targets remain planned until measured. The known
  Windows smoke-script database cleanup issue remains follow-up work, not a fixed result.

Sources: the Teams announcement supplied by Toprak on 1 December 2026; section 2 of the
BM321 Software Engineering Team Project Specification and Rubric v2; the existing
[SRS](../sprint-2/SRS.md), [OpenAPI](../Openapi.yaml) and backlog.
