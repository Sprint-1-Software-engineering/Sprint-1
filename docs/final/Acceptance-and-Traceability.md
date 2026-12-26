# Final product acceptance and traceability

Owner: Toprak Daldal. Prepared 16 December 2026 for [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114).
Status: mapping preserved; [26 December execution evidence and remaining gates](Acceptance-Results.md)
now supplement this historical mapping. Local manual checks are not a Docker run or acceptance of every AC.

## Baseline and evidence boundary

Reviewed reference: [v0.3.0-sprint3](https://github.com/Sprint-1-Software-engineering/Sprint-1/tree/v0.3.0-sprint3), main
`75985ff98e4b747e9f22d2946aeccfcf6d664ad8`. Current develop is
`9513ef24a969ae9017b74c41456ca709af447ddf`; their source trees match.
Integration [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112) and release [#113](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/113)
preserve the original team commits.

The reference [main CI](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/48968707247) passed 195 discovery tests,
2 separately selected assignment integration tests and 96 unit tests. Unit-only Python
statement coverage was 53.26%, including both production modules. These are historical
results on that exact source, not final Docker/E2E/Sonar results. No runtime suite or
product acceptance session was rerun by this documentation change.

Existing [SRS](../sprint-2/SRS.md) and [backlog](../Initial-Product-Backlog.md)
identities and priorities are preserved. The named test in each row is an entry point,
not proof that every AC or final browser behavior is covered. All 15 FRs have baseline
implementation; none is marked finally accepted here. Original planned ownership is
not verified implementation authorship: FR-05 was implemented by Toprak and FR-07 by
Mehmet, not attributed to Arda's original assignment.

## FR, story, code and evidence map

| Requirement / story | Priority / existing AC IDs | Implementation | Selected named test | Original evidence / authors |
| --- | --- | --- | --- | --- |
| [FR-01](../sprint-2/SRS.md#fr-01) / [US-01 #15](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/15): Register an account | High; AC-01.1, AC-01.2, AC-01.3, AC-01.4 | [src/server.py](../../src/server.py): `register_user` | [tests/test_auth_quality.py](../../tests/test_auth_quality.py): `test_r01_r02_valid_registration_returns_public_fields_only` | [#58](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/58), [#79](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/79), [#91](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/91), [#101](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/101); Mehmet; QA: Berat |
| [FR-02](../sprint-2/SRS.md#fr-02) / [US-02 #16](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/16): Sign in | High; AC-02.1, AC-02.2, AC-02.3, AC-02.4 | [src/server.py](../../src/server.py): `login_user; authenticated_user` | [tests/test_auth_quality.py](../../tests/test_auth_quality.py): `test_l01_valid_login_response_shape` | [#93](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/93), [#94](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/94), [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112); Mehmet; UI: Kemal |
| [FR-03](../sprint-2/SRS.md#fr-03) / [US-03 #17](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/17): Invite an existing student | High; AC-03.1, AC-03.2, AC-03.3, AC-03.4 | [src/server.py](../../src/server.py): `create_invitation` | [tests/test_connections_api.py](../../tests/test_connections_api.py): `test_invitation_contract_expiry_normalization_and_hashed_storage` | [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95), [#101](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/101); Toprak |
| [FR-04](../sprint-2/SRS.md#fr-04) / [US-04 #18](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/18): Accept a teacher invitation | High; AC-04.1, AC-04.2, AC-04.3, AC-04.4 | [src/server.py](../../src/server.py): `accept_invitation` | [tests/test_connections_api.py](../../tests/test_connections_api.py): `test_concurrent_accept_is_atomic` | [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95), [#101](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/101), [#105](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/105); Toprak; independent QA: Berat |
| [FR-05](../sprint-2/SRS.md#fr-05) / [US-05 #19](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/19): View my connections | High; AC-05.1, AC-05.2, AC-05.3 | [src/server.py](../../src/server.py): `list_connections` | [tests/test_connections_api.py](../../tests/test_connections_api.py): `test_connections_are_capped_sorted_and_persist_across_initialization` | [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95), [#105](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/105); Toprak; originally assigned to Arda |
| [FR-06](../sprint-2/SRS.md#fr-06) / [US-06 #20](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/20): Publish availability | High; AC-06.1, AC-06.2, AC-06.3 | [src/server.py](../../src/server.py): `create_availability; parse_availability_interval` | [tests/test_availability_api.py](../../tests/test_availability_api.py): `test_publish_normalizes_utc_and_keeps_adjacent_slots` | [#98](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/98); Berke |
| [FR-07](../sprint-2/SRS.md#fr-07) / [US-07 #21](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/21): View teacher availability | High; AC-07.1, AC-07.2, AC-07.3, AC-07.4 | [src/server.py](../../src/server.py): `list_availability; parse_availability_filters` | [tests/test_availability_api.py](../../tests/test_availability_api.py): `test_list_availability_filters_future_live_slots_and_only_approved_overlaps` | [#106](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/106), [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112); Mehmet; originally assigned to Arda |
| [FR-08](../sprint-2/SRS.md#fr-08) / [US-08 #22](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/22): Remove an unused slot | Medium; AC-08.1, AC-08.2, AC-08.3 | [src/server.py](../../src/server.py): `delete_availability; has_active_bookings` | [tests/test_availability_api.py](../../tests/test_availability_api.py): `test_active_bookings_block_delete_and_terminal_history_survives` | [#98](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/98); Berke |
| [FR-09](../sprint-2/SRS.md#fr-09) / [US-09 #23](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/23): Request a lesson | High; AC-09.1, AC-09.2, AC-09.3, AC-09.4 | [src/server.py](../../src/server.py): `create_booking` | [tests/test_bookings_api.py](../../tests/test_bookings_api.py): `test_request_uses_slot_identity_and_times_and_requires_connected_student` | [#104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104); Mehmet; UI: Kemal |
| [FR-10](../sprint-2/SRS.md#fr-10) / [US-10 #24](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/24): Approve or reject a lesson | High; AC-10.1, AC-10.2, AC-10.3, AC-10.4 | [src/server.py](../../src/server.py): `change_booking_status; transition_booking_status` | [tests/test_bookings_api.py](../../tests/test_bookings_api.py): `test_racing_conflicting_approvals_allow_only_one_success` | [#104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104), [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112); Mehmet; UI: Kemal |
| [FR-11](../sprint-2/SRS.md#fr-11) / [US-11 #25](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/25): View my lesson calendar | High; AC-11.1, AC-11.2, AC-11.3 | [src/server.py](../../src/server.py): `list_bookings` | [tests/test_bookings_api.py](../../tests/test_bookings_api.py): `test_list_is_private_sorted_filtered_and_empty_results_are_successful` | [#104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104), [#108](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/108), [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112); Mehmet (API); Kemal (UI) |
| [FR-12](../sprint-2/SRS.md#fr-12) / [US-12 #26](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/26): Cancel a permitted lesson | Medium; AC-12.1, AC-12.2, AC-12.3 | [src/server.py](../../src/server.py): `change_booking_status; transition_booking_status` | [tests/test_bookings_api.py](../../tests/test_bookings_api.py): `test_cancellation_rejects_terminal_bookings_and_start_boundary` | [#110](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/110), [#108](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/108), [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112); Berke (API); Kemal (UI) |
| [FR-13](../sprint-2/SRS.md#fr-13) / [US-13 #27](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/27): Assign a homework file | High; AC-13.1, AC-13.2, AC-13.3, AC-13.4 | [src/assignments.py](../../src/assignments.py): `create_assignment; read_upload; file_format` | [tests/test_assignments_api.py](../../tests/test_assignments_api.py): `test_creation_failures` | [#99](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/99); Kemal |
| [FR-14](../sprint-2/SRS.md#fr-14) / [US-14 #28](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/28): Read my assignments | High; AC-14.1, AC-14.2, AC-14.3, AC-14.4 | [src/assignments.py](../../src/assignments.py): `read_assignments; assignment_user` | [tests/test_assignments_api.py](../../tests/test_assignments_api.py): `test_upload_list_detail_and_real_download` | [#99](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/99), [#108](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/108), [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112); Kemal |
| [FR-15](../sprint-2/SRS.md#fr-15) / [US-15 #60](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/60): Read my current profile | High; AC-15.1, AC-15.2, AC-15.3, AC-15.4 | [src/server.py](../../src/server.py): `get_current_user; authenticated_user` | [tests/test_auth_quality.py](../../tests/test_auth_quality.py): `test_t01_valid_token_returns_own_profile_only` | [#58](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/58), [#94](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/94), [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112); Mehmet; UI: Kemal |

The complete suites also cover boundary/negative cases. Examples include
`test_expiry_at_exact_boundary`, `test_unknown_and_wrong_email_do_not_consume_code`,
`test_replay_and_existing_relationship_return_conflict` and `test_authentication_and_role_guards`
in [connection tests](../../tests/test_connections_api.py);
`test_same_ip_different_account_can_still_log_in` and
`test_active_pair_throttle_returns_429_even_for_valid_credentials` in
[auth quality tests](../../tests/test_auth_quality.py); ownership/filter/limit cases in
[availability tests](../../tests/test_availability_api.py) and
[booking tests](../../tests/test_bookings_api.py).

The separate real invitation-to-download journey is
`test_invitation_acceptance_unlocks_assignment` in
[assignment integration](../../tests/integration_assignments.py). Its other case checks
workspace/private static paths. The dated [browser record](../sprint-3/Lesson-Workspace-Verification.md)
distinguishes Kemal's Windows candidate from Toprak's narrower integration check; neither
is the final container E2E report required for 27 December.

## Existing acceptance criterion register

All original AC IDs are listed below. Wording remains in the SRS/backlog. Every row
inherits its FR code/selected-test links above; the reviewer must attach the actual
specific test or product observation before accepting it. Results are not pre-filled.

| Existing AC | Requirement | Final result | Required execution record |
| --- | --- | --- | --- |
| AC-01.1 | FR-01 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-01.2 | FR-01 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-01.3 | FR-01 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-01.4 | FR-01 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-02.1 | FR-02 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-02.2 | FR-02 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-02.3 | FR-02 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-02.4 | FR-02 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-03.1 | FR-03 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-03.2 | FR-03 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-03.3 | FR-03 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-03.4 | FR-03 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-04.1 | FR-04 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-04.2 | FR-04 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-04.3 | FR-04 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-04.4 | FR-04 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-05.1 | FR-05 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-05.2 | FR-05 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-05.3 | FR-05 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-06.1 | FR-06 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-06.2 | FR-06 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-06.3 | FR-06 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-07.1 | FR-07 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-07.2 | FR-07 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-07.3 | FR-07 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-07.4 | FR-07 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-08.1 | FR-08 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-08.2 | FR-08 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-08.3 | FR-08 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-09.1 | FR-09 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-09.2 | FR-09 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-09.3 | FR-09 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-09.4 | FR-09 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-10.1 | FR-10 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-10.2 | FR-10 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-10.3 | FR-10 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-10.4 | FR-10 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-11.1 | FR-11 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-11.2 | FR-11 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-11.3 | FR-11 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-12.1 | FR-12 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-12.2 | FR-12 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-12.3 | FR-12 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-13.1 | FR-13 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-13.2 | FR-13 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-13.3 | FR-13 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-13.4 | FR-13 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-14.1 | FR-14 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-14.2 | FR-14 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-14.3 | FR-14 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-14.4 | FR-14 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-15.1 | FR-15 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-15.2 | FR-15 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-15.3 | FR-15 | Pending | Exact SHA, test/case ID, observed result and artifact. |
| AC-15.4 | FR-15 | Pending | Exact SHA, test/case ID, observed result and artifact. |

## Product acceptance and scope

Execute [Acceptance Checklist](Acceptance-Checklist.md) on the merged Docker/UI candidate.
Record exact SHA, image/config, URL, time, observer and synthetic test context. Compare
Berat's actual integration/E2E artifacts separately. Test code, old CI, a source review or
a manually clicked browser alone does not close final acceptance. A failed/blocked case
stays visible with a real defect and owner until retested on the fixed candidate.

Included: accounts/profiles, existing teacher/student connections, availability, lesson
requests/decisions/calendars/cancellation and protected assignment download. Excluded:
AI, parents, marketplace, payments, chat/video/calendar integrations, university OBS/grades
and student homework submission/marking. Invitation codes are shared outside the app.

Observed baseline facts: Python/SQLite; opaque database-backed one-hour bearer sessions;
login replaces the account's previous session. No extra server-side logout guarantee is
claimed. Teacher overlap protection is implemented; cross-teacher student clashes remain
the explicit SRS OD-06 decision. Lists retain the documented 200-item cap (OD-07).
Performance, the five-person usability target and RPO/RTO remain unverified until measured.
No new interview, user study or additional product decision is invented here.

## Open final readiness items

| Item | Source-level observation at this check | Owner | Closure evidence |
| --- | --- | --- | --- |
| Docker start, persistent data and recovery | No app Docker/Compose configuration in baseline | Berke | Merged config, container CI, real restart and restore results |
| Same-origin Docker login | script.js falls back to 127.0.0.1:8000 outside its special local URL | Kemal with Berke | Actual role login at the configured Docker host/port |
| Unsupported auth extras | Login's forgotPassword link is `#`; remember checkbox has no matching behavior in script.js | Kemal; product scope: Toprak | Remove/clearly disable misleading affordances, or agree and test a feature; no automatic scope expansion |
| Automated final integration/E2E | HTTP suites exist; no committed automated browser suite | Berat | Executed container suite, JUnit/trace artifacts and actual SHA |
| Sonar/debt | No scan configuration or actual analysis report in baseline | Mehmet | Real export, source scope, edition/gate/debt evidence |
| Current C4/UML/DB/deployment | Earlier architecture is a dated proposal | Mehmet | Reviewed diagrams matching final code and container |
| Actual contribution index and jury preparation | Assignments exist; final verified records/rehearsal pending | Toprak (process takeover), with actual contributors | Authored-work/review links and actual rehearsal; no backdated records |
| Product acceptance and release | This mapping/runbook only | Toprak | Executed cases, peer-reviewed release, current evidence and new final tag |

These are source-level readiness observations, not a newly executed failure report.
The optional old #107 preview PR is not a required final fix. Current work must preserve
later role/session/error guards and the live workspace rather than restore that old branch.
