# MAVERIK Next Sprint Tasks

## Sprint Goal

Turn the Iron Man backend update into a polished product experience.

## Priority 1: Frontend

- Add an `Iron Man Command` tab to `app.py`.
- Add role/access checker UI.
- Add Home Assistant device list and action buttons.
- Add appointment list/create form.
- Add business idea reasoning form.
- Add market sentiment panel.
- Add morning brief button.
- Add trading bot gateway request form.

## Priority 2: Google Calendar

- Add OAuth consent flow.
- Store encrypted tokens.
- Add two-way sync for appointment drafts.
- Add calendar conflict detection.
- Add appointment confirmation flow.

## Priority 3: Voice

- Add desktop/local microphone capture app.
- Add push-to-talk first.
- Add wake word later.
- Add text-to-speech response playback.
- Add command confirmation before risky actions.

## Priority 4: Home Assistant

- Add entity discovery.
- Add favorite devices.
- Add rooms.
- Add scenes: Market Open, Deep Work, Meeting, Shutdown.
- Add confirmation rules for locks/security devices.

## Priority 5: Security

- Replace dev role header with proper login/session.
- Add per-member permissions.
- Encrypt secrets.
- Add audit log viewer.
- Add admin-only emergency disable toggles.

## Priority 6: Trading Bot Safety

- Paper trading only.
- Add broker sandbox integration.
- Add max risk/day.
- Add max trades/day.
- Add allowed instruments.
- Add human approval toggle.
- Add kill switch.
- Add compliance review before any member-facing use.

## Priority 7: Production Infrastructure

- Move from SQLite to PostgreSQL.
- Add Docker Compose for full stack.
- Add reverse proxy.
- Add HTTPS.
- Add backups.
- Add monitoring.
- Add CI tests.
