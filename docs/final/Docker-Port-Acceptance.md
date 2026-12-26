# Docker host-port acceptance check

- Develop baseline: `de14146cec11968439d0886279a065b7883b4282` (PR #126 merged).
- Runtime SHA tested: `b47cbe1874187fe19c4072077094dc7f819fb07b`.
- Environment: macOS 27.2.1 (26B131), arm64, Colima, Docker client 29.10.1,
  Engine 29.5.2, Compose 5.8.1. Chrome 159.0.8154.113 ran headless via
  Playwright 1.66.1 with a fresh browser context for each role.

## Commands and isolation

The local Colima engine used a fresh Compose project (`$p`,
`tbports-1798279642-32907`). Both configurations kept container port 8000
and mounted `${p}_tutorbridge-data` at `/app/data`.

```sh
docker compose -p "$p" up --build --wait --wait-timeout 90
curl --noproxy '*' -fsS -o /dev/null http://127.0.0.1:8000/workspace.html
export TB_E2E_PORT=18080
docker compose -p "$p" -f compose.yaml -f tests/e2e/compose.e2e.yaml config --format json
docker compose -p "$p" -f compose.yaml -f tests/e2e/compose.e2e.yaml up --force-recreate --wait --wait-timeout 90
curl --noproxy '*' -fsS -o /dev/null http://127.0.0.1:18080/workspace.html
# Repeat the force-recreate command after registration on 18080.
docker compose -p "$p" -f compose.yaml -f tests/e2e/compose.e2e.yaml up --force-recreate --wait --wait-timeout 90
# After verification, back up only the synthetic database.
docker compose -p "$p" -f compose.yaml -f tests/e2e/compose.e2e.yaml exec -T app \
  python /app/tools/sqlite_recovery.py backup > "$scratch/acceptance.sqlite3"
docker compose -p "$p" -f compose.yaml -f tests/e2e/compose.e2e.yaml down --volumes
```

The Chrome probe submitted the real forms, checked visible role-specific controls,
and recorded request origins, response status, failed requests and console errors.

| Check | 8000 | 18080 |
| --- | --- | --- |
| Compose health and `GET /workspace.html` | Healthy, HTTP 200 | Healthy, HTTP 200 |
| Synthetic teacher and student registration and login | Both passed (201 and 200) | Both passed (201 and 200) |
| Workspace role and controls | Both roles reached the expected workspace and saw their own controls | Same, on port 18080 |
| API origin and static assets | API requests stayed on port 8000. App scripts and styles returned 200 | API requests stayed on port 18080. App scripts and styles returned 200. Port 8000 refused connections |
| Browser errors | No CORS, request, or console errors in the final run | Same |

The configured Google Fonts loaded separately over HTTPS. The first run found a
404 for Chrome's implicit favicon request. The tested commit declares an inline
favicon on the three exercised pages. Neither port showed the error on recheck.

Docker inspection confirmed a different container ID after each recreation,
with the same image and writable data volume and a read-only root filesystem.
Accounts created on 8000 could log in on 18080 after the first recreation.
Accounts created on 18080 could log in again after the second. The documented
online SQLite backup command succeeded. Cleanup removed the temporary test
project and its volume, and the synthetic backup was deleted.

This check covers Docker startup, sign-in and account persistence using automated
Chrome interaction. A manual walkthrough and the full MVP journeys were outside
this run. Restore has its own Docker CI check. Toprak owns final full-flow acceptance.
