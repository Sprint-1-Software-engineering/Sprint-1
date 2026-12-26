# Final UI polish verification

The UI was tested at [12a06d5](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/12a06d54406c423d6094f92bdd967af37d56d34d), based on develop 579a431 with #122 merged.

- src/login.html removes the inactive password-reset link and remember-me checkbox.
- src/courses.html and src/student_main_page.html describe student course tables.
- src/teacher_courses.html, src/teacher_materials.html, and src/teacher_students.html describe the teaching, materials, and student tables.
- The historical Sonar report is preserved. A fresh Sonar scan is pending.

On Windows with an isolated SQLite database, the real Python service ran at 127.0.0.1:8023. Computer Use verified both synthetic registrations, correct role workspaces after sign-in, the wrong-password message, and the absence of the two inactive controls. All five captions rendered above their table headers.

| Command | Result |
| --- | --- |
| python tests/run_final_tests.py unit integration tooling --output reports | 159 unit, 87 integration, 32 tooling passed |
| python scripts/check_submission.py and python scripts/check_sprint2.py | Passed with PYTHONUTF8=1 |
| node --check src/script.js and node --check src/workspace.js | Passed |
| git diff origin/develop --check | Passed |
| bash tests/e2e/run_docker.sh reports | Windows checkout produced a CRLF shell error. Docker was absent on Windows and in Ubuntu WSL. |
| python tests/run_final_tests.py --require-complete --output reports | Incomplete because the Docker E2E report was absent. |

## GitHub Actions verification

The final test log records PR head d67982fad4ee9c5f4651e7a1d122d1457ac2ed58
and the tested merge checkout 23e9949c3d8304b4d97543c5d9937c3a6b9f6618.
GitHub Actions on Ubuntu passed 159 Python unit tests with 74.97% unit
coverage, 87 HTTP integration tests, and 32 tooling checks. The automated
Docker suite passed 30 browser tests and 4 test-harness checks on host
port 52035. The separate Docker startup, persistence, and recovery
workflow also passed.

- [Final tests and Docker browser E2E](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51929663115)
- [Docker startup, persistence, and recovery](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51929663111)

Docker was unavailable on the local Windows host, so the local attempt
above did not run a container. The full manual Computer Use pass against
Docker on both the default and alternate host ports remains pending.
