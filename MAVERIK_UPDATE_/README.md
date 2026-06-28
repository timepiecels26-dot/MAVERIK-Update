# MAVERIK Iron Man-Level Update Package

This ZIP is for your development team to update the existing MAVERIK codebase into the new Iron Man-level direction.

It does **not** delete the old app. It adds new backend modules, policies, configs, docs, and endpoints on top of the current MAVERIK server.

## What this update adds

- Role-based MAVERIK access policy
- MAVERIK assistant access restricted to TPL partners and approved TPL team members
- AI trading bot gateway restricted to Lifetime Plus through Partnership memberships plus approved internal roles
- Partner membership pre-2030 recession value stored as `$2,000`
- Home Assistant smart-home control layer
- Local-first appointment/calendar system
- Voice command endpoint with OpenAI transcription support
- Market sentiment endpoint using the existing MAVERIK live market snapshots
- Business idea reasoning endpoint with Christian stewardship review
- Morning command brief endpoint
- Command audit log
- Iron Man-level configuration files
- One-command Windows update installer

## Important honesty

This is the code update/scaffold to move MAVERIK into the Iron Man-level architecture. It gives your team working endpoints and integration points. Some external services still require keys and setup:

- Home Assistant requires `HOME_ASSISTANT_URL` and `HOME_ASSISTANT_TOKEN`.
- OpenAI requires `OPENAI_API_KEY`.
- Live market data still uses your market API configuration from `config/market_api_config.json`.
- Google Calendar is local-first in this update; full Google OAuth sync should be implemented by your team in the next sprint if you want direct calendar writes.
- The AI trading bot gateway does not execute real trades. It is intentionally paper/human-approval-first until broker sandbox, risk controls, kill switch, and legal/compliance review are completed.

## Quick Windows install

1. Unzip this update package.
2. Make sure the old MAVERIK project is at:

```text
C:\MAVERIK
```

3. Open PowerShell inside the unzipped update package.
4. Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\install_update_windows.ps1 -Target "C:\MAVERIK"
```

5. Add the new `.env.ironman.example` values into your real `C:\MAVERIK\.env` file.
6. Start the server:

```powershell
cd C:\MAVERIK
.\.venv\Scripts\Activate.ps1
python -m uvicorn server.server_app:app --host 0.0.0.0 --port 8080
```

7. Open:

```text
http://localhost:8080/docs
```

8. Test:

```text
GET /ironman/health
```

## Quick macOS/Linux install

```bash
chmod +x install_update_mac_linux.sh
./install_update_mac_linux.sh /path/to/MAVERIK
```

## New endpoint group

All new endpoints are under:

```text
/ironman
```

Key endpoints:

```text
GET  /ironman/health
GET  /ironman/access-policy
POST /ironman/access/check
GET  /ironman/home/status
POST /ironman/home/devices
POST /ironman/home/action
GET  /ironman/calendar/appointments
POST /ironman/calendar/appointments
POST /ironman/command
POST /ironman/voice/command
POST /ironman/ideas/reason
GET  /ironman/markets/sentiment
GET  /ironman/morning-brief
POST /ironman/trading-bot/request
```

## Security headers

Admin endpoints require:

```text
X-MAVERIK-ADMIN-KEY: your-admin-key
```

Member-role endpoints can use:

```text
X-MAVERIK-MEMBER-TOKEN: member-token
```

or during controlled internal development:

```text
X-MAVERIK-ROLE: Founder
```

## Access rules baked in

MAVERIK Assistant:

- Founder
- Owner
- Admin
- TPL Partner
- Partner
- Partnership
- TPL Team
- Team
- Employee
- Analyst
- Moderator
- Approved Team

AI Trading Bot:

- Founder
- Owner
- Admin
- Lifetime Plus
- Lifetime+
- TPL Partner
- Partner
- Partnership
- Approved Team

Denied by default:

- Standard members
- Regular Lifetime members, unless separately approved as team/partner

## Home Assistant example

Add this to `.env`:

```env
HOME_ASSISTANT_URL=http://homeassistant.local:8123
HOME_ASSISTANT_TOKEN=your_long_lived_token
```

Then call:

```json
POST /ironman/home/action
{
  "entity_id": "light.office",
  "action": "turn_on",
  "extra": {}
}
```

## Command examples

```json
POST /ironman/command
{
  "member_id": 1,
  "role": "Founder",
  "command_text": "MAVERIK, give me my morning brief",
  "channel": "text"
}
```

```json
POST /ironman/command
{
  "member_id": 1,
  "role": "Founder",
  "command_text": "turn on light.office",
  "channel": "text"
}
```

```json
POST /ironman/command
{
  "member_id": 1,
  "role": "Founder",
  "command_text": "give me market sentiment and bias",
  "channel": "text"
}
```

## Files added by this update

```text
server/ironman_core.py
server/ironman_routes.py
server/ironman_security.py
server/home_assistant_client.py
config/access_policy.json
config/christian_values.md
config/ironman_config.json
.env.ironman.example
requirements_ironman.txt
docs/IRONMAN_ARCHITECTURE.md
docs/API_TESTS.md
docs/NEXT_SPRINT_TASKS.md
```

## Recommended next sprint

1. Add frontend tabs in `app.py` for Iron Man features.
2. Add Google Calendar OAuth sync.
3. Add full Home Assistant entity discovery UI.
4. Add local wake-word app.
5. Add mobile PWA shell.
6. Add PostgreSQL migration for production.
7. Add broker sandbox only after compliance review.
8. Add secrets manager and encrypted credentials.
9. Add automated tests and CI.
10. Add user acceptance testing with Andrew/founder account first.
