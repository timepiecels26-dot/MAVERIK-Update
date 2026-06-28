# MAVERIK Iron Man Architecture

## Purpose

MAVERIK is being upgraded from a local assistant/server into a private AI command system for Andrew, TPL partners, and approved TPL team members.

The assistant must support:

- smart-home and office control
- appointments and scheduling
- daily command briefs
- live market sentiment
- business idea reasoning
- TPL business-section updates
- Christian stewardship review
- team reminders
- restricted AI trading bot gateway
- audit logs

## Access model

MAVERIK assistant access is restricted to partners and TPL team members.

AI trading bot access is only available from Lifetime Plus through Partnership memberships, plus approved internal use.

Partner Membership pre-recession benchmark value: `$2,000`.

## Technical modules

### server/ironman_routes.py

FastAPI router mounted at `/ironman`.

### server/ironman_core.py

Core functions for command routing, database tables, appointments, smart-home actions, market sentiment, business idea reasoning, and AI trading bot gateway.

### server/ironman_security.py

Access policy loading and role checks.

### server/home_assistant_client.py

Provider-light Home Assistant REST client.

## Database additions

New SQLite tables:

- `ironman_home_devices`
- `ironman_appointments`
- `ironman_command_events`
- `ironman_business_ideas`
- `ironman_trading_bot_requests`

## OpenAI integration

The update uses the OpenAI Python SDK and the Responses API for business reasoning, market sentiment, and morning briefs. Voice transcription uses the OpenAI audio transcription API when an API key is present.

## Home Assistant integration

The first implementation uses Home Assistant's REST API:

- `GET /api/`
- `GET /api/states`
- `POST /api/services/{domain}/{service}`

MAVERIK expects entity IDs like:

- `light.office`
- `switch.desk_lamp`
- `scene.market_open`

## Calendar integration

This update is local-first. Appointments are stored in SQLite under `ironman_appointments`.

Recommended next sprint:

- Add Google OAuth user flow.
- Store encrypted refresh tokens.
- Sync local appointment drafts into Google Calendar.
- Add conflict detection.

## Trading bot gateway

This update intentionally does not execute live trades.

Default mode:

```text
paper_or_human_approval_only
```

Before live execution, require:

- broker sandbox
- risk limits
- kill switch
- human approval mode
- audit logs
- legal/compliance review
- member disclosures
- no guaranteed-profit language

## Christian values layer

Stored in:

```text
config/christian_values.md
```

Use it for:

- business reasoning
- brand decisions
- marketing review
- pricing review
- market/trading risk review
- team leadership decisions

## Production recommendations

Before production deployment, move from local SQLite to PostgreSQL, use an encrypted secrets manager, add SSO or proper auth, add automated tests, add logging/monitoring, and run a security review.
