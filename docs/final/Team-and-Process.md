# Final team and process

Prepared 16 December; verified final update 26 December 2026. Process/evidence preparation owner: **Toprak Daldal**.
Tracking: [#116](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/116), coordinated with acceptance [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114)
and [PR #115](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/115).
The process task originally proposed for Arda was reassigned to Toprak on 16 December.
This records Toprak's work; it creates no authored-work claim for Arda.

## Team and current responsibilities

| Member | Student ID / GitHub | Final responsibility | Observed state at this snapshot |
| --- | --- | --- | --- |
| Toprak Daldal | 260201315 / [toprakdaldal](https://github.com/toprakdaldal) | Product acceptance, traceability, process/evidence index, jury runbook and final integration/submission | #115 and #130 merged; actual acceptance and calendar correction recorded; final integration/submission coordinated here |
| Mehmet Ali Demircioğlu | 230201010 / [mehmetalidmrcgl-hue](https://github.com/mehmetalidmrcgl-hue) | Current architecture, real SonarQube/debt report and backend coordination | #122 and #132 architecture/Sonar evidence; real gate OK, remaining debt reported |
| Osman Berke Özdemir | 220205017 / [makucheez](https://github.com/makucheez) | Docker/config/CI, persistent volume, restart and backup/restore evidence | #120 and #127 Docker, recovery and two-port evidence merged |
| Berat Erdem Yalçın | 220201052 / [SunsetEva](https://github.com/SunsetEva) | Automated integration/E2E reports and current unit-only coverage | #124 automation and #129 exact-source final test report merged |
| Kemal Efe Bilgisiçok | 230201066 / [kbilgisicok](https://github.com/kbilgisicok) | Live UI, same-origin Docker login, role/error/selector readiness | #118 and #126 UI integration/polish merged; actual browser limits recorded |
| Arda Demir | 230201033 / [ardmr26](https://github.com/ardmr26) | Remains in the team roster; process preparation has moved to Toprak | No authored final contribution verified in this check; original assignment is not completion evidence |

This is a snapshot of published records, not a claim about unseen local work. Every
member supplies their own actual authored-work and review evidence and must understand
what they demonstrate. The historical [team/RACI](../Team-Members-and-RACI.md) and
[contributions](../../CONTRIBUTIONS.md) are preserved; current final ownership is in
[RACI](RACI.md), not retroactively assigned to older work.

## Working agreements

Use an actual Issue, a focused feature branch from current develop and commits under
the real author's account. A teammate reviews the latest head; neither the PR author
nor the latest pusher can supply their own required approval. Keep main/develop protection,
original commits and prior release tags. Toprak coordinates integration and group submission.

Each person writes their own `docs/final/contributions/<github-login>.md` with real links.
The [Contribution Index](Contribution-Index.md) aggregates verified facts without guessing
missing work. Do not repeatedly upload an old ZIP as a new authored implementation.
For blockers, record the real dependency, affected case, owner and next check; a board or
GitHub Projects may help, but no unobserved board activity is claimed here.

## Current work and dependencies

| Work | Owner | Actual tracking / closure dependency |
| --- | --- | --- |
| Acceptance mapping and product run | Toprak | #114 / #115; #130 actual run and correction; separate Docker CI/port evidence retained |
| Process/index/defense preparation | Toprak (takeover) | #116 / #115; real reviews, individual evidence and rehearsal update still needed |
| Container start/persistence/recovery | Berke | #120/#127 merged; Docker contract and evidence published |
| UI readiness | Kemal | #118/#126 merged; current workspace and real checks published |
| Integration and automated E2E | Berat | #124/#129 merged; actual container suite and exact-source artifact records |
| Sonar/debt and architecture | Mehmet | #122/#132 real analyses and current diagrams; source equivalence recorded for the release |
| Final review/main/tag/package | Toprak | All technical results, product cases and peer review must be real and current |

No Issue or PR number is invented for unpublished teammate work. Add their actual links
when published. A green Sprint 3 run is reference evidence, not final acceptance.

## Verified events, not invented meetings

- 11 December: Mehmet approved and merged integration [#112](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/112).
- 12 December: [#113](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/113) received Mehmet/Berke approvals and was merged
  by Toprak into main `75985ff`; tag `v0.3.0-sprint3` identifies that reviewed release.
- 16 December: Toprak opened #114/#115 for final acceptance preparation; process
  preparation was then reassigned to Toprak and recorded in #116.

These are GitHub/delegation records, not stand-up or retrospective minutes. No final
meeting attendance, stakeholder approval or rehearsal has been supplied; none is backdated.
A proposed 24 December rehearsal is an internal planning target, not an observed event or
an announced jury appointment. The actual jury date, allotted length and Teams cutoff
hour still need confirmation; only the 27 December submission date was supplied.

See [Demo and Defense](Demo-and-Defense.md) and [Submission Checklist](Submission-Checklist.md).
