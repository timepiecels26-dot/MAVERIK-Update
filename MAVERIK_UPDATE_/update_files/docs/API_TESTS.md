# MAVERIK Iron Man API Test Cheatsheet

Start server:

```powershell
cd C:\MAVERIK
.\.venv\Scripts\Activate.ps1
python -m uvicorn server.server_app:app --host 0.0.0.0 --port 8080
```

Open:

```text
http://localhost:8080/docs
```

Use header:

```text
X-MAVERIK-ADMIN-KEY: your-admin-key
```

## 1. Health

```text
GET /ironman/health
```

Expected: `status: ok`.

## 2. Access check

```json
POST /ironman/access/check
{
  "role": "Member"
}
```

Expected: MAVERIK false, AI trading bot false.

```json
POST /ironman/access/check
{
  "role": "Lifetime Plus"
}
```

Expected: AI trading bot true, MAVERIK assistant false unless separately approved.

```json
POST /ironman/access/check
{
  "role": "Partner"
}
```

Expected: MAVERIK true, AI trading bot true.

## 3. Add Home Assistant device

```json
POST /ironman/home/devices
{
  "name": "Office Light",
  "entity_id": "light.office",
  "device_type": "light",
  "room": "Office",
  "enabled": true
}
```

## 4. Control light

Requires Home Assistant env variables.

```json
POST /ironman/home/action
{
  "entity_id": "light.office",
  "action": "turn_on",
  "extra": {}
}
```

## 5. Appointment draft

```json
POST /ironman/calendar/appointments
{
  "member_id": 1,
  "title": "TPL Partner Review",
  "start_at": "2026-07-01T10:00:00-04:00",
  "end_at": "2026-07-01T11:00:00-04:00",
  "location": "Google Meet",
  "notes": "Review MAVERIK access policy and partner offer structure."
}
```

## 6. Business idea reasoning

```json
POST /ironman/ideas/reason
{
  "member_id": 1,
  "title": "Farm-sourced restaurant partnership",
  "category": "Brand Deals",
  "idea_text": "Create a local farm-to-table TPL dinner series for partners and families."
}
```

## 7. Market sentiment

First run existing market collection:

```json
POST /market/collect
{
  "symbols": ["SPY", "QQQ"],
  "endpoint_names": ["bars_intraday", "bars_daily"]
}
```

Then run:

```text
GET /ironman/markets/sentiment?member_id=1
```

## 8. Morning brief

```text
GET /ironman/morning-brief?member_id=1
```

## 9. AI trading bot gateway

```json
POST /ironman/trading-bot/request
{
  "member_id": 1,
  "role": "Lifetime Plus",
  "symbol": "SPY",
  "strategy_context": "Educational paper test only. Trend day scenario.",
  "requested_action": "Evaluate whether a paper trade setup is valid.",
  "mode": "paper_or_human_approval_only"
}
```

Expected: allowed true, execution_enabled false.

```json
POST /ironman/trading-bot/request
{
  "member_id": 1,
  "role": "Member",
  "symbol": "SPY",
  "strategy_context": "Test",
  "requested_action": "Test",
  "mode": "paper_or_human_approval_only"
}
```

Expected: allowed false.
