"""
MAVERIK Iron Man-level core layer.

Adds the command-system pieces on top of the existing MAVERIK server:
- access-policy checks
- smart home actions through Home Assistant
- local-first appointments
- voice-command transcription endpoint support
- business idea reasoning with Christian stewardship review
- market sentiment briefs using the existing market snapshot database
- AI trading bot gateway with restricted eligibility and paper/approval-first guardrails
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from dotenv import load_dotenv
from openai import OpenAI

from .home_assistant_client import HomeAssistantClient
from .ironman_security import explain_access, role_has_maverik_access, role_has_trading_bot_access
from .server_core import (
    DB_LOCK,
    DB_PATH,
    db,
    get_member,
    json_dumps,
    json_loads,
    latest_snapshot,
    list_business_sections,
    list_tasks,
    make_market_text_brief,
    rows_to_dicts,
    utc_now,
)

load_dotenv()

SERVER_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SERVER_DIR.parent
CONFIG_DIR = PROJECT_DIR / "config"
IRONMAN_CONFIG_PATH = CONFIG_DIR / "ironman_config.json"
CHRISTIAN_VALUES_PATH = CONFIG_DIR / "christian_values.md"

DEFAULT_IRONMAN_CONFIG: Dict[str, Any] = {
    "version": "3.0.0-ironman",
    "system_name": "MAVERIK",
    "meaning": "Mission-Aligned Virtual Executive for Research, Insight, and Kingdom Stewardship",
    "default_timezone": "America/New_York",
    "home_assistant": {
        "enabled": False,
        "base_url": "http://homeassistant.local:8123",
        "token_env": "HOME_ASSISTANT_TOKEN",
        "request_timeout_seconds": 15,
    },
    "voice": {
        "enabled": True,
        "transcription_model": "gpt-4o-mini-transcribe",
        "tts_model": "gpt-4o-mini-tts",
        "realtime_model": "gpt-realtime-2",
        "voice_name": "verse",
    },
    "model_router": {
        "fast_model": "gpt-4o-mini",
        "reasoning_model": "gpt-5.5",
        "voice_model": "gpt-realtime-2",
        "market_model": "gpt-4o-mini",
        "fallback_model": "gpt-4o-mini",
    },
    "safety": {
        "trading_bot_default_mode": "paper_or_human_approval_only",
        "require_admin_for_device_actions": True,
        "require_admin_for_scene_actions": True,
    },
}

DEFAULT_CHRISTIAN_VALUES = """# MAVERIK Christian Values Layer\n\nCore values: stewardship over greed, truth over hype, discipline over impulse, service over vanity, wisdom over fear, risk awareness over reckless confidence, and long-term faithfulness over short-term flexing.\n"""


def load_json_file(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json_file(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_ironman_config() -> Dict[str, Any]:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not IRONMAN_CONFIG_PATH.exists():
        write_json_file(IRONMAN_CONFIG_PATH, DEFAULT_IRONMAN_CONFIG)
    raw = load_json_file(IRONMAN_CONFIG_PATH, {})
    merged = {**DEFAULT_IRONMAN_CONFIG, **raw}
    merged["home_assistant"] = {**DEFAULT_IRONMAN_CONFIG["home_assistant"], **raw.get("home_assistant", {})}
    merged["voice"] = {**DEFAULT_IRONMAN_CONFIG["voice"], **raw.get("voice", {})}
    merged["model_router"] = {**DEFAULT_IRONMAN_CONFIG["model_router"], **raw.get("model_router", {})}
    merged["safety"] = {**DEFAULT_IRONMAN_CONFIG["safety"], **raw.get("safety", {})}
    return merged


def save_ironman_config(config: Dict[str, Any]) -> Dict[str, Any]:
    merged = {**load_ironman_config(), **config}
    write_json_file(IRONMAN_CONFIG_PATH, merged)
    return merged


def load_christian_values() -> str:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CHRISTIAN_VALUES_PATH.exists():
        CHRISTIAN_VALUES_PATH.write_text(DEFAULT_CHRISTIAN_VALUES, encoding="utf-8")
    return CHRISTIAN_VALUES_PATH.read_text(encoding="utf-8")


def _openai_client(api_key: Optional[str] = None) -> Optional[OpenAI]:
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    return OpenAI(api_key=key)


def _model(name: str = "fast_model") -> str:
    cfg = load_ironman_config()
    env_map = {
        "fast_model": "MAVERIK_FAST_MODEL",
        "reasoning_model": "MAVERIK_REASONING_MODEL",
        "voice_model": "MAVERIK_VOICE_MODEL",
        "market_model": "MAVERIK_MARKET_MODEL",
    }
    env_name = env_map.get(name)
    if env_name and os.getenv(env_name):
        return os.getenv(env_name, "")
    return cfg.get("model_router", {}).get(name) or cfg.get("model_router", {}).get("fallback_model") or "gpt-4o-mini"


def setup_ironman_database() -> None:
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS ironman_home_devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                platform TEXT DEFAULT 'home_assistant',
                entity_id TEXT NOT NULL,
                device_type TEXT DEFAULT '',
                room TEXT DEFAULT '',
                enabled INTEGER DEFAULT 1,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ironman_appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER,
                title TEXT NOT NULL,
                start_at TEXT NOT NULL,
                end_at TEXT DEFAULT '',
                location TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                provider TEXT DEFAULT 'local',
                provider_event_id TEXT DEFAULT '',
                status TEXT DEFAULT 'Scheduled',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ironman_command_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER,
                command_text TEXT NOT NULL,
                intent TEXT DEFAULT '',
                payload_json TEXT DEFAULT '{}',
                result_json TEXT DEFAULT '{}',
                channel TEXT DEFAULT 'text',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ironman_business_ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER,
                title TEXT NOT NULL,
                category TEXT DEFAULT 'General',
                idea_text TEXT NOT NULL,
                business_reasoning TEXT DEFAULT '',
                christian_values_review TEXT DEFAULT '',
                risk_review TEXT DEFAULT '',
                next_steps TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ironman_trading_bot_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER,
                symbol TEXT DEFAULT '',
                strategy_context TEXT DEFAULT '',
                requested_action TEXT DEFAULT '',
                mode TEXT DEFAULT 'paper_or_human_approval_only',
                access_allowed INTEGER DEFAULT 0,
                status TEXT DEFAULT 'Draft',
                result_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL
            );
            """
        )


def record_command(member_id: Optional[int], command_text: str, intent: str, payload: Dict[str, Any], result: Dict[str, Any], channel: str = "text") -> Dict[str, Any]:
    setup_ironman_database()
    with db() as conn:
        cur = conn.execute(
            """
            INSERT INTO ironman_command_events(member_id, command_text, intent, payload_json, result_json, channel, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (member_id, command_text, intent, json_dumps(payload), json_dumps(result), channel, utc_now()),
        )
        event_id = cur.lastrowid
    return {"event_id": event_id, "intent": intent, "result": result}


def list_command_events(limit: int = 100) -> List[Dict[str, Any]]:
    setup_ironman_database()
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM ironman_command_events ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    data = rows_to_dicts(rows)
    for row in data:
        row["payload"] = json_loads(row.pop("payload_json", "{}"), {})
        row["result"] = json_loads(row.pop("result_json", "{}"), {})
    return data


def upsert_home_device(payload: Dict[str, Any]) -> Dict[str, Any]:
    setup_ironman_database()
    now = utc_now()
    with db() as conn:
        if payload.get("id"):
            conn.execute(
                """
                UPDATE ironman_home_devices
                SET name=?, platform=?, entity_id=?, device_type=?, room=?, enabled=?, notes=?, updated_at=?
                WHERE id=?
                """,
                (
                    payload.get("name", "Unnamed device"),
                    payload.get("platform", "home_assistant"),
                    payload.get("entity_id", ""),
                    payload.get("device_type", ""),
                    payload.get("room", ""),
                    1 if payload.get("enabled", True) else 0,
                    payload.get("notes", ""),
                    now,
                    payload["id"],
                ),
            )
            device_id = payload["id"]
        else:
            cur = conn.execute(
                """
                INSERT INTO ironman_home_devices(name, platform, entity_id, device_type, room, enabled, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.get("name", "Unnamed device"),
                    payload.get("platform", "home_assistant"),
                    payload.get("entity_id", ""),
                    payload.get("device_type", ""),
                    payload.get("room", ""),
                    1 if payload.get("enabled", True) else 0,
                    payload.get("notes", ""),
                    now,
                    now,
                ),
            )
            device_id = cur.lastrowid
    return get_home_device(device_id)


def get_home_device(device_id: int) -> Dict[str, Any]:
    setup_ironman_database()
    with db() as conn:
        row = conn.execute("SELECT * FROM ironman_home_devices WHERE id=?", (device_id,)).fetchone()
    if not row:
        raise ValueError("Home device not found")
    return dict(row)


def list_home_devices(enabled_only: bool = False) -> List[Dict[str, Any]]:
    setup_ironman_database()
    with db() as conn:
        if enabled_only:
            rows = conn.execute("SELECT * FROM ironman_home_devices WHERE enabled=1 ORDER BY room, name").fetchall()
        else:
            rows = conn.execute("SELECT * FROM ironman_home_devices ORDER BY room, name").fetchall()
    return rows_to_dicts(rows)


def home_status() -> Dict[str, Any]:
    cfg = load_ironman_config().get("home_assistant", {})
    client = HomeAssistantClient(
        base_url=os.getenv("HOME_ASSISTANT_URL") or cfg.get("base_url"),
        token=os.getenv(cfg.get("token_env", "HOME_ASSISTANT_TOKEN")) or os.getenv("HOME_ASSISTANT_TOKEN"),
        timeout=int(cfg.get("request_timeout_seconds") or 15),
    )
    return client.status()


def control_home_entity(entity_id: str, action: str, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    cfg = load_ironman_config().get("home_assistant", {})
    client = HomeAssistantClient(
        base_url=os.getenv("HOME_ASSISTANT_URL") or cfg.get("base_url"),
        token=os.getenv(cfg.get("token_env", "HOME_ASSISTANT_TOKEN")) or os.getenv("HOME_ASSISTANT_TOKEN"),
        timeout=int(cfg.get("request_timeout_seconds") or 15),
    )
    return client.control_entity(entity_id, action, extra or {})


def create_appointment(payload: Dict[str, Any]) -> Dict[str, Any]:
    setup_ironman_database()
    now = utc_now()
    with db() as conn:
        cur = conn.execute(
            """
            INSERT INTO ironman_appointments(member_id, title, start_at, end_at, location, notes, provider, provider_event_id, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.get("member_id"),
                payload.get("title") or "Appointment",
                payload.get("start_at") or now,
                payload.get("end_at") or "",
                payload.get("location") or "",
                payload.get("notes") or "",
                payload.get("provider") or "local",
                payload.get("provider_event_id") or "",
                payload.get("status") or "Scheduled",
                now,
                now,
            ),
        )
        appt_id = cur.lastrowid
    return get_appointment(appt_id)


def get_appointment(appointment_id: int) -> Dict[str, Any]:
    setup_ironman_database()
    with db() as conn:
        row = conn.execute("SELECT * FROM ironman_appointments WHERE id=?", (appointment_id,)).fetchone()
    if not row:
        raise ValueError("Appointment not found")
    return dict(row)


def list_appointments(member_id: Optional[int] = None, limit: int = 100) -> List[Dict[str, Any]]:
    setup_ironman_database()
    with db() as conn:
        if member_id:
            rows = conn.execute(
                "SELECT * FROM ironman_appointments WHERE member_id=? ORDER BY start_at ASC LIMIT ?",
                (member_id, limit),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM ironman_appointments ORDER BY start_at ASC LIMIT ?", (limit,)).fetchall()
    return rows_to_dicts(rows)


def _fallback_business_reasoning(title: str, idea_text: str, category: str) -> Dict[str, Any]:
    return {
        "title": title,
        "category": category,
        "business_reasoning": (
            "This idea should be judged by fit with TPL's core lifestyle promise, cost to execute, "
            "recurring revenue potential, operational complexity, brand-trust impact, and recession resilience."
        ),
        "christian_values_review": (
            "Review this idea through stewardship, truthfulness, service, patience, and integrity. "
            "Avoid manipulative selling, hype, greed-first positioning, and promises that cannot be backed up."
        ),
        "risk_review": (
            "Have the team check legal/compliance exposure, payroll/tax implications, customer expectations, "
            "cash requirements, and whether the offer could harm TPL trust."
        ),
        "next_steps": (
            "1) Define the target user. 2) Estimate cost and margin. 3) Write a 1-page offer brief. "
            "4) Add disclaimers if markets/money are involved. 5) Test with a small controlled group."
        ),
        "ai_used": False,
    }


def reason_business_idea(member_id: Optional[int], title: str, idea_text: str, category: str = "General", api_key: Optional[str] = None) -> Dict[str, Any]:
    setup_ironman_database()
    values = load_christian_values()
    client = _openai_client(api_key)
    if not client:
        result = _fallback_business_reasoning(title, idea_text, category)
    else:
        prompt = f"""
You are MAVERIK, a private Christian-valued executive AI for Time Piece Lifestyle LLC.
TPL sells a lifestyle and attitude: disciplined ambition, premium presentation, market responsibility, and Christian stewardship.

Christian values layer:
{values}

Analyze this business idea with detailed reasoning.
Title: {title}
Category: {category}
Idea: {idea_text}

Return clear sections:
1. Executive judgment
2. Why it fits or does not fit TPL
3. Christian stewardship review
4. Revenue/margin logic
5. Recession-resilience review
6. Operational requirements
7. Risks and professional-review flags
8. Next 7 steps
""".strip()
        response = client.responses.create(
            model=_model("reasoning_model"),
            input=prompt,
        )
        text = getattr(response, "output_text", "") or str(response)
        result = {
            "title": title,
            "category": category,
            "business_reasoning": text,
            "christian_values_review": "Included inside the reasoning output.",
            "risk_review": "Included inside the reasoning output.",
            "next_steps": "See reasoning output.",
            "ai_used": True,
        }
    with db() as conn:
        cur = conn.execute(
            """
            INSERT INTO ironman_business_ideas(member_id, title, category, idea_text, business_reasoning, christian_values_review, risk_review, next_steps, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                member_id,
                title,
                category,
                idea_text,
                result.get("business_reasoning", ""),
                result.get("christian_values_review", ""),
                result.get("risk_review", ""),
                result.get("next_steps", ""),
                utc_now(),
            ),
        )
        result["idea_id"] = cur.lastrowid
    return result


def list_business_ideas(member_id: Optional[int] = None, limit: int = 100) -> List[Dict[str, Any]]:
    setup_ironman_database()
    with db() as conn:
        if member_id:
            rows = conn.execute(
                "SELECT * FROM ironman_business_ideas WHERE member_id=? ORDER BY id DESC LIMIT ?",
                (member_id, limit),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM ironman_business_ideas ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return rows_to_dicts(rows)


def market_sentiment(member_id: Optional[int] = None, api_key: Optional[str] = None) -> Dict[str, Any]:
    snap = latest_snapshot()
    if not snap:
        return {
            "ok": False,
            "message": "No live market snapshot is stored yet. Run POST /market/collect first.",
            "educational_only": True,
        }
    base_brief = make_market_text_brief(member=get_member(member_id) if member_id else None)
    client = _openai_client(api_key)
    if not client:
        return {
            "ok": True,
            "sentiment": base_brief,
            "ai_used": False,
            "educational_only": True,
            "snapshot_id": snap.get("snapshot_id"),
        }
    prompt = f"""
You are MAVERIK's market sentiment desk.
Create an educational market sentiment brief only, not financial advice and not trade signals.
Use the latest snapshot summary below and produce:
- overall market tone
- bullish case
- bearish case
- range/chop case
- confirmation checklist
- invalidation areas
- risk reminders
- journal questions
- Christian stewardship reminder against greed/fear

Snapshot summary:
{base_brief}
""".strip()
    response = client.responses.create(model=_model("market_model"), input=prompt)
    text = getattr(response, "output_text", "") or str(response)
    return {"ok": True, "sentiment": text, "ai_used": True, "educational_only": True, "snapshot_id": snap.get("snapshot_id")}


def morning_brief(member_id: Optional[int] = None, api_key: Optional[str] = None) -> Dict[str, Any]:
    member = get_member(member_id) if member_id else None
    member_tasks = list_tasks(member_id=member_id, status="Open")[:20]
    sections = list_business_sections()
    appts = list_appointments(member_id=member_id, limit=20)
    market = market_sentiment(member_id=member_id, api_key=None)
    payload = {
        "member": member,
        "open_tasks": member_tasks,
        "appointments": appts,
        "business_sections": sections,
        "market_sentiment": market,
        "values": load_christian_values(),
    }
    client = _openai_client(api_key)
    if not client:
        return {"ok": True, "brief": payload, "ai_used": False}
    prompt = f"""
Create MAVERIK's morning command brief.
Audience: {member.get('display_name') if member else 'Andrew / TPL leadership'}.
Use this JSON context:
{json.dumps(payload, ensure_ascii=False, indent=2)[:30000]}

Return:
1. Today's command focus
2. Market sentiment summary with educational disclaimer
3. Schedule/appointments
4. Top tasks
5. Team/business-section priorities
6. Risks or bottlenecks
7. One Christian stewardship reflection
8. End with a concise command checklist
""".strip()
    response = client.responses.create(model=_model("reasoning_model"), input=prompt)
    text = getattr(response, "output_text", "") or str(response)
    return {"ok": True, "brief": text, "ai_used": True}


def trading_bot_gateway(member_id: Optional[int], role: Optional[str], payload: Dict[str, Any]) -> Dict[str, Any]:
    setup_ironman_database()
    allowed = role_has_trading_bot_access(role)
    mode = payload.get("mode") or "paper_or_human_approval_only"
    result = {
        "access": explain_access(role),
        "allowed": allowed,
        "mode": mode,
        "message": (
            "AI trading bot access approved for this role. Default mode is paper or human approval only."
            if allowed else
            "AI trading bot access denied. It is restricted to Lifetime Plus through Partnership memberships and approved internal roles."
        ),
        "educational_only": True,
        "execution_enabled": False,
        "required_controls_before_real_execution": [
            "paper trading period",
            "human approval toggle",
            "risk limits",
            "broker API sandbox",
            "kill switch",
            "full audit log",
            "legal/compliance review",
        ],
    }
    with db() as conn:
        cur = conn.execute(
            """
            INSERT INTO ironman_trading_bot_requests(member_id, symbol, strategy_context, requested_action, mode, access_allowed, status, result_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                member_id,
                payload.get("symbol", ""),
                payload.get("strategy_context", ""),
                payload.get("requested_action", ""),
                mode,
                1 if allowed else 0,
                "Approved-Gateway" if allowed else "Denied",
                json_dumps(result),
                utc_now(),
            ),
        )
        result["request_id"] = cur.lastrowid
    return result


def parse_simple_command(command_text: str) -> Tuple[str, Dict[str, Any]]:
    text = command_text.strip()
    lower = text.lower()
    # Smart home examples: "turn on light.office" or "turn off office lights"
    entity_match = re.search(r"\b(light|switch|scene|fan)\.([a-zA-Z0-9_]+)\b", text)
    if any(word in lower for word in ["turn on", "turn off", "toggle"]):
        action = "turn_on" if "turn on" in lower else "turn_off" if "turn off" in lower else "toggle"
        entity_id = entity_match.group(0) if entity_match else ""
        return "smart_home", {"action": action, "entity_id": entity_id}
    if "schedule" in lower or "appointment" in lower or "calendar" in lower:
        return "appointment", {"title": text, "start_at": "", "notes": "Parsed from command; confirm date/time."}
    if "market" in lower or "sentiment" in lower or "bias" in lower:
        return "market_sentiment", {}
    if "trading bot" in lower or "trade bot" in lower:
        return "trading_bot", {"requested_action": text}
    if "idea" in lower or "business" in lower or "tpl" in lower:
        return "business_reasoning", {"title": "Command idea", "idea_text": text, "category": "Command"}
    return "general", {"text": text}


def handle_text_command(member_id: Optional[int], role: Optional[str], command_text: str, channel: str = "text", api_key: Optional[str] = None) -> Dict[str, Any]:
    # MAVERIK access gate first.
    if not role_has_maverik_access(role):
        result = {
            "ok": False,
            "access": explain_access(role),
            "message": "MAVERIK assistant access denied for this role. MAVERIK is restricted to partners and approved TPL team members.",
        }
        return record_command(member_id, command_text, "access_denied", {}, result, channel)

    intent, parsed = parse_simple_command(command_text)
    if intent == "smart_home":
        entity_id = parsed.get("entity_id") or ""
        if not entity_id:
            result = {"ok": False, "message": "No Home Assistant entity_id found. Use something like: turn on light.office."}
        else:
            result = control_home_entity(entity_id, parsed.get("action", "turn_on"))
    elif intent == "appointment":
        payload = {"member_id": member_id, "title": parsed.get("title") or command_text, "start_at": parsed.get("start_at") or utc_now(), "notes": parsed.get("notes", "")}
        result = {"ok": True, "appointment": create_appointment(payload), "message": "Appointment draft created. Confirm date/time if parsed from voice/text."}
    elif intent == "market_sentiment":
        result = market_sentiment(member_id=member_id, api_key=api_key)
    elif intent == "business_reasoning":
        result = reason_business_idea(member_id, parsed.get("title", "Business idea"), parsed.get("idea_text", command_text), parsed.get("category", "Command"), api_key=api_key)
    elif intent == "trading_bot":
        result = trading_bot_gateway(member_id, role, parsed)
    else:
        result = morning_brief(member_id=member_id, api_key=api_key)
    return record_command(member_id, command_text, intent, parsed, result, channel)


def transcribe_audio_file(file_path: str, api_key: Optional[str] = None) -> Dict[str, Any]:
    client = _openai_client(api_key)
    if not client:
        return {"ok": False, "error": "OPENAI_API_KEY is required for transcription."}
    model = load_ironman_config().get("voice", {}).get("transcription_model") or "gpt-4o-mini-transcribe"
    with open(file_path, "rb") as audio_file:
        transcript = client.audio.transcriptions.create(model=model, file=audio_file)
    text = getattr(transcript, "text", None) or str(transcript)
    return {"ok": True, "text": text, "model": model}
