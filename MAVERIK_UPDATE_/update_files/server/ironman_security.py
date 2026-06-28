"""
MAVERIK Iron Man security/access helpers.

This file is intentionally separate from server_core.py so the update can be
applied to an existing MAVERIK install without rewriting the old server.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

SERVER_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SERVER_DIR.parent
CONFIG_DIR = PROJECT_DIR / "config"
ACCESS_POLICY_PATH = CONFIG_DIR / "access_policy.json"

DEFAULT_ACCESS_POLICY: Dict[str, Any] = {
    "policy_name": "MAVERIK Role Access Policy",
    "version": "3.0.0-ironman",
    "partner_membership_pre_recession_value_usd": 2000,
    "maverik_assistant_allowed_roles": [
        "Founder", "Owner", "Admin", "TPL Partner", "Partner", "Partnership",
        "TPL Team", "Team", "Employee", "Analyst", "Moderator", "Approved Team"
    ],
    "ai_trading_bot_allowed_roles": [
        "Founder", "Owner", "Admin", "Lifetime Plus", "Lifetime+",
        "TPL Partner", "Partner", "Partnership", "Approved Team"
    ],
    "founder_override_roles": ["Founder", "Owner", "Admin"],
}


def _normalize_role(role: Optional[str]) -> str:
    return (role or "").strip().lower().replace("_", " ").replace("-", " ")


def _normalize_roles(roles: Iterable[str]) -> set[str]:
    return {_normalize_role(role) for role in roles if role}


def load_access_policy() -> Dict[str, Any]:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not ACCESS_POLICY_PATH.exists():
        ACCESS_POLICY_PATH.write_text(json.dumps(DEFAULT_ACCESS_POLICY, indent=2), encoding="utf-8")
    try:
        raw = json.loads(ACCESS_POLICY_PATH.read_text(encoding="utf-8"))
    except Exception:
        raw = {}
    merged = {**DEFAULT_ACCESS_POLICY, **raw}
    return merged


def role_has_maverik_access(role: Optional[str]) -> bool:
    policy = load_access_policy()
    normalized = _normalize_role(role)
    allowed = _normalize_roles(policy.get("maverik_assistant_allowed_roles", []))
    founders = _normalize_roles(policy.get("founder_override_roles", []))
    return normalized in allowed or normalized in founders


def role_has_trading_bot_access(role: Optional[str]) -> bool:
    policy = load_access_policy()
    normalized = _normalize_role(role)
    allowed = _normalize_roles(policy.get("ai_trading_bot_allowed_roles", []))
    founders = _normalize_roles(policy.get("founder_override_roles", []))
    return normalized in allowed or normalized in founders


def explain_access(role: Optional[str]) -> Dict[str, Any]:
    policy = load_access_policy()
    return {
        "role": role or "",
        "maverik_assistant_allowed": role_has_maverik_access(role),
        "ai_trading_bot_allowed": role_has_trading_bot_access(role),
        "partner_membership_pre_recession_value_usd": policy.get("partner_membership_pre_recession_value_usd", 2000),
        "rule_summary": (
            "MAVERIK assistant access is restricted to partners and approved TPL team members. "
            "The AI trading bot is restricted to Lifetime Plus through Partnership memberships, "
            "plus approved internal/founder roles."
        ),
    }
