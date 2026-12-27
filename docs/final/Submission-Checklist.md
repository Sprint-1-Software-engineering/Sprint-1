# Final submission checklist

Owner: Toprak Daldal; prepared 16 December 2026 under [#116](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/116)
and acceptance [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114). **Updated 26 December; release and jury gates are still open.**
Submission date supplied: 27 December 2026. Confirm the actual Teams cutoff and jury slot.
Toprak is the single group submitter; every member still explains their own work.

## Required artifacts and current state

| Requirement | Current verified state | Closure owner / evidence |
| --- | --- | --- |
| Team names/IDs/accounts/roles | [Team and Process](Team-and-Process.md) and [RACI](RACI.md) prepared; process takeover credited to Toprak | Each member verifies own identity/real contribution |
| Repo | [https://github.com/Sprint-1-Software-engineering/Sprint-1](https://github.com/Sprint-1-Software-engineering/Sprint-1) | Toprak confirms live access |
| Final release/tag | Pending; v0.3.0-sprint3 is historical only | Protected reviewed main, unused new final tag and immutable SHA |
| Fully functional Docker product | Implemented; #120/#127 merged, Docker CI and two-port evidence available | Berke's actual clean-start command, config/image, health and app URL |
| Data handling/recovery | Docker CI and Berke persistence/recovery evidence passed at their recorded SHAs | Berke's real records; product acceptance repeat |
| Integration and automated E2E reports | #124 merged; same-baseline Docker E2E passed; corrected local-source tests in Acceptance-Results.md | Berat's same-source JUnit/results/trace/CI |
| Unit coverage | Current corrected source 74.97%, 159 unit tests; keep final-source CI evidence | Keep >=50% unit-only production scope; do not replace with HTTP/E2E coverage |
| SonarQube and technical debt | Actual #132 analysis and JS coverage: gate OK on 9c2954e; source-tree equivalence recorded in Final-Submission-Overview.md | Mehmet's exact-source scan/edition/gate/metrics/debt and known findings |
| Architecture diagrams/docs | #122 current architecture and Docker description merged; diagrams/renders available | Mehmet's current C4/UML/DB/deployment sources and readable renders |
| Requirements/backlog/acceptance | [Mapping](Acceptance-and-Traceability.md), [runbook](Acceptance-Checklist.md), [executed checks](Acceptance-Results.md) and historical mapping available; limits explicit | Toprak's observed cases and actual evidence |
| Individual work/reviews | [Contribution Index](Contribution-Index.md) has verified historical examples; final team records linked in the updated Contribution Index | Verified merged final PRs and personal records linked in Contribution-Index.md |
| Live demo/architectural defense | [Runbook](Demo-and-Defense.md) prepared; rehearsal/date/length and live defense pending | Actual rehearsal record; each member understands own contribution |
| Deployment link | No public deployment verified | Real deployed URL if applicable; local Docker URL must be labeled local |
| Final ZIP/manifest/Teams text | Prepared only as a clearly labelled candidate until protected main/tag gates complete | Exact-tag source + real reports, checksum/integrity; no DB/real files/secrets |

## Evaluator access snapshot — checked 26 December

| Account | Actual GitHub state |
| --- | --- |
| mhmttemin | Read collaborator |
| goksuyldrm | Read invitation pending acceptance |
| nedima68 | Read invitation pending acceptance |

A public repo or a sent invitation is not a claim that the requested access invitation
was accepted. Do not recreate/expand access unnecessarily. Recheck before delivery and
record the real result; the team cannot accept these invitations on the evaluators' behalf.

## Release and upload sequence

- [x] Actual published final work and personal records linked; no completed work invented for Arda.
- [x] Technical PRs reviewed; the separate main release still requires teammate approval below.
- [x] Technical integration evidence recorded: actual Docker/CI and computer-assisted product cases, current
      integration/E2E/unit/Sonar checks; reports identify the actual tested/analyzed source.
- [x] Current architecture, backlog/evidence pointers and real contributions recorded.
- [ ] Perform the actual group demo/defense rehearsal; no attendance or completion is invented.
- [ ] Complete protected main release and confirm resulting CI; record any justified source-tree
      equivalence and rerun affected checks after fixes.
- [ ] Create a new unused final tag without moving any earlier Sprint tag.
- [ ] Verify local exact-tag ZIP and manifest, with Docker instructions, reports, diagrams and
      real Issue/PR/commit/CI/analysis links. No public ZIP release asset upload.
- [ ] Add repository/final tag/team/role and Docker/run/report details to the English Teams
      submission. Include a deployed URL only if real. Verify all attachment/link access.
- [ ] Toprak uploads/submits once for the group before the actual cutoff and checks confirmation.

See [Release and Submission](Release-and-Submission.md) for the release gates. This file,
like the runbook/RACI, does not mark the technical deliverables or human demonstration done.
