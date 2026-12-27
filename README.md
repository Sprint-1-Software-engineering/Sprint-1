# TutorBridge

A web platform for private tutors and their existing students. The first release covers connections, lesson scheduling and assignment sharing.

## Final product — December 2026

Run the application from this repository root:

```sh
docker compose up --build
```

Open `http://127.0.0.1:8000/register.html`, create teacher/student accounts and sign in.
Use the live workspace for invitations, lessons and private assignments. See the
[final submission overview](docs/final/Final-Submission-Overview.md) for team information,
Docker/recovery instructions, architecture, tests, Sonar/debt and exact-source evidence.
The GitHub final tag and packaged manifest identify the actual submitted release.

## Documents

- [Final team/process and responsibility index](docs/final/Team-and-Process.md)
- [Final live demo and defense preparation](docs/final/Demo-and-Defense.md)
- [Final submission checklist and human release gates](docs/final/Submission-Checklist.md)

- [Final acceptance and traceability](docs/final/Acceptance-and-Traceability.md)
- [Final product acceptance checklist and executed evidence](docs/final/Acceptance-Checklist.md)
- [Final release and submission gates](docs/final/Release-and-Submission.md)

- [Project Proposal and System Vision](docs/Project-Proposal-and-System-Vision.md)
- [System Boundary](docs/diagrams/system-boundary.svg)
- [Roles and RACI](docs/Team-Members-and-RACI.md)
- [OpenAPI Draft](docs/Openapi.yaml)
- [Sprint 2 Architecture and diagrams](docs/sprint-2/Architecture.md)
- [Git-Flow Workflow](docs/Git-Flow-Workflow.md)
- [Initial Product Backlog](docs/Initial-Product-Backlog.md)
- [Individual Contributions](CONTRIBUTIONS.md)
- [MIT License](LICENSE.md)

## Historical Sprint 3 MVP integration instructions

The current integration branch includes registration and login, teacher/student connections,
availability, lesson requests and decisions, participant cancellation, and protected
assignment sharing and download. Use the English workspace for live features. The older
academic dashboard pages contain sample data and are not the MVP entry point.

Run from the repository root with Python 3.12 or newer:

```sh
python src/server.py
```

Open `http://127.0.0.1:8000/register.html`, create separate teacher and student accounts,
and sign in at `http://127.0.0.1:8000/login.html`. Successful login opens the workspace.
The teacher creates an invitation; the intended student accepts its code. The teacher
can then publish slots and share assignments with that student.

Data is stored locally in `data/tutorbridge.db`. Use synthetic data for demonstrations.
This standard-library HTTP server is a local MVP, without a public deployment or HTTPS.
AI and parent features remain outside this release.

- [Sprint 3 integration and submission status](docs/sprint-3/Integration-and-Submission.md)
- [Unit coverage instructions](docs/sprint-3/Unit-Coverage.md)
- [Kemal's browser verification](docs/sprint-3/Lesson-Workspace-Verification.md)
- [Independent QA evidence](docs/sprint-3/Independent-Verification.md)

Sprint 1 and Sprint 2 documents below describe their dated deliverables. Their earlier
implementation-status statements do not replace the current Sprint 3 integration report.

## Sprint 2 requirements and delivery candidate

- [Sprint 2 submission overview](docs/sprint-2/Submission-Overview.md)
- [Detailed SRS](docs/sprint-2/SRS.md)
- [Refined product backlog](docs/Initial-Product-Backlog.md)
- [Stakeholder validation guide](docs/sprint-2/Stakeholder-Validation-Guide.md)
- [NFR and quality measures](docs/sprint-2/NFR-and-Quality-Measures.md)
- [Review and test plan](docs/sprint-2/Review-and-Test-Plan.md)
- [UI/UX handoff](docs/sprint-2/UI-UX.md)
- [Team and process](docs/sprint-2/Team-and-Process.md)
- [Cross-artifact traceability](docs/sprint-2/Traceability.md)

These requirements are prepared for peer review under [Issue #59](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/59). PR #58 is merged and provides the local auth implementation input. The profile addition and unresolved technology decisions are identified in the SRS. The architecture proposal and editable diagrams were merged in [PR #70](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/70), not presented as a fully implemented or production-approved system. The Figma/UI-UX work is complete via merged [PR #69](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/69); NFR and test records are integrated through PR #73/#77/#80. Final decisions and release checks remain open.

## Sprint 2 environment and delivery

- [Local Development and Delivery](docs/sprint-2/Local-Development-and-Delivery.md): exact reference setup, storage, commands and known gaps.
- [Deployment and Recovery Handoff](docs/sprint-2/Deployment-and-Recovery.md): current local behavior and proposed deployment/data decisions.
- [Verification Report](docs/sprint-2/Verification-Report.md): actual checks and their limits, including the remaining input and browser validation scope.
- [Submission Checklist](docs/sprint-2/Submission-Checklist.md): required groups, owners, access, reviews and release gates.

The existing Sprint 1 checks validates documents/contracts. Sprint 2 structural validation and local auth smoke have separate scopes; an absent backend is not reported as tested. The supplied Sprint 2 Teams text does not mandate ZIP; confirm live instructions before submission.

## Sprint 1 Teams submission (historical)

One team member submits one ZIP containing all Sprint 1 documents and includes the repository URL in the Teams description. Proposal and Vision share one file; the diagram, contribution records and license are included. Check that the ZIP opens and matches the reviewed release tag.

Keep `mhmttemin` and `goksuyldrm` access, and add `nedima68` as required by the extra announcement. All three need at least Read access to this organization repository. Confirm that invitations are accepted, even though the repository is public.

The Proposal includes the team's 3 November 2026 conversation with one mathematics/software tutor. It records the current process, reported problem and response to the proposed system. Frequency and time cost are unmeasured; no broader validation or usability result is claimed.

Before submission, finish the missing individual work links and review this revision. At the latest access check, `mhmttemin` had Read; `goksuyldrm` and `nedima68` were not listed. No access changes are made by this document update. Open tasks: [Issue #5](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/5).
