# Final product acceptance checklist

Owner: Toprak Daldal. Prepared 16 December 2026. Tracking: [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114).
**Execution update, 26 December:** see [actual results and limits](Acceptance-Results.md).
Manual browser checks, HTTP probes and automated suites are distinguished below; jury rehearsal remains pending.

## Run setup

Execute after Docker/UI changes merge. Follow Berke's actual clean-checkout instructions.
`docker compose up --build` is implemented and separately verified in Berke's Docker report and CI.
Toprak's local run used direct Python because Docker was absent; it is not a local Docker pass.
Record Docker/Compose prerequisites and the real start command, never a simulated success.

| Run field | Value |
| --- | --- |
| Git SHA, branch/tag and container image ID/digest | Manual baseline 57a1638; correction/test source in Acceptance-Results.md; no local container image |
| Host OS, Docker/Compose versions, effective config/port | macOS, direct Python / 18765; separate Docker CI/port evidence linked in results |
| App URL, device time zone and readiness observation | localhost/127.0.0.1:18765; local displayed future slots observed |
| UTC start/end and observer | 26 December, session from 10:52Z; Toprak account with computer assistance; see generated record timestamp |
| Disposable project/volume and cleanup owner | Local disposable SQLite and process controlled by Toprak; CI cleans its own Compose project |
| Same-source automated integration/E2E and Sonar artifacts | Current test summary linked in results; refreshed final Sonar pending |

Use disposable data, never a teammate's normal DB/volume. Create teacher T, student S
and unrelated student X with unique synthetic example.test emails. Use separate browser
profiles/isolated contexts for simultaneous roles: ordinary same-origin tabs share
localStorage. Prepare four future non-overlapping slots, a small valid synthetic PNG
and its SHA-256, an invalid text upload and an oversize fixture. Keep credentials,
tokens/codes and actual student files out of reports.

## Product cases

| Case / existing FRs | Action and observable expectation | Final result / evidence |
| --- | --- | --- |
| P-01 / 01,15 | Register T/S/X; profile has correct role/public fields. Duplicate/invalid registration shows accurate failure without another account | Manual teacher/student registration passed; outsider API setup and automated invalid/duplicate boundaries. See results. |
| P-02 / 02,15 | Try wrong role then correct login. No entry under the wrong role; correct form login opens the live workspace at the Docker URL | Manual wrong-role denial and correct teacher/student sign-in passed; automated negative-login checks. |
| P-03 / 03,04 | T invites S; X tries first and is forbidden without consuming the code; S then succeeds. Code sharing stays outside the app | Manual intended invitation acceptance passed; wrong-account boundaries automated, not manually repeated. |
| P-04 / 04,05 | Replay used code: conflict. T/S lists update and X has no private relationship. Attach real expiry/wrong-role HTTP boundary evidence too | Manual used-code replay refused and both lists updated; expiry/wrong-role boundaries automated. |
| P-05 / 06,07 | T publishes four future slots; S loads connected availability. Time zone display is correct. Invalid/past/overlap input is rejected; adjacent slots are allowed | Manual two future slots displayed correctly; invalid/past/overlap/adjacent boundaries automated. |
| P-06 / 09 | S requests slots; each accepted write creates one pending request and removes its Request lesson control. Duplicate/unknown/unconnected boundaries use real authenticated HTTP evidence | Manual two successful requests removed their controls; duplicate/identity boundaries automated. |
| P-07 / 10,11 | T approves one and rejects another; both calendars show current correct states. Invalid/unrelated transitions cannot change them | Manual approval/rejection agreed across calendars; unauthorized transitions automated. |
| P-08 / 12 | T cancels a pending request; S cancels an approved future lesson. Both calendars agree; terminal states do not reopen | Manual student cancellation of approved future lesson passed; other participant/pending combinations automated. |
| P-09 / 10,12 | Started lesson has no permitted cancel action. Authenticated participant cancellation returns 409 unchanged; competing buttons cause one write only. Use disposable boundary fixtures/automation, not production time changes | Automated started-lesson and competing-action cases passed; not manually repeated. |
| P-10 / 08 | Remove owned unused slot. Active pending/approved booking blocks removal with 409. Wrong owner/student cannot remove it | Automated HTTP removal/ownership boundaries; not manually repeated. |
| P-11 / 13,14 | T shares PNG with S; S reads details and downloads. Saved bytes/hash match; recipient/title/instructions/filename are correct. Attach real PDF/JPEG/type/size boundary tests | Manual PNG sharing, detail and browser download/hash passed; PDF/JPEG/type/size automated. |
| P-12 / 13,14 | X sees no assigned item. Separate authenticated X detail and download requests both return 403 and reveal no private data. Address-bar requests without bearer credentials are 401, not this ownership test | Independent real HTTP outsider detail/file 403, anonymous 401 and outsider list exclusion passed. |
| P-13 / 02,15 | Expired session hides private state; re-login does not replay an old write. Active account/IP cooldown rejects even correct password; another account on that IP remains usable | Automated session/limiter/re-login cases; not manually repeated in this session. |
| P-14 / 09,10,11 | Successful write followed by one injected list-refresh failure gives saved-outcome/reload guidance; reload recovers with no repeat write. Injection belongs only to the test harness | Automated failure-injection/recovery cases; no production injection or manual replay claim. |
| P-15 / 14, static policy | GET/HEAD reject server.py, DB/runtime and traversal paths. Assignment details/download remain separately authenticated | Independent GET/HEAD private source/database traversal probes returned 404. |
| P-16 / container/recovery | Recreate service, then restore Berke's consistent backup into a disposable volume. Account/connection/booking/file remain usable; record actual results, not an assumed RPO/RTO | Separate same-baseline Docker CI and Berke port/recovery evidence; no local Docker run by Toprak. |
| P-17 / jury | Each member shows and explains own real contribution; code, diagrams and report claims agree with this candidate. Run actual rehearsal when allotted time is known | Not performed. Actual group rehearsal and jury defense remain pending. |

## Recording and closure

Every case needs actual pass/fail/blocked/not-run, UTC time, observer, exact source SHA,
evidence and real defect Issue if needed. Attach the actual automated report for API,
time and concurrency boundaries; manual Computer Use is not automated E2E. Keep failures
visible until retested. Changed code requires affected-case and relevant CI/scan reruns.
This checklist's existence is not acceptance. Only Toprak submits group work in Teams;
every member must still demonstrate and explain their contribution in the jury.
