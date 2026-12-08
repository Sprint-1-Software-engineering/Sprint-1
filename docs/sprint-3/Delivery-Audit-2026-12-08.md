# Sprint 3 delivery audit - 8 December 2026

Owner: Toprak Daldal. Deadline: 14 December 2026. Repository:
https://github.com/Sprint-1-Software-engineering/Sprint-1

## Result

The team has useful implementation and verification work, but the Sprint 3 MVP is not
yet integrated or ready to submit. At the start of the audit, develop was `e39dd94`. During the audit, reviewed QA PR #101
was merged at `ff32d02`; runtime behavior is still registration, login, profile and
availability creation/removal. No Sprint 3 release tag
exists. An approved feature PR is not evidence that it has merged.

## Verified work and next owner actions

| Owner | Verified evidence | Next action |
|---|---|---|
| Toprak | PR #95: invitation/connection API, SQLite handle fix; added 12 isolated invitation/connection decision tests and a compatibility alias for domain session lookup. Own suite: 76 tests before syncing QA; 143 passing tests after merging current develop. | Obtain an independent review of the new #95 head; cannot approve or bypass own PR. Coordinate integration and final submission. |
| Mehmet | #91 accessibility, #92 static allowlist and #94 role entry reviewed and approved. Booking request/list and approval/rejection code exists in remote feature branches; the combined decision branch `4e07e1a` independently passed 62 tests. | Open his own develop-targeted booking PRs, preserve those commits, refresh #94 from develop and resolve overlaps. Update #93 for the accepted scoped-throttle decision below. |
| Berke | #98 availability mutations merged. #97 has a working coverage job and its own-head 65.20% measurement. | Fix two login unit fixtures for integration with #93; implement participant cancellation #40 after the shared booking handler is available. Fix Windows smoke cleanup #102. |
| Kemal | #99 protected assignments and English workspace approved. His dated Windows/browser report is present; earlier combined assignment HTTP checks were independently verified. | After real availability-list/booking/cancellation APIs merge, check the complete lesson UI and role-entry journey. Keep current work credited to kbilgisicok. |
| Berat | #101 adds 67 genuine unit tests with explicit evidence limits; reviewed, approved and merged at `ff32d02`. | Re-measure the final combined application and CI artifact after all features/fixes land; re-test scoped throttling, cancellation and complete lesson journey. |
| Arda | No new availability-list PR or remote implementation was found in the inspected repository. This does not establish whether local work exists. | Publish and open a PR for #35 / GET availability, with stored-role/relationship checks, future/live slots, approved-overlap exclusion, filters, order and cap. #33 list API was already authored by Toprak in #95. |

Relevant PRs (#101 merged during this audit; the others remain pending): [#91](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/91),
[#92](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/92),
[#93](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/93),
[#94](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/94),
[#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95),
[#97](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/97),
[#99](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/99) and
[#101](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/101).

Booking branches inspected: `feature/23-booking-requests` at `7f3d837` and
`feature/24-booking-decisions` at `4e07e1a`. No booking PR existed at this audit.
Cancellation is explicitly unimplemented in the latter branch; a status name in a schema
or a client button does not implement the operation.

## Product decision recorded from Toprak

On 8 December Toprak selected: temporarily limit only the attempted account and connection;
other users on the same network must remain able to sign in.

Implementation handoff for #93: scope the bucket to normalized email plus actual client IP;
apply its temporary cooldown before checking another password for that blocked pair;
return generic 429 and Retry-After until expiry. The current global-IP lock of all accounts
after 20 failures must not remain as the default behavior. Keep numeric thresholds explicit
in the contract/NFR and tests. This is an accepted product direction, not a claim that
Mehmet has implemented it or that it prevents distributed attacks in production.

Existing connection ordering remains the current binary name ordering; no Turkish-aware
collation requirement was introduced. Invitations may precede app registration under
BR-03; changing account-eligibility rules is outside this revision.

## Independent integration evidence

Environment: macOS, Python 3.14.5, coverage.py 7.6.12. A **local-only** candidate combines:

- #91 `39f1641`, #92 `f5184f1`, #93 `e6f311c`, #94 `23ae9e9`;
- #95 `35e0cd6` (includes Toprak's new unit tests), #97 `fe88f5f`;
- #99 `3146ed8`, #101 `12d1f95`.

The candidate preserves both sides of auth/UI/source-allowlist conflicts. It also contains
a local-only #97 fixture fix: a client address and isolated login limiter. Before that fix,
two #97 login tests raised AttributeError. The fixture patch was prepared for Berke and
was not pushed as his work or treated as already merged.

- 92 unit tests passed without HTTP or SQLite; production statement coverage: **63.05%**
  (447 of 709 statements), including both `src/server.py` and `src/assignments.py`.
- 163 tests passed in the whole suite (mixed unit, HTTP/SQLite and tooling).
- Two explicit `integration_assignments.py` tests passed separately.
- Both JavaScript syntax checks and Sprint 2 document checks passed.
- Mehmet's unmerged booking branches, missing availability listing and cancellation are
  **not** part of this candidate. Coverage must be measured again after they are added.
- These are local audit results, not a develop CI artifact, production deployment,
  browser re-test, accessibility audit, performance measurement or release acceptance.

The main requirement remains >=50% **unit-only production** coverage on the exact final
integrated commit, enforced by GitHub Actions. Individual PR percentages cannot replace it.

## Release gates

1. Resolve #93 policy and #97 compatibility; publish booking and availability-list PRs.
2. Independently review #95's final head and integrate reviewed features without rewriting
   history or bypassing main/develop protections. Refresh approval after new pushes.
3. Complete cancellation and the actual teacher/student lesson and assignment browser flows.
4. Run full tests and the unit-only coverage gate on integrated develop; save exact-SHA CI
   reports. Update API, architecture, backlog and real contribution links together.
5. Review the release PR, tag the final Sprint 3 MVP and prepare reproducible startup/demo
   instructions, test/CI links and the Teams submission. No release/tag/ZIP or deployment
   was created in this audit. Preserve Sprint 1/2 tags. Do not publish a public ZIP asset.

Suggested remaining dates: fixes/PR publication on 8-9 December, integration on 10 December,
whole-journey verification on 11-12 December, reviewed release on 13 December and Teams
submission by 14 December. These are planning targets, not reported teammate commitments.
