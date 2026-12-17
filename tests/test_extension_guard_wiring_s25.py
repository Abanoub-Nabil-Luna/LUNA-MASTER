# -*- coding: utf-8 -*-
"""اختبارات ربط حارس الإضافات بنقطة تسجيل الإضافات — نظام #25.

تثبت أن تثبيت أي إضافة جديدة يمر عبر الحارس (بكائنات مزيفة قابلة
للاستبدال)، وأن فشل الحارس يعطّله بأمان دون تغيير السلوك القائم، وأن
تفعيل الحارس الافتراضي صريح من نقطة التهيئة فقط.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "modules" / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from loky_extensions import ExtensionError, ExtensionManager  # noqa: E402
from modules.core.integrations.loky_extension_guard import (  # noqa: E402
    ExtensionBlockedError,
)


def _manager(tmp_path: Path, guard=None) -> ExtensionManager:
    return ExtensionManager(
        skills_root=tmp_path / "skills",
        skill_registry=None,
        integrations_path=tmp_path / "integrations.json",
        extension_guard=guard,
    )


def _write_skill_source(tmp_path: Path, name: str = "wired-skill") -> Path:
    folder = tmp_path / "src" / name
    folder.mkdir(parents=True, exist_ok=True)
    frontmatter = (
        "---\nname: " + name + "\n"
        "description: مهارة اختبار الربط بالحارس.\n"
        "---\n\n"
        "تعليمات إرشادية فقط؛ لا سكريبتات ولا صلاحيات.\n"
    )
    (folder / "SKILL.md").write_text(frontmatter, encoding="utf-8")
    return folder


class _FakeDecision:
    def __init__(self, allowed: bool = True) -> None:
        self.allowed = allowed

    def reasons_ar(self) -> tuple:
        return ("سبب مزيف",) if not self.allowed else ()

    def require_allowed(self):
        if not self.allowed:
            raise ExtensionBlockedError("رُفضت الإضافة قبل التحميل: سبب مزيف")
        return self


class _FakeGuard:
    """حارس مزيف: يسجّل الاستدعاءات ويتحكم في القرار أو يفشل عمدًا."""

    def __init__(self, allowed: bool = True, fail: bool = False) -> None:
        self.allowed = allowed
        self.fail = fail
        self.calls: list[dict] = []

    def guard_skill_directory(self, *, directory, origin) -> _FakeDecision:
        self.calls.append({
            "directory": str(directory),
            "origin_kind": getattr(origin, "kind", None),
            "local_path": getattr(origin, "local_path", ""),
        })
        if self.fail:
            raise ValueError("فشل مزيف في الحارس")
        return _FakeDecision(allowed=self.allowed)


def test_install_skill_passes_through_injected_guard(tmp_path):
    folder = _write_skill_source(tmp_path)
    fake = _FakeGuard(allowed=True)
    manager = _manager(tmp_path, guard=fake)
    preview = manager.preview_skill_from_directory(folder)
    result = manager.install_skill_preview(preview)
    assert len(fake.calls) == 1
    assert fake.calls[0]["origin_kind"] == "local_folder"
    assert fake.calls[0]["local_path"] != ""
    assert result["name"] == "wired-skill"
    assert Path(result["installed_path"]).is_dir()
    assert manager.last_guard_note is None


def test_guard_block_rejects_install_without_changes(tmp_path):
    folder = _write_skill_source(tmp_path)
    manager = _manager(tmp_path)
    preview = manager.preview_skill_from_directory(folder)
    fake = _FakeGuard(allowed=False)
    manager.extension_guard = fake
    destination = manager.skills_root / preview.name
    with pytest.raises(ExtensionError, match="حجب حارس الإضافات"):
        manager.install_skill_preview(preview)
    assert len(fake.calls) == 1
    assert not destination.exists()


def test_guard_failure_safely_disables_and_continues(tmp_path):
    folder = _write_skill_source(tmp_path)
    manager = _manager(tmp_path)
    preview = manager.preview_skill_from_directory(folder)
    fake = _FakeGuard(fail=True)
    manager.extension_guard = fake
    result = manager.install_skill_preview(preview)
    assert result["name"] == "wired-skill"
    assert manager.last_guard_note is not None
    assert "عُطّل" in manager.last_guard_note


def test_without_guard_existing_behavior_unchanged(tmp_path):
    folder = _write_skill_source(tmp_path)
    manager = _manager(tmp_path)
    preview = manager.preview_skill_from_directory(folder)
    result = manager.install_skill_preview(preview)
    assert result["name"] == "wired-skill"
    assert manager.last_guard_note is None


def test_enable_default_extension_guard_is_explicit_and_real(tmp_path):
    manager = _manager(tmp_path)
    assert manager.extension_guard is None
    assert manager.enable_default_extension_guard() is True
    assert manager.extension_guard is not None
    assert manager.enable_default_extension_guard() is True
    folder = _write_skill_source(tmp_path)
    preview = manager.preview_skill_from_directory(folder)
    result = manager.install_skill_preview(preview)
    assert result["name"] == "wired-skill"
