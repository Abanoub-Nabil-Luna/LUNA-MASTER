# -*- coding: utf-8 -*-
"""سجل أجهزة الرفيق الممنوحة (companion device registry).

يدير: منح نطاق لجهاز، سحبه، إبطال جهاز كاملًا، وقائمة العرض الآمنة.
الفشل مغلق: جهاز غير مسجل لا يملك أي نطاق — حتى الافتراضية تُقرأ من
سجلّه بعد الإقران (الإقران نفسه في loky_link.py يملأ السجل الافتراضي).

التخزين: JSON واحد، كتابة ذرية، بلا أسرار (مفاتيح الجلسات عند
loky_link_security — لا هنا).
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional

# النطاقات المعروفة إطلاقًا — ما عداها يرفض المنح.
KNOWN_SCOPES = (
    "messages:read", "messages:send", "voice:send", "events:send",
    "history:read", "attachments:send", "notifications:read",
)

# النطاقات غير الافتراضية — تحتاج موافقة المالك (تُمنح صراحة فقط).
OWNER_GRANTED_SCOPES = ("attachments:send", "notifications:read")

DEFAULT_SCOPES = tuple(s for s in KNOWN_SCOPES if s not in OWNER_GRANTED_SCOPES)


class CompanionDeviceRegistry:
    def __init__(self, path: str, now=time.time):
        self.path = path
        self._now = now

    # ---------- الإقران ----------

    def register(self, device_id: str, label: str = "") -> Dict[str, Any]:
        """يسجل جهازًا جديدًا بالنطاقات الافتراضية. لا يمس جهازًا مسجلًا."""
        problem = self._validate_id(device_id)
        if problem:
            return {"ok": False, "error": problem}
        label = self._clean_label(label)
        data = self._load()
        if device_id in data["devices"]:
            return {"ok": False, "error": "الجهاز مسجل مسبقًا"}
        data["devices"][device_id] = {
            "label": label,
            "scopes": sorted(DEFAULT_SCOPES),
            "registered_ts": int(self._now()),
            "revoked": False,
        }
        self._save(data)
        return {"ok": True, "scopes": sorted(DEFAULT_SCOPES)}

    # ---------- النطاقات ----------

    def grant_scope(self, device_id: str, scope: str) -> Dict[str, Any]:
        """يمنح نطاقًا (أي نطاق معروف — غير الافتراضي يحتاج نداء صريح من المالك)."""
        problem = self._validate_id(device_id)
        if problem:
            return {"ok": False, "error": problem}
        if scope not in KNOWN_SCOPES:
            return {"ok": False, "error": "نطاق غير معروف"}
        data = self._load()
        dev = data["devices"].get(device_id)
        if dev is None:
            return {"ok": False, "error": "جهاز غير مسجل"}
        if dev.get("revoked"):
            return {"ok": False, "error": "الجهاز ملغى — أعد الإقران أولًا"}
        scopes = set(dev.get("scopes") or [])
        if scope in scopes:
            return {"ok": True, "already": True, "scopes": sorted(scopes)}
        scopes.add(scope)
        dev["scopes"] = sorted(scopes)
        dev["scope_grants"] = dict(dev.get("scope_grants") or {})
        dev["scope_grants"][scope] = int(self._now())
        self._save(data)
        return {"ok": True, "scopes": dev["scopes"]}

    def revoke_scope(self, device_id: str, scope: str) -> Dict[str, Any]:
        """يسحب نطاقًا. سحب نطاق افتراضي مسموح — قرار المالك."""
        problem = self._validate_id(device_id)
        if problem:
            return {"ok": False, "error": problem}
        if scope not in KNOWN_SCOPES:
            return {"ok": False, "error": "نطاق غير معروف"}
        data = self._load()
        dev = data["devices"].get(device_id)
        if dev is None:
            return {"ok": False, "error": "جهاز غير مسجل"}
        scopes = set(dev.get("scopes") or []) - {scope}
        dev["scopes"] = sorted(scopes)
        self._save(data)
        return {"ok": True, "scopes": dev["scopes"]}

    def has_scope(self, device_id: str, scope: str) -> bool:
        """السؤال الوحيد الذي يسأله مسار الخادم عند كل طلب."""
        if scope not in KNOWN_SCOPES:
            return False
        dev = self._load()["devices"].get(device_id)
        if not dev or dev.get("revoked"):
            return False
        return scope in (dev.get("scopes") or [])

    # ---------- الإبطال ----------

    def revoke_device(self, device_id: str) -> Dict[str, Any]:
        """يبطل جهازًا: كل نطاقاته تتوقف فورًا، لكن سجلّه يبقى (تدقيق)."""
        problem = self._validate_id(device_id)
        if problem:
            return {"ok": False, "error": problem}
        data = self._load()
        dev = data["devices"].get(device_id)
        if dev is None:
            return {"ok": False, "error": "جهاز غير مسجل"}
        dev["revoked"] = True
        dev["revoked_ts"] = int(self._now())
        dev["scopes"] = []
        self._save(data)
        return {"ok": True}

    # ---------- العرض ----------

    def list_devices(self) -> List[Dict[str, Any]]:
        """قائمة آمنة للعرض: معرف مجزأ (أول 8) + وسم + نطاقات + حالة."""
        data = self._load()
        out = []
        for did, dev in sorted(data["devices"].items()):
            out.append({
                "device_short": did[:8],
                "label": dev.get("label", ""),
                "scopes": dev.get("scopes") or [],
                "revoked": bool(dev.get("revoked")),
                "registered_ts": dev.get("registered_ts"),
            })
        return out

    def known_scopes(self) -> List[str]:
        return sorted(KNOWN_SCOPES)

    def owner_granted_scopes(self) -> List[str]:
        return sorted(OWNER_GRANTED_SCOPES)

    # ---------- الداخلية ----------

    @staticmethod
    def _validate_id(device_id: str) -> Optional[str]:
        if not isinstance(device_id, str) or not device_id.strip():
            return "معرف جهاز غير صالح"
        if len(device_id) > 64:
            return "معرف جهاز أطول من الحد"
        return None

    @staticmethod
    def _clean_label(label: str) -> str:
        """وسم عرضي: قص 40 خانة، بلا أسطر جديدة."""
        if not isinstance(label, str):
            return ""
        return " ".join(label.split())[:40]

    def _load(self) -> Dict[str, Any]:
        if not os.path.isfile(self.path):
            return {"devices": {}}
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict) and isinstance(data.get("devices"), dict):
                return data
        except (OSError, ValueError):
            pass
        return {"devices": {}}

    def _save(self, data: Dict[str, Any]) -> None:
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = self.path + ".part"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)


def default_registry_path(root_dir: str) -> str:
    return os.path.join(root_dir, "data", "link", "companion_devices.json")
