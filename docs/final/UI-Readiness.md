# Final UI readiness

Authentication and the workspace use origin-relative /api/v1 routes. Serve
the pages and API on the same origin, including when Docker maps a different
host port. A session token is saved after the profile confirms the selected
role. The workspace uses that profile to show the appropriate controls.

## Browser selector contract

| Screen | Stable locator |
| --- | --- |
| Login | #loginForm, E-posta adresi, Şifre, role radios, Giriş yap |
| Register | #registerForm, the visible field labels and role radios |
| Connections | #invite or #accept, #connection-list, Refresh connections |
| Assignments | #share, Connected student, Share assignment, #assignment-list, #assignment-detail |
| Availability | #publish, Publish slot, Teacher combobox #slot-teacher, Load availability, Request lesson |
| Calendar | #calendar, Status combobox, Apply filters, and the booking row's action buttons |

Use role and accessible name for visible controls. Scope repeated booking
actions to their list item. Forms expose progress in role=status and errors
in role=alert.

## Verification

Windows local app at localhost:8017 and 127.0.0.1:8017, UI commit
b8858abfba10022bbcb90be3a3d70767d8ad050b. Two synthetic accounts linked
during API setup signed in through the browser. A missing role focused the
role radio. The teacher chooser was visible only for the student. The
teacher published a slot, the student requested it, and the teacher
approved and cancelled it. The requested slot action disappeared. The
teacher shared a PNG. The student opened the details and downloaded a
byte-identical copy.

- python -m unittest discover -s tests — 195 passed.
- python -m unittest discover -s tests -p integration_assignments.py — 2 passed.
- node --check src/script.js and node --check src/workspace.js — passed.

Container verification depends on the Docker integration. Browser
registration, fault cases and the automated E2E run are pending for this
revision.
