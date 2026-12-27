# Toprak Daldal — final acceptance and process preparation

Student ID: 260201315. Account: [toprakdaldal](https://github.com/toprakdaldal).
Role: Product / Requirements and final process takeover. Date: 16 December 2026.
Tracking: [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114) and [#116](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/116); branch `feature/final-toprak-acceptance`.

## Authored work

- [FR/AC/code/test mapping](../Acceptance-and-Traceability.md) for all 15 existing
  requirements and 55 AC IDs, with original story identities/priorities and PR evidence.
- [Two-role product runbook](../Acceptance-Checklist.md), covering identity/connections,
  lessons, protected files, expiry/concurrency/recovery and final Docker evidence.
- Current [backlog view](../../Initial-Product-Backlog.md), preserving dated refinement
  and distinguishing assignment from actual implementation ownership for FR-05/07.
- [Release/submission gates](../Release-and-Submission.md), plus a current-status pointer
  from the dated SRS. Requirement IDs/criteria and runtime behavior are unchanged.

## Process preparation taken over on 16 December

On 16 December I took over the planned process/evidence preparation from Arda. I authored
[Team and Process](../Team-and-Process.md), [final RACI](../RACI.md), the verified
[Contribution Index](../Contribution-Index.md), [Demo and Defense](../Demo-and-Defense.md)
and [Submission Checklist](../Submission-Checklist.md). I verified original PR authors/heads,
performed review states/URLs and evaluator access via GitHub. No new authored work,
meetings, attendance, invitation acceptance or rehearsal is attributed to Arda or invented.
These documents are part of my PR #115 and Issue #116, not Arda's account/activity.

## Verification and limits

Source: current develop `9513ef2` and reference main/tag `75985ff`, with identical trees.
Reference/ID/symbol checks and existing document/contract validation support this change;
see the associated PR/CI for commands and exact results. No new runtime acceptance pass
is claimed. Actual final Docker product acceptance, E2E/Sonar evidence, release/tag/package
and jury rehearsal remain pending their execution. Original team implementations remain
credited to their original commits/PRs, including my prior [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95).

## My defense points

The product coordinates existing tutors/students, not a marketplace. I explain the chain
from a real requirement to an AC, code, named test and reviewed PR. My invitation work
uses email-bound random codes, stored digests, strict expiry and atomic single-use
acceptance. Server role/ownership checks protect records and file access. Final product
acceptance needs an observed result on the submitted source, not just an old green badge.

## Runtime acceptance and calendar correction — 26 December

I performed computer-assisted teacher/student form journeys and eleven independent HTTP privacy/static-path probes on 57a1638, verified a browser download against its source hash, and found the Clear filters reset-order bug. I fixed the native reset scheduling and added a real browser regression in [8077300](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/80773005b661fe565f78d4ae50c408be5af70846), tracked in [#128](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/128). The test failed before the fix and passed afterwards.

The clean corrected source passed 159 unit (74.97%), 87 integration, 32 tooling, and 35 E2E-group tests (31 browser + 4 fixture checks) in the local Python environment. See [acceptance results](../Acceptance-Results.md). Docker CI/port evidence belongs to its actual runs/authors; I did not run local Docker. Final Sonar, peer-reviewed release and real team rehearsal remain separate gates.

Review PR: [#130](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/130).

## Final integration and package preparation

Independently reviewed #129 and #132, reran the real JS coverage collection and converter tests, reconciled final source/report identity, and prepared the main release documentation and a manifest-based local package workflow. Actual final tag, main CI and submitted archive identity are recorded only after their respective gates; this does not claim a completed group rehearsal or Teams upload.

Final main release review: [#133](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/133).
