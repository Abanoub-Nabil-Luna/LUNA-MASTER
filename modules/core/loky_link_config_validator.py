# -*- coding: utf-8 -*-
"""مدقق إعدادات الخادم المحلي (نطاقات وافتراضات صريحة).

إعدادات قاموسية مع نطاقات محصورة: منفذ، حدود مرفقات، TTL
رموز، تفعيل مزايا. يرجع (إعدادات معيارية، قائمة أخطاء عربية).
لا يلمس ملفات — تحقق قيم فقط.
"""

from __future__ import annotations

from dataclasses import dataclass, fields


@dataclass(frozen=True)
class ServerDefaults:
    """الإعدادات المعيارية: كل قيمة لها نطاق موثق."""

    port: int = 8765
    max_attachment_mb: int = 20
    token_ttl_seconds: int = 300
    daily_upload_files: int = 100
    enable_voice: bool = True
    enable_notifications: bool = True
    quiet_start_minute: int = 60
    quiet_end_minute: int = 360

    def validate(self) -> list[str]:
        """تحقق ذاتي: قائمة أخطاء فارغة = سليم."""
        errors: list[str] = []
        if not (1024 <= self.port <= 65535):
            errors.append("المنفذ خارج النطاق المسموح (1024-65535)")
        if not (1 <= self.max_attachment_mb <= 100):
            errors.append("حد المرفق يجب بين 1 و 100 م.ب")
        if not (30 <= self.token_ttl_seconds <= 3600):
            errors.append("عمر الرمز يجب بين 30 ثانية وساعة")
        if not (1 <= self.daily_upload_files <= 1000):
            errors.append("حد الملفات اليومي يجب بين 1 و 1000")
        if not (0 <= self.quiet_start_minute < 1440):
            errors.append("بداية الفترة الهادئة خارج اليوم")
        if not (0 <= self.quiet_end_minute < 1440):
            errors.append("نهاية الفترة الهادئة خارج اليوم")
        return errors


def from_dict(raw: dict[str, object]) -> tuple[ServerDefaults, list[str]]:
    """بناء من قاموس: القيم المعروفة تُطبق، والمجهولة تُرفض بالاسم.

    يعيد (إعدادات، أخطاء). الأخطاء لا تمنع بناء القيم الصالحة.
    """
    known = {f.name for f in fields(ServerDefaults)}
    errors: list[str] = []
    kwargs: dict[str, object] = {}
    for key, value in raw.items():
        if key not in known:
            errors.append("إعداد غير معروف: " + key)
            continue
        default = getattr(ServerDefaults(), key)
        if isinstance(default, bool):
            if not isinstance(value, bool):
                errors.append("قيمة منطقية مطلوبة لـ " + key)
                continue
            kwargs[key] = value
        elif isinstance(default, int):
            if isinstance(value, bool) or not isinstance(value, int):
                errors.append("عدد صحيح مطلوب لـ " + key)
                continue
            kwargs[key] = value
        else:  # pragma: no cover — كل الحقول الحالية int/bool
            errors.append("نوع غير مدعوم لـ " + key)
    cfg = ServerDefaults(**kwargs)  # type: ignore[arg-type]
    errors.extend(cfg.validate())
    return cfg, errors
