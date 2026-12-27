# Kemal Efe Bilgisiçok — final contribution

I prepared the real login and workspace for same-origin deployment,
fixed role-specific visibility and login focus, and documented stable
selectors for the E2E owner.

- [Issue #117](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/117)
- [UI implementation](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/b8858abfba10022bbcb90be3a3d70767d8ad050b)
- [Verification and selector contract](../UI-Readiness.md)

Demo the teacher publishing a slot and the student requesting it. Explain
why same-origin routing works with a mapped host port and why the UI
preserves a successful booking decision when its follow-up calendar
refresh fails.

## Final UI polish

- [Issue #125](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/125)
- [UI commit 12a06d5](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/12a06d54406c423d6094f92bdd967af37d56d34d)
- [Pull request #126](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/126)
- [Verification](../UI-Polish-Verification.md)

I removed the inactive sign-in controls and added five descriptive table captions. I verified registration, role sign-in, wrong-password feedback, and caption rendering in the local browser.
