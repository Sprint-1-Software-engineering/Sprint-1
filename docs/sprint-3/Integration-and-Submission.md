# Sprint 3 integration and submission

Status: integration candidate for teammate review, 11 December 2026.
Tracking: [#111](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/111).
Deadline: 14 December 2026, as supplied in the Teams assignment.
Repository: https://github.com/Sprint-1-Software-engineering/Sprint-1

## Included work

Original commits are preserved through merge commits. This candidate combines:

| Work | Evidence |
| --- | --- |
| Local account/session and connection foundation | Merged #91, #95, #98, #101 in develop `ed8647e` |
| Static serving and login throttling | #92 `f5184f1`, #93 `4e3c2b6` |
| Role entry and authenticated availability | #94 `7b3f08a`, #106 `7f8e36b` |
| Lesson requests, decisions and participant cancellation | #104 `6449bc0`, #110 `52098cd` |
| Protected assignments and English lesson workspace | #99 `3146ed8`, #108 `299c3ed` |
| Coverage, independent QA and Windows smoke | #97 `06c583a`, #103 `523c9f9`, #105 `c5b851f`, #109 `55c92a5` |

The integration preserves availability listing and booking routes together, uses the real
booking schema in availability tests, and keeps GET/HEAD static guards. The workspace
HTML/CSS/JavaScript match #108 byte for byte. Successful login opens that workspace;
#94's older profile-only landing screens do not replace the live MVP. The separate
optional dashboard PR #107 is excluded. A duplicate date parser was removed.

## Validation on this integration

Toprak's local Python 3.14.5 run on macOS:

- Full discovery: 195 tests passed.
- Separate assignment HTTP integration: 2 tests passed.
- Unit-only discovery: 96 tests passed, with no HTTP server discovery added to the gate.
- Production statement coverage: **53.26%**, 499 of 937 statements. `src/server.py`
  is 67.15%; `src/assignments.py` is 15.48%. Both modules remain in the denominator.
  The assignment module's unit coverage is limited; its separate HTTP checks are not
  counted as unit coverage. No JavaScript or branch coverage is claimed.
- Auth environment validation: 17 passed, 0 failed; disposable data removed.
- OpenAPI: 17 operations and 27 examples passed contract checks. Sprint 2 document
  and runtime-file hygiene checks also passed.
- `node --check src/script.js`, `node --check src/workspace.js`, and Git whitespace checks passed.

Reproduce from the repository root:

```sh
python -m pip install -r requirements-docs.txt -r requirements-tests.txt
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p integration_assignments.py -v
python -m coverage run -m unittest discover -s tests/unit -t tests -v
python -m coverage report
python scripts/check_auth_environment.py --validation-probes
python scripts/check_submission.py
python scripts/check_sprint2.py
```

The coverage workflow uses Python 3.12, enforces the 50% total minimum, runs full API
and assignment integration checks, and uploads XML/HTML coverage with the exact source
commit. CI run links and immutable release details belong to the reviewed PR and release;
no passing final-main or release run is claimed before those runs exist.

## Browser evidence and limits

Toprak used Computer Use on this integration with a temporary SQLite database and two
synthetic accounts. Both accounts signed in through the form and reached their live
workspace. The teacher published a future slot; the student loaded it, requested it,
saw the request button disappear, and cancelled it. The calendar showed `cancelled`.
Connections were prepared through real invitation/acceptance HTTP calls for this check.

Kemal separately recorded the broader Windows browser run on local candidate `f558e6e`:
approval, rejection, both-role cancellation, download SHA-256 equality, started-lesson
rejection, competing buttons and failed-refresh recovery. His dated evidence is in
[Lesson Workspace Verification](Lesson-Workspace-Verification.md), final record
[299c3ed](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/299c3ed12920dd20053fe5273b0da2e70fc03f5c).
Those injected-failure and download scenarios were not independently repeated in
Toprak's narrower integration browser run. No synthetic test data is committed.

## Team responsibilities

Names, student IDs and original work links are in [CONTRIBUTIONS.md](../../CONTRIBUTIONS.md).

| Member | Sprint 3 responsibility |
| --- | --- |
| Toprak Daldal / toprakdaldal | Connections, invitation acceptance, product decisions and final integration |
| Mehmet Ali Demircioğlu / mehmetalidmrcgl-hue | Auth hardening, availability listing and booking APIs |
| Osman Berke Özdemir / makucheez | Availability mutation, cancellation, CI and Windows smoke |
| Berat Erdem Yalçın / SunsetEva | Independent verification and invitation journey tests |
| Kemal Efe Bilgisiçok / kbilgisicok | Assignments, English workspace and browser verification |
| Arda Demir / ardmr26 | Original process assignment; no completed authored Sprint 3 work is claimed here |

## Remaining release gates

1. A teammate reviews and approves the final integration head. Branch protection stays enabled.
2. Merge the approved candidate into develop and confirm the resulting CI run. Preserve the
   original PR histories; reconcile overlapping/stacked PRs rather than replaying their changes.
3. Review and merge the release from develop into main. Create a new Sprint 3 tag for that
   reviewed commit; do not move Sprint 1 or Sprint 2 tags.
4. Package that exact tagged source and its test/CI evidence. Do not submit this pending
   candidate as the final tagged release or upload a public ZIP release asset.
5. Include team details, repository, release/tag, PR/Issue/test/CI links and local run
   instructions in Teams. There is no public deployed URL; the documented local URL is
   `http://127.0.0.1:8000/login.html` after starting the server.
6. At the 11 December access check, mhmttemin has Read; Read invitations for goksuyldrm
   and nedima68 remain pending. Their acceptance cannot be completed by the team.

This is a local MVP using SQLite and the Python standard-library HTTP server. HTTPS,
production deployment, performance/load targets, a user study and recovery objectives
are not verified here. The earlier academic dashboard pages are sample previews, not
live lesson records. No additional Kemal implementation task is identified by these
checks; he may be the independent reviewer of this integration if available.
