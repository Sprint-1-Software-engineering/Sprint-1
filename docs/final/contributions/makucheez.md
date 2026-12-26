# Osman Berke Özdemir — Final contribution

[Issue #119](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/119) ·
[PR #120](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/120) ·
[Implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/481046f5cd3c2d59efb627298709b34dd25342af)

Packaged the existing app for one-command Compose startup. Added optional host,
port and database environment settings, a non-root image, persistent SQLite
storage, a readiness probe and an isolated container verification workflow.

The 20 December 2026 [Docker CI run](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/50668060709)
tested merge checkout `02d15e0d5e970bd8117537f748e9db7e82aeed55`. The amd64
image measured 43,361,246 bytes. Real registration, login, invitation acceptance
and assignment upload/download passed inside the intended container. Fresh
login, the relationship and byte-for-byte file access passed after container
replacement and after restore into a separate empty volume. The live snapshot
completed within the timer's first second. Restore through verified HTTP access
took 7 seconds in this small synthetic rehearsal. The
[CI artifact](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/50668060709/artifacts/17383241548)
contains the exact run measurements. No production recovery objective is claimed.

Local Python 3.12 verification passed 195 discovered tests, two selected assignment
integration tests, all 17 auth smoke probes and both document checks. The
[PR coverage run](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/50668060752)
passed 96 unit tests at 52.58% production statement coverage.

Run the product with `docker compose up --build`. See [startup](../Docker-and-Run.md)
and [recovery](../Recovery.md). Independent review and final team integration are pending.

## Final host-port follow-up

Verified Docker on loopback ports 8000 and 18080 with Chrome and synthetic
teacher and student accounts. Confirmed API origins, role controls and account
persistence across container recreation. Fixed the implicit favicon 404 on
the three exercised pages. See the [host-port report](../Docker-Port-Acceptance.md),
[tested source commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/b47cbe1874187fe19c4072077094dc7f819fb07b)
and [Issue #119](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/119).
