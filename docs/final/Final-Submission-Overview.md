# Final project submission — TutorBridge

BM321 / SENG 321. Deadline supplied by the course: 27 December 2026. Toprak Daldal submits once for the group. The team must separately attend the live demonstration and explain individual contributions; no completed jury event is claimed here.

## Run the product

Install Docker with Compose, make port 8000 available, then from the extracted repository root run:

```sh
docker compose up --build
```

Open `http://127.0.0.1:8000/register.html`, create separate synthetic teacher and student accounts and sign in. Successful sign-in opens the live workspace. The teacher invites the intended student's email and shares the one-time code out of band. The student accepts it; the pair can plan lessons and share private assignments. There are no default accounts. See [Docker/run](Docker-and-Run.md), [two-port verification](Docker-Port-Acceptance.md) and [backup/restore](Recovery.md).

The local app is not a public hosted deployment. The older academic dashboards contain sample content; the live workspace is the product entry after sign-in. This release does not add payments, AI/parent panels, a marketplace or integrated video/chat.

## Version and source evidence

Repository: [https://github.com/Sprint-1-Software-engineering/Sprint-1](https://github.com/Sprint-1-Software-engineering/Sprint-1). The intended final tag is `v1.0.0-final`; it must be created only after the protected main release is approved and its CI passes. The GitHub tag/release and the ZIP's generated delivery manifest, rather than a proposed tag in this document, identify the actual submitted commit.

- Reviewed integration base for this release preparation: `0fb8f48dc28baf7223300af572306ae329d65171`.
- Production `src` Git tree: `686d22f92140d1a2163d7399a0801ed2fe20efce`.
- Product acceptance: [actual run and limits](Acceptance-Results.md), [case register](Acceptance-Checklist.md), [FR/AC traceability](Acceptance-and-Traceability.md).
- Automated reports: [test report](Test-Report.md), exact-source CI/JUnit artifacts linked below and by the protected release PR.
- Current architecture: [architecture](Architecture.md), C4/UML editable sources and SVG renders under `diagrams/`.
- Individual work: [root contributions](../../CONTRIBUTIONS.md), [verified index](Contribution-Index.md), and actual personal records under `contributions/`.

## Tests and Sonar evidence

| Evidence | Verified result / exact scope |
| --- | --- |
| Python unit coverage | 159 tests, 74.97% production Python statement coverage; >=50% gate. HTTP and browser tests are not counted as unit coverage. |
| HTTP integration | 87 tests; temporary real database/server. |
| Delivery/report tooling | 32 checks. |
| E2E group | 35 checks: 31 Chromium browser tests and 4 fixture checks; actual Docker CI artifacts identify their source SHA. |
| JS coverage converter | Two independent converter checks passed. Real Chromium collection was also rerun independently with all 35 E2E-group checks passing. |
| Docker | One-command startup, health, named-volume persistence, consistent SQLite backup/restore and two host ports are documented at their real tested revisions. |
| Sonar analysis | Analyzed revision `9c2954ea3664040aaf40d55086ee43b35a385fb1`, task SUCCESS, quality gate OK; new-code coverage 100% against the unchanged 80% condition. Overall Sonar coverage 73.7% is not the Python-only figure. |
| Findings/debt | Bugs/vulnerabilities/hotspots 0/0/0, 21 remaining smells, 202 minutes remediation estimate. These are tool results, not a security certification. |

[Final tests on merged source 6f2349f](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51940042664) and [Docker/recovery on the same source](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51940042246) passed. Later review/release CI must be retained for its own exact SHA. The production `src` tree above is identical to the analyzed revision, the accepted application source and this documentation-only release preparation. This is recorded source equivalence, not a claim of a new Sonar scan at each later documentation/merge SHA. See [real Sonar report and sanitized server exports](SonarQube-and-Debt.md).

## Team and actual responsibility

| Member | Student ID | GitHub | Actual final responsibility |
| --- | --- | --- | --- |
| Toprak Daldal | 260201315 | toprakdaldal | Product/requirements, connections, acceptance, calendar correction, process takeover and integration/submission. |
| Mehmet Ali Demircioğlu | 230201010 | mehmetalidmrcgl-hue | Backend scheduling, architecture, actual Sonar analysis and JS coverage integration. |
| Osman Berke Özdemir | 220205017 | makucheez | Docker/CI, availability/cancellation, data persistence/recovery and host-port verification. |
| Berat Erdem Yalçın | 220201052 | SunsetEva | QA, unit additions, automated integration/E2E and exact-source reporting. |
| Kemal Efe Bilgisiçok | 230201066 | kbilgisicok | Assignment API/workspace, UI integration, inactive-control removal and caption fixes. |
| Arda Demir | 230201033 | ardmr26 | Team roster member; process work was reassigned to Toprak, no newly verified authored final work is attributed to Arda. |

## Remaining human and release steps

The release PR needs a teammate's latest-head approval. Verify main CI before tagging and building the exact-tag ZIP. Toprak uploads the final ZIP plus repository/tag/report links to Teams and verifies the submission acknowledgement. No Teams upload is performed by this document.

Every member must rehearse their own implemented work and architectural answers using the [demo/defense runbook](Demo-and-Defense.md). Actual jury time/duration and a completed group rehearsal are not recorded. Evaluator access was last checked on 26 December: mhmttemin has Read access; goksuyldrm and nedima68 Read invitations still await acceptance. The team cannot accept those invitations on their behalf.
