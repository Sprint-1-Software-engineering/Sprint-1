# Final RACI

Current final preparation, 16 December 2026. Toprak owns the process takeover tracked
in Issue #116. This assigns responsibility; it does not claim completion or authorship.
Historical role assignments remain in ../Team-Members-and-RACI.md.

R = does the work; A = accountable for the result; C = consulted; I = informed.
A/R combines both. Every row below has exactly one A and at least one R.

| Final work | Toprak | Mehmet | Berat | Berke | Kemal | Arda |
| --- | --- | --- | --- | --- | --- | --- |
| Product scope, backlog and acceptance | A/R | C | C | C | C | I |
| Current architecture and database/deployment views | C | A/R | C | C | C | I |
| Docker start, persistence and recovery | C | C | C | A/R | C | I |
| Same-origin live UI and error/role readiness | C | C | C | C | A/R | I |
| Automated integration/E2E and unit coverage reports | C | C | A/R | C | C | I |
| SonarQube analysis and technical debt evidence | C | A/R | C | C | C | I |
| Process, evidence index and submission checklist | A/R | R | R | R | R | I |
| Jury runbook and rehearsal coordination | A/R | R | R | R | R | R |
| Final integration, release and Teams submission | A/R | C | C | C | I | I |

R on the evidence row means each actual contributor supplies/verifies their own record;
Toprak aggregates it. R on jury preparation means participation and explaining one's own
verified contribution, not proof that such work or attendance already exists. Arda's
process authoring task is not included there: Toprak has taken it over.

## Independent peer review

A in this table never authorizes self-approval or bypassing branch protection. Suggested
review pairing, subject to availability and actual latest-head inspection:

| PR scope | Author/lead | Suitable independent reviewer |
| --- | --- | --- |
| Toprak's acceptance/process preparation (#115) | Toprak | Mehmet or Berke |
| Docker/config | Berke | Mehmet; Berat for independent runtime verification |
| UI | Kemal | Berat |
| Integration/E2E automation | Berat | Kemal; Berke for container wiring |
| Sonar/architecture | Mehmet | Berke; Berat for imported test/coverage scope |
| Final develop-to-main release | Toprak | A teammate who can explain and inspect the final source |

These are review assignments/proposals, not performed approvals. Record the actual review
URL, state and reviewed SHA. A dismissed approval remains historical participation and
cannot be substituted for an approval on the newest head.
