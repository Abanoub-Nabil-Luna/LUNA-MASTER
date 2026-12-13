# -*- coding: utf-8 -*-
"""طبقة ربط المظهر: بين سجل الهوية وملف الشخصية والموديل المُحمّل فعليًا.

بند 14 من خارطة الأفاتار — تخصيص حقيقي بلا خيارات وهمية:
- ملف شخصية LUNA هو مكان حفظ المظهر النشط (``identity_look``) — حفظ ذري
  بنفس نمط tmp+replace، وفشل قراءة ملف فاسد يمنع الكتابة فوقه (fail-closed).
- الوظائف هنا headless بلا Qt حتى تُختبر خارج الواجهة، والواجهة تستدعيها فقط
  بعد أن ينجح التبديل الفعلي في المُحرّك — لا يُسجَّل مظهر لم يتحقق.
"""
from __future__ import annotations

from pathlib import Path

PERSONA_PROFILE_RELPATH = Path("lok_data") / "luna_persona_profile.json"
ARIA_CANDIDATE_RELPATH = (
    Path("modules") / "avatar3d" / "assets" / "LUNA_ARIA_CANDIDATE.glb"
)


def persona_profile_path(base_dir: str | Path) -> Path:
    return Path(base_dir) / PERSONA_PROFILE_RELPATH


def aria_candidate_path(base_dir: str | Path) -> Path | None:
    """مسار مرشح Aria المحلي إن كان مُجهّزًا على هذا الجهاز، وإلا None."""
    path = Path(base_dir) / ARIA_CANDIDATE_RELPATH
    return path if path.is_file() else None


def persona_look(base_dir: str | Path) -> dict[str, str]:
    """المظهر المحفوظ في ملف الشخصية؛ {} للملف الغائب أو الفاسد (بلا استثناءات)."""
    path = persona_profile_path(base_dir)
    if not path.is_file():
        return {}
    try:
        from luna_persona_profile import load as load_persona_profile

        return dict(load_persona_profile(path).identity_look)
    except (OSError, ValueError):
        return {}


def apply_persona_look(base_dir: str | Path, look: dict[str, str]) -> bool:
    """احفظ مظهرًا كاملًا في ملف الشخصية. يفشل صامتًا (False) بدل إتلاف ملف فاسد."""
    path = persona_profile_path(base_dir)
    try:
        from luna_persona_profile import (
            from_components,
            load as load_persona_profile,
            save as save_persona_profile,
        )
    except ImportError:
        return False
    entries = {str(k): str(v) for k, v in dict(look or {}).items()}
    if path.is_file():
        try:
            profile = load_persona_profile(path)
        except (OSError, ValueError):
            return False
        merged = from_components(
            name=profile.name,
            voice_speaker=profile.voice_speaker,
            persona_state=profile.persona_sliders,
            active_look=entries,
            memory_grants=profile.memory_grants,
            retention=profile.retention,
        )
    else:
        merged = from_components(active_look=entries)
    return save_persona_profile(merged, path)
