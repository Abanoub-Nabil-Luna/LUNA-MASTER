# -*- coding: utf-8 -*-
"""سياسة فحص الشبكة (S-ADJ) — أهداف مسموحة وفترات تهدئة.

فحوص الاتصال تتحول لإزعاج؛ هذه السياسة تحدد أي مضيفات
مسموح فحصها (قائمة سماح)، أقصى تكرار، وفترة تهدئة لكل
هدف — بالعدّادات الممررة لا الساعة — حتمية بلا I/O.

العقد:
- الهدف: مضيف (اسم نطاق أو IP مبسط) + منفذ 1-65535.
- السماح: مضيف في قائمة السماح أو نطاقها الفرعي؛ غير مسموح ⇒ reject.
- التهدئة: فحص هدف قبل انقضاء فترته ⇒ deferred (بعدّاد ممرر).
- إدخال تالف ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["NetworkProbePolicy", "ProbeDecision", "PolicyError",
           "DEFAULT_COOLDOWN", "MAX_HOST_LEN"]


DEFAULT_COOLDOWN = 5
MAX_HOST_LEN = 253


class PolicyError(ValueError):
    """سياسة فحص تالفة — رسائل عربية."""


class ProbeDecision:
    """قرار فحص: مسموح/مؤجل/مرفوض مع أسباب."""

    __slots__ = ("status", "reason", "retry_after")

    def __init__(self, status: str, reason: str, retry_after: int = 0) -> None:
        self.status = status
        self.reason = reason
        self.retry_after = retry_after

    def to_dict(self) -> "dict":
        return {"status": self.status, "reason": self.reason, "retry_after": self.retry_after}


class NetworkProbePolicy:
    """سياسة فحص شبكة: سماح وتهدئة — حتمية."""

    def __init__(self, allowed_hosts: "list", cooldown: object = DEFAULT_COOLDOWN,
                 max_per_cycle: object = 20) -> None:
        if not isinstance(allowed_hosts, (list, tuple)) or not allowed_hosts:
            raise PolicyError("قائمة سماح فارغة")
        if not isinstance(cooldown, int) or isinstance(cooldown, bool) or cooldown < 1:
            raise PolicyError(f"التهدئة دورة ≥1: {cooldown!r}")
        if not isinstance(max_per_cycle, int) or isinstance(max_per_cycle, bool) or max_per_cycle < 1:
            raise PolicyError(f"حد الدورة ≥1: {max_per_cycle!r}")
        parsed = []
        for host in allowed_hosts:
            if not isinstance(host, str) or not host.strip():
                raise PolicyError(f"مضيف غير صالح: {host!r}")
            parsed.append(host.strip().lower())
        self._allowed = parsed
        self._cooldown = cooldown
        self._max_per_cycle = max_per_cycle
        self._last_probe: "dict" = {}
        self._cycle_count = 0
        self._current_cycle = 0

    @staticmethod
    def validate_host(host: object) -> str:
        """يتحقق من شكل مضيف: اسم نطاق مبسط أو IP مبسط."""
        text = str(host).strip().lower() if isinstance(host, str) else ""
        if not text:
            raise PolicyError("المضيف فارغ")
        if len(text) > MAX_HOST_LEN:
            raise PolicyError(f"المضيف أطول من {MAX_HOST_LEN}")
        if any(char in text for char in " \t\u0000"):
            raise PolicyError("المضيف يحمل فراغات/محارف تحكم")
        labels = [label for label in text.replace(":", ".").split(".") if label]
        if not labels:
            raise PolicyError("المضيف بلا أجزاء")
        for label in labels:
            if not all(char.isalnum() or char == "-" for char in label):
                raise PolicyError(f"جزء مضيف غير صالح: {label!r}")
        return text

    def _matches_allowlist(self, host: str) -> bool:
        """مطابقة سماح: مضيف مساوٍ أو نطاق فرعي بـ ."""
        for allowed in self._allowed:
            if allowed.startswith("*."):
                suffix = allowed[1:]  # .example.com
                if host.endswith(suffix) and len(host) > len(suffix):
                    return True
            elif host == allowed:
                return True
        return False

    def probe(self, host: object, port: object, cycle: object) -> ProbeDecision:
        """قرار فحص هدف في دورة معينة — حتمي."""
        host_text = self.validate_host(host)
        if not isinstance(port, int) or isinstance(port, bool) or not (1 <= port <= 65535):
            raise PolicyError(f"المنفذ بين 1 و65535: {port!r}")
        if not isinstance(cycle, int) or isinstance(cycle, bool) or cycle < 0:
            raise PolicyError(f"الدورة عدد غير سالب: {cycle!r}")
        if cycle != self._current_cycle:
            self._current_cycle = cycle
            self._cycle_count = 0
        if not self._matches_allowlist(host_text):
            return ProbeDecision("reject", f"المضيف خارج قائمة السماح: {host_text}")
        if self._cycle_count >= self._max_per_cycle:
            return ProbeDecision("deferred", "حد فحوص الدورة ممتلئ",
                                 retry_after=1)
        key = f"{host_text}:{port}"
        last = self._last_probe.get(key)
        if last is not None and cycle - last < self._cooldown:
            return ProbeDecision("deferred",
                                 f"تهدئة لم تنته ({self._cooldown - (cycle - last)} دورة)",
                                 retry_after=self._cooldown - (cycle - last))
        self._last_probe[key] = cycle
        self._cycle_count += 1
        return ProbeDecision("allow", "مسموح", retry_after=0)

    def stats(self) -> "dict":
        return {"allowed_hosts": len(self._allowed),
                "cooldown": self._cooldown,
                "max_per_cycle": self._max_per_cycle,
                "tracked_targets": len(self._last_probe)}
