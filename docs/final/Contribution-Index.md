# Final contribution and evidence index

Prepared by **Toprak Daldal**, 16 December 2026; process takeover [#116](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/116).
This preserves the historical reference snapshot below. A 26 December update follows;
it is not a certification that release or jury work is complete.
Original authorship remains in commits/PRs and [CONTRIBUTIONS.md](../../CONTRIBUTIONS.md).

## Authored work and peer review

The examples below were checked through GitHub author/state/head/review records. A PR
head can include integration commits; it is evidence of the work submitted, not a claim
that its PR author individually wrote every ancestral line.

| Member | Verified authored reference / commit | Verified peer-review example | Final state |
| --- | --- | --- | --- |
| Toprak | [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95), head [07e4ffa](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/07e4ffa7a86327a5158353b3cedeeca3806378e0); integration/release #112/#113; final preparation [#115](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/115), acceptance commit [44e1e58](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/44e1e58b7c713d7763292e9d11b0f64becb82b19), with process follow-up in that PR | [Approval of #108](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/108#pullrequestreview-6298839081), reviewed `299c3ed` | Own [final preparation record](contributions/toprakdaldal.md); teammate approval and final product run pending |
| Mehmet | [#104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104), head [6449bc0](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/6449bc0142b01519316cb566941f8f239ca3a106); [#106](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/106) | [Approval of #112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112#pullrequestreview-6299127251), reviewed `ef7dcfa`; [#113](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/113#pullrequestreview-6305944510), `9513ef2` | Final Sonar/architecture PR and personal final record not verified yet |
| Berke | [#98](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/98), head [444340b](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/444340bd1e1e875062dcd6cc57956379637bea90); cancellation [#110](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/110) | [Approval of #113](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/113#pullrequestreview-6312601004), reviewed `9513ef2` | Final Docker/recovery PR and personal final record not verified yet |
| Berat | [#101](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/101), head [12d1f95](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/12d1f95c7c8f7e87321b06008f6bba90ffe98e26); independent journey [#105](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/105) | [Approval of #90](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/90#pullrequestreview-6045362879), reviewed `007c533` | Final automated integration/E2E PR and personal final record not verified yet |
| Kemal | [#99](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/99), head [3146ed8](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/3146ed8891c7a1f5580aea63665cc7aa0474b749); UI/report [#108](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/108), final record [299c3ed](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/299c3ed12920dd20053fe5273b0da2e70fc03f5c) | [Approval of #65](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/65#pullrequestreview-6005420586), reviewed `d9e34b0`; [#68](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/68#pullrequestreview-6005414472), `d26f9f1` | Final UI-readiness PR and personal final record not verified yet |
| Arda | Original [Issue #47](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/47) is an assignment, not completed authored evidence; no authored PR found in this check | No verified review example attached here | Process preparation reassigned to Toprak; no final authored contribution is invented |

PR #108 and #110 are CLOSED rather than separately merged into their former feature
bases: all their original commits were incorporated into develop by [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112)
and main by [#113](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/113). Their work is not missing. Do not replay their old
branches or change the authors to make a badge appear merged.

Kemal's historical #58 review was dismissed; it is not used as an active approval above.
Each linked review is for the recorded historical head, not a blanket approval of final work.
No final authored PR/record is inferred from an assigned role or unpublished local report.

## Test and artifact evidence boundaries

- Reviewed Sprint 3 [main CI](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/48968707247), source `75985ff`:
  195 discovery tests, 2 separate assignment integration tests, 96 unit tests and 53.26%
  unit-only Python statement coverage. Both production modules count.
- [Independent QA record](../sprint-3/Independent-Verification.md) contains dated observations;
  later fixes/results belong to their corresponding actual PRs, not every old paragraph.
- [Lesson/browser record](../sprint-3/Lesson-Workspace-Verification.md) attributes the
  broader Windows run to Kemal's `f558e6e` candidate; final-container automated E2E is pending.
- Current [#115](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/115) is Toprak's documentation preparation. Its first head
  `44e1e58` passed CI. New process commits require CI/review of the new final head.

## Final-record collection rule

Each member supplies real Issue/PR/commit and performed review/test links in their own
`docs/final/contributions/<github-login>.md`. Only Toprak's final record is verified in
this branch at this snapshot. Do not create unsigned or fabricated personal records for
others. Toprak may add their reviewed links here later while preserving older evidence.
A real reassignment is credited to the actual doer; the original assignee does not inherit it.
Refresh this index after final merges and before jury/Teams submission. Every member must
understand and explain their own contribution; this index cannot replace that demonstration.

## Verified final integration update — 26 December

| Actual contributor | Final work merged into develop | Current evidence |
| --- | --- | --- |
| Toprak / toprakdaldal | #115 acceptance/process preparation; runtime checks and correction now tracked in #128 | [Personal record](contributions/toprakdaldal.md), [actual acceptance](Acceptance-Results.md); new correction requires peer review. |
| Mehmet / mehmetalidmrcgl-hue | #122 architecture, real baseline Sonar and five finding assessments | [Personal record](contributions/mehmetalidmrcgl-hue.md); final-source scan still pending. |
| Berke / makucheez | #120 Docker/CI/recovery and #127 two-port follow-up | [Personal record](contributions/makucheez.md), [Docker port evidence](Docker-Port-Acceptance.md). |
| Berat / SunsetEva | #124 browser automation, unit additions and isolated reports | [Personal record](contributions/SunsetEva.md), [test report](Test-Report.md); exact final-candidate CI still required. |
| Kemal / kbilgisicok | #118 UI readiness and #126 inactive-control/caption corrections | [Personal record](contributions/kbilgisicok.md), [UI verification](UI-Polish-Verification.md). |
| Arda / ardmr26 | No newly verified authored final work | The process takeover is credited to Toprak, not Arda. |

Mehmet approved the last reviewed head of #127; Berke approved the last reviewed heads of #122 and #124. Original author/review histories remain authoritative. Each member must still explain their own work at the jury.

## Release-preparation review update

Toprak independently reviewed #129 against the downloaded same-source CI artifact and #132 against the actual Sonar exports and a fresh local Chromium/LCOV run (35 E2E-group checks and two converter tests). Both approvals remain in GitHub. Final source equivalence, current technical state and remaining human gates are summarized in [the final overview](Final-Submission-Overview.md).
