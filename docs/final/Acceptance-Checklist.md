# Final product acceptance checklist

Owner: Toprak Daldal. Prepared 16 December 2026. Tracking: [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114).
**All final-run results below are pending.** This is the product-owner runbook;
automated E2E remains Berat's separate deliverable.

## Run setup

Execute after Docker/UI changes merge. Follow Berke's actual clean-checkout instructions.
The proposed `docker compose up --build` is not yet implemented/verified in this baseline.
Record Docker/Compose prerequisites and the real start command, never a simulated success.

| Run field | Value |
| --- | --- |
| Git SHA, branch/tag and container image ID/digest | Pending |
| Host OS, Docker/Compose versions, effective config/port | Pending |
| App URL, device time zone and readiness observation | Pending |
| UTC start/end and observer | Pending |
| Disposable project/volume and cleanup owner | Pending |
| Same-source automated integration/E2E and Sonar artifacts | Pending |

Use disposable data, never a teammate's normal DB/volume. Create teacher T, student S
and unrelated student X with unique synthetic example.test emails. Use separate browser
profiles/isolated contexts for simultaneous roles: ordinary same-origin tabs share
localStorage. Prepare four future non-overlapping slots, a small valid synthetic PNG
and its SHA-256, an invalid text upload and an oversize fixture. Keep credentials,
tokens/codes and actual student files out of reports.

## Product cases

| Case / existing FRs | Action and observable expectation | Final result / evidence |
| --- | --- | --- |
| P-01 / 01,15 | Register T/S/X; profile has correct role/public fields. Duplicate/invalid registration shows accurate failure without another account | Pending |
| P-02 / 02,15 | Try wrong role then correct login. No entry under the wrong role; correct form login opens the live workspace at the Docker URL | Pending |
| P-03 / 03,04 | T invites S; X tries first and is forbidden without consuming the code; S then succeeds. Code sharing stays outside the app | Pending |
| P-04 / 04,05 | Replay used code: conflict. T/S lists update and X has no private relationship. Attach real expiry/wrong-role HTTP boundary evidence too | Pending |
| P-05 / 06,07 | T publishes four future slots; S loads connected availability. Time zone display is correct. Invalid/past/overlap input is rejected; adjacent slots are allowed | Pending |
| P-06 / 09 | S requests slots; each accepted write creates one pending request and removes its Request lesson control. Duplicate/unknown/unconnected boundaries use real authenticated HTTP evidence | Pending |
| P-07 / 10,11 | T approves one and rejects another; both calendars show current correct states. Invalid/unrelated transitions cannot change them | Pending |
| P-08 / 12 | T cancels a pending request; S cancels an approved future lesson. Both calendars agree; terminal states do not reopen | Pending |
| P-09 / 10,12 | Started lesson has no permitted cancel action. Authenticated participant cancellation returns 409 unchanged; competing buttons cause one write only. Use disposable boundary fixtures/automation, not production time changes | Pending |
| P-10 / 08 | Remove owned unused slot. Active pending/approved booking blocks removal with 409. Wrong owner/student cannot remove it | Pending |
| P-11 / 13,14 | T shares PNG with S; S reads details and downloads. Saved bytes/hash match; recipient/title/instructions/filename are correct. Attach real PDF/JPEG/type/size boundary tests | Pending |
| P-12 / 13,14 | X sees no assigned item. Separate authenticated X detail and download requests both return 403 and reveal no private data. Address-bar requests without bearer credentials are 401, not this ownership test | Pending |
| P-13 / 02,15 | Expired session hides private state; re-login does not replay an old write. Active account/IP cooldown rejects even correct password; another account on that IP remains usable | Pending |
| P-14 / 09,10,11 | Successful write followed by one injected list-refresh failure gives saved-outcome/reload guidance; reload recovers with no repeat write. Injection belongs only to the test harness | Pending |
| P-15 / 14, static policy | GET/HEAD reject server.py, DB/runtime and traversal paths. Assignment details/download remain separately authenticated | Pending |
| P-16 / container/recovery | Recreate service, then restore Berke's consistent backup into a disposable volume. Account/connection/booking/file remain usable; record actual results, not an assumed RPO/RTO | Pending |
| P-17 / jury | Each member shows and explains own real contribution; code, diagrams and report claims agree with this candidate. Run actual rehearsal when allotted time is known | Pending |

## Recording and closure

Every case needs actual pass/fail/blocked/not-run, UTC time, observer, exact source SHA,
evidence and real defect Issue if needed. Attach the actual automated report for API,
time and concurrency boundaries; manual Computer Use is not automated E2E. Keep failures
visible until retested. Changed code requires affected-case and relevant CI/scan reruns.
This checklist's existence is not acceptance. Only Toprak submits group work in Teams;
every member must still demonstrate and explain their contribution in the jury.
