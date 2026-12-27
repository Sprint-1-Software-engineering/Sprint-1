# Final release and submission preparation

Owner: Toprak Daldal. Prepared 16 December 2026 for [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114).
**Preparation only: no final tag, final Docker acceptance or final package exists yet.**
Deadline: 27 December 2026; the supplied text gives no exact cutoff hour or jury slot.
Repository: https://github.com/Sprint-1-Software-engineering/Sprint-1

## Reference and owners

Historical [v0.3.0-sprint3](https://github.com/Sprint-1-Software-engineering/Sprint-1/tree/v0.3.0-sprint3) runs with `python src/server.py`
and `http://127.0.0.1:8000/login.html`. Those are baseline local instructions, not final
one-command Docker delivery. No hosted URL is claimed.

| Owner / account | Final closure output |
| --- | --- |
| Toprak / toprakdaldal | Product acceptance, traceability, process/evidence/jury preparation and reviewed release/package |
| Berke / makucheez | Docker/run instructions, persistent volume, recovery and container CI |
| Mehmet / mehmetalidmrcgl-hue | Actual Sonar/debt evidence and current C4/UML/DB/deployment |
| Berat / SunsetEva | Executed automated integration/E2E reports and current unit-only coverage |
| Kemal / kbilgisicok | Same-origin live UI, role/error/selector readiness and UI evidence |
| Arda / ardmr26 | Team member; process authoring reassigned to Toprak, no final authored work verified yet |

Student IDs and historical authored evidence remain in [CONTRIBUTIONS.md](../../CONTRIBUTIONS.md)
and [Team Members and RACI](../Team-Members-and-RACI.md). Assigning a role is not claiming
completed work. If reassigned, use the actual author/account.

## Release gates

1. Merge focused feature PRs into develop after teammate review of their latest push.
   Preserve history and protections; no force-push, impersonation or self-approval.
2. On one combined candidate execute [product cases](Acceptance-Checklist.md) and complete
   the [FR/AC register](Acceptance-and-Traceability.md). Verify a clean one-command
   Docker/Compose launch and record prerequisites, actual URL and data/recovery evidence.
3. Collect real automated integration/E2E JUnit/log/trace artifacts, at least 50% unit-only
   production coverage including both Python modules, and a real Sonar analysis/debt/gate
   export. Record versions, scope and exact tested/analyzed source. Static analysis is
   not a test report; manual browser clicks are not an automated suite.
4. Reconcile code/architecture/current backlog and actual individual contributions. Keep
   unknown/failed/pending items visible. Verify accepted evaluator access and actual
   jury time/length; an invitation alone does not prove access.
5. Obtain teammate approval on the protected develop-to-main release. Confirm resulting
   main CI. Reuse tree-equivalent acceptance evidence only with recorded source-tree
   equivalence; otherwise rerun it. The final Sonar evidence must identify the submitted
   source and should be rerun with its release SHA/version.
6. Choose an unused final tag (proposal `v1.0.0-final`) only after reviewed main is ready.
   Do not move earlier Sprint tags or overwrite historical release assets.
7. Build the exact-tag local ZIP with code, Docker/config/run instructions, architecture/
   diagram sources and renders, integration/E2E/Sonar/debt evidence and actual team links.
   Verify archive integrity and a manifest tying source/evidence to real revisions.
   Include no runtime DB, real user files or secrets. No public ZIP asset upload.
8. Prepare English Teams content: repo, final tag/SHA, team/roles, actual Issue/PR/docs/
   diagram/test/CI/scan links and Docker start/URL. Only include a deployed URL if it
   exists. Toprak alone submits for the group by the actual Teams cutoff; all members
   still join the live demo/defense.

## Verified technical evidence and remaining closure

Technical work is integrated through #120/#127 (Docker/recovery), #118/#126 (UI),
#124/#129 (QA/report), #122/#132 (architecture/Sonar/JS coverage) and #115/#130
(Toprak's acceptance/process and calendar correction). See the
[final overview](Final-Submission-Overview.md) for sources, counts, limits and links.
The release PR must still be reviewed, main CI confirmed and an unused final tag created
before the exact-tag package is called the final submission. The group rehearsal,
actual evaluator invitation acceptance and Teams acknowledgement are human/external
steps, not fabricated by technical checks. Optional old #107 is not a release dependency.

Current process owners and gates: [Team and Process](Team-and-Process.md),
[Contribution Index](Contribution-Index.md) and [Submission Checklist](Submission-Checklist.md).
