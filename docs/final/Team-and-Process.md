# Final team and process

Prepared 16 December 2026. Process/evidence preparation owner: **Toprak Daldal**.
Tracking: [#116](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/116), coordinated with acceptance [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114)
and [PR #115](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/115).
The process task originally proposed for Arda was reassigned to Toprak on 16 December.
This records Toprak's work; it creates no authored-work claim for Arda.

## Team and current responsibilities

| Member | Student ID / GitHub | Final responsibility | Observed state at this snapshot |
| --- | --- | --- | --- |
| Toprak Daldal | 260201315 / [toprakdaldal](https://github.com/toprakdaldal) | Product acceptance, traceability, process/evidence index, jury runbook and final integration/submission | Preparation published in #115; teammate review and final product execution pending |
| Mehmet Ali Demircioğlu | 230201010 / [mehmetalidmrcgl-hue](https://github.com/mehmetalidmrcgl-hue) | Current architecture, real SonarQube/debt report and backend coordination | Prior implementation/reviews verified; no new final analysis/architecture PR verified yet |
| Osman Berke Özdemir | 220205017 / [makucheez](https://github.com/makucheez) | Docker/config/CI, persistent volume, restart and backup/restore evidence | Prior implementation/review verified; no final Docker PR verified yet |
| Berat Erdem Yalçın | 220201052 / [SunsetEva](https://github.com/SunsetEva) | Automated integration/E2E reports and current unit-only coverage | Prior QA code/review verified; no final automated-browser PR verified yet |
| Kemal Efe Bilgisiçok | 230201066 / [kbilgisicok](https://github.com/kbilgisicok) | Live UI, same-origin Docker login, role/error/selector readiness | Prior implementation/browser evidence verified; no final UI-readiness PR verified yet |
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
| Acceptance mapping and product run | Toprak | #114 / #115; actual combined Docker/UI candidate and new reports needed |
| Process/index/defense preparation | Toprak (takeover) | #116 / #115; real reviews, individual evidence and rehearsal update still needed |
| Container start/persistence/recovery | Berke | Await actual final PR; publish app config/volume/URL contract for the other tasks |
| UI readiness | Kemal | Await actual final PR; coordinate host/port/selectors with Berke/Berat |
| Integration and automated E2E | Berat | Can build tests independently; execute final suite on merged container/UI source |
| Sonar/debt and architecture | Mehmet | Can prepare now; final scan/deployment views must identify the merged source |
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
