"""Provider-light Home Assistant REST client for MAVERIK."""
from __future__ import annotations

import os
from typing import Any, Dict, Optional

import requests


class HomeAssistantClient:
    def __init__(self, base_url: Optional[str] = None, token: Optional[str] = None, timeout: int = 15) -> None:
        self.base_url = (base_url or os.getenv("HOME_ASSISTANT_URL") or "").rstrip("/")
        self.token = token or os.getenv("HOME_ASSISTANT_TOKEN") or ""
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.token)

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def status(self) -> Dict[str, Any]:
        if not self.configured:
            return {"configured": False, "ok": False, "message": "HOME_ASSISTANT_URL and HOME_ASSISTANT_TOKEN are not set."}
        try:
            r = requests.get(f"{self.base_url}/api/", headers=self._headers(), timeout=self.timeout)
            return {"configured": True, "ok": r.ok, "status_code": r.status_code, "text": r.text[:500]}
        except Exception as exc:
            return {"configured": True, "ok": False, "error": str(exc)}

    def list_states(self) -> Dict[str, Any]:
        if not self.configured:
            return {"ok": False, "error": "Home Assistant is not configured."}
        try:
            r = requests.get(f"{self.base_url}/api/states", headers=self._headers(), timeout=self.timeout)
            r.raise_for_status()
            return {"ok": True, "states": r.json()}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def call_service(self, domain: str, service: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not self.configured:
            return {"ok": False, "error": "Home Assistant is not configured."}
        try:
            url = f"{self.base_url}/api/services/{domain}/{service}"
            r = requests.post(url, headers=self._headers(), json=payload, timeout=self.timeout)
            r.raise_for_status()
            try:
                data = r.json()
            except Exception:
                data = {"text": r.text}
            return {"ok": True, "status_code": r.status_code, "response": data}
        except Exception as exc:
            return {"ok": False, "error": str(exc), "domain": domain, "service": service, "payload": payload}

    def control_entity(self, entity_id: str, action: str, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        action = action.lower().strip()
        if "." not in entity_id:
            return {"ok": False, "error": "entity_id should look like light.office or switch.desk_lamp."}
        domain = entity_id.split(".", 1)[0]
        service_map = {
            "on": "turn_on",
            "turn_on": "turn_on",
            "off": "turn_off",
            "turn_off": "turn_off",
            "toggle": "toggle",
        }
        service = service_map.get(action, action)
        payload = {"entity_id": entity_id}
        if extra:
            payload.update(extra)
        return self.call_service(domain, service, payload)
