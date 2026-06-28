"""FastAPI routes for the MAVERIK Iron Man-level update."""
from __future__ import annotations

import os
import tempfile
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from pydantic import BaseModel, Field

from .ironman_core import (
    control_home_entity,
    create_appointment,
    handle_text_command,
    home_status,
    list_appointments,
    list_business_ideas,
    list_command_events,
    list_home_devices,
    load_ironman_config,
    market_sentiment,
    morning_brief,
    reason_business_idea,
    save_ironman_config,
    setup_ironman_database,
    trading_bot_gateway,
    transcribe_audio_file,
    upsert_home_device,
)
from .ironman_security import explain_access, load_access_policy, role_has_maverik_access, role_has_trading_bot_access
from .server_core import get_member, load_server_config, member_by_token

router = APIRouter(prefix="/ironman", tags=["MAVERIK Iron Man Update"])


class ConfigPayload(BaseModel):
    config: Dict[str, Any]


class AccessCheckPayload(BaseModel):
    role: str


class HomeDevicePayload(BaseModel):
    id: Optional[int] = None
    name: str
    platform: str = "home_assistant"
    entity_id: str
    device_type: str = ""
    room: str = ""
    enabled: bool = True
    notes: str = ""


class HomeActionPayload(BaseModel):
    entity_id: str = Field(..., examples=["light.office"])
    action: str = Field("turn_on", examples=["turn_on", "turn_off", "toggle"])
    extra: Dict[str, Any] = Field(default_factory=dict)


class AppointmentPayload(BaseModel):
    member_id: Optional[int] = None
    title: str
    start_at: str
    end_at: str = ""
    location: str = ""
    notes: str = ""
    provider: str = "local"
    provider_event_id: str = ""
    status: str = "Scheduled"


class CommandPayload(BaseModel):
    member_id: Optional[int] = None
    role: str = "Founder"
    command_text: str
    channel: str = "text"
    api_key_override: Optional[str] = None


class IdeaPayload(BaseModel):
    member_id: Optional[int] = None
    title: str
    idea_text: str
    category: str = "General"
    api_key_override: Optional[str] = None


class TradingBotPayload(BaseModel):
    member_id: Optional[int] = None
    role: str = "Member"
    symbol: str = ""
    strategy_context: str = ""
    requested_action: str = ""
    mode: str = "paper_or_human_approval_only"


def admin_required(x_maverik_admin_key: Optional[str] = Header(default=None)) -> None:
    expected = os.getenv(load_server_config().get("admin_api_key_env", "MAVERIK_ADMIN_API_KEY"), "")
    if not expected:
        return
    if not x_maverik_admin_key or x_maverik_admin_key != expected:
        raise HTTPException(status_code=401, detail="Missing or invalid MAVERIK admin key")


def optional_member(x_maverik_member_token: Optional[str] = Header(default=None)) -> Optional[Dict[str, Any]]:
    if not x_maverik_member_token:
        return None
    return member_by_token(x_maverik_member_token)


def require_maverik_access(member: Optional[Dict[str, Any]] = Depends(optional_member), x_maverik_role: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    role = x_maverik_role or (member or {}).get("role") or ""
    if not role_has_maverik_access(role):
        raise HTTPException(status_code=403, detail=explain_access(role))
    return {"member": member, "role": role}


@router.on_event("startup")
def startup() -> None:
    setup_ironman_database()


@router.get("/health")
def ironman_health() -> Dict[str, Any]:
    setup_ironman_database()
    return {
        "status": "ok",
        "system": "MAVERIK Iron Man Update",
        "version": load_ironman_config().get("version", "3.0.0-ironman"),
        "modules": [
            "access_policy",
            "smart_home",
            "appointments",
            "voice_commands",
            "market_sentiment",
            "business_reasoning",
            "christian_values",
            "ai_trading_bot_gateway",
        ],
    }


@router.get("/config")
def get_config(_: None = Depends(admin_required)) -> Dict[str, Any]:
    setup_ironman_database()
    return load_ironman_config()


@router.post("/config")
def post_config(payload: ConfigPayload, _: None = Depends(admin_required)) -> Dict[str, Any]:
    setup_ironman_database()
    return save_ironman_config(payload.config)


@router.get("/access-policy")
def get_access_policy(_: None = Depends(admin_required)) -> Dict[str, Any]:
    return load_access_policy()


@router.post("/access/check")
def access_check(payload: AccessCheckPayload, _: None = Depends(admin_required)) -> Dict[str, Any]:
    return explain_access(payload.role)


@router.get("/me/access")
def my_access(member: Optional[Dict[str, Any]] = Depends(optional_member), x_maverik_role: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    role = x_maverik_role or (member or {}).get("role") or ""
    return explain_access(role)


@router.get("/home/status")
def get_home_status(_: None = Depends(require_maverik_access)) -> Dict[str, Any]:
    return home_status()


@router.get("/home/devices")
def get_home_devices(enabled_only: bool = False, _: None = Depends(require_maverik_access)) -> List[Dict[str, Any]]:
    return list_home_devices(enabled_only=enabled_only)


@router.post("/home/devices")
def post_home_device(payload: HomeDevicePayload, _: None = Depends(admin_required)) -> Dict[str, Any]:
    return upsert_home_device(payload.model_dump())


@router.post("/home/action")
def post_home_action(payload: HomeActionPayload, _: None = Depends(require_maverik_access)) -> Dict[str, Any]:
    return control_home_entity(payload.entity_id, payload.action, payload.extra)


@router.get("/calendar/appointments")
def get_appointments(member_id: Optional[int] = None, _: None = Depends(require_maverik_access)) -> List[Dict[str, Any]]:
    return list_appointments(member_id=member_id)


@router.post("/calendar/appointments")
def post_appointment(payload: AppointmentPayload, _: None = Depends(require_maverik_access)) -> Dict[str, Any]:
    return create_appointment(payload.model_dump())


@router.post("/command")
def post_command(payload: CommandPayload, _: None = Depends(admin_required)) -> Dict[str, Any]:
    return handle_text_command(payload.member_id, payload.role, payload.command_text, payload.channel, payload.api_key_override)


@router.get("/commands")
def get_commands(limit: int = 100, _: None = Depends(admin_required)) -> List[Dict[str, Any]]:
    return list_command_events(limit=limit)


@router.post("/voice/command")
async def voice_command(
    file: UploadFile = File(...),
    member_id: Optional[int] = None,
    role: str = "Founder",
    api_key_override: Optional[str] = None,
    _: None = Depends(admin_required),
) -> Dict[str, Any]:
    suffix = os.path.splitext(file.filename or "audio.wav")[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        transcript = transcribe_audio_file(tmp_path, api_key_override)
        if not transcript.get("ok"):
            return transcript
        command_result = handle_text_command(member_id, role, transcript.get("text", ""), channel="voice", api_key=api_key_override)
        return {"transcript": transcript, "command_result": command_result}
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


@router.post("/ideas/reason")
def post_idea(payload: IdeaPayload, _: None = Depends(require_maverik_access)) -> Dict[str, Any]:
    return reason_business_idea(payload.member_id, payload.title, payload.idea_text, payload.category, payload.api_key_override)


@router.get("/ideas")
def get_ideas(member_id: Optional[int] = None, limit: int = 100, _: None = Depends(require_maverik_access)) -> List[Dict[str, Any]]:
    return list_business_ideas(member_id=member_id, limit=limit)


@router.get("/markets/sentiment")
def get_market_sentiment(member_id: Optional[int] = None, _: None = Depends(require_maverik_access)) -> Dict[str, Any]:
    return market_sentiment(member_id=member_id)


@router.get("/morning-brief")
def get_morning_brief(member_id: Optional[int] = None, _: None = Depends(require_maverik_access)) -> Dict[str, Any]:
    return morning_brief(member_id=member_id)


@router.post("/trading-bot/request")
def post_trading_bot_request(payload: TradingBotPayload, _: None = Depends(admin_required)) -> Dict[str, Any]:
    return trading_bot_gateway(payload.member_id, payload.role, payload.model_dump())
