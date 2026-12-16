# -*- coding: utf-8 -*-
"""النظام 5 (files_data): تغطية تعميم فحص حدود المسارات على الاستيراد والتصدير الخارجي.

يثبت عبر كل نقاط الدخول الخارجية لنظام الملفات (تصدير DOCX/PPTX/XLSX، النسخ
الاحتياطي والاستعادة، فهرسة مجلد المعرفة) أن الحارس نفسه
modules.foundation.path_safety.has_reparse_component هو ما يُطبَّق: مسار عادي
ينجح داخل حدوده، ومحاولات الهروب بـ ../ تبقى محصورة داخل generated_media،
والروابط الرمزية ونقاط إعادة المعالجة (reparse/junction) تُرفض قبل أي كتابة.
حالات junction تُحاكى عبر سمة reparse (0x0400) بلا امتيازات إنشاء روابط.
"""
from __future__ import annotations

import stat
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from lok_capabilities import BackupManager, LocalKnowledgeBase  # noqa: E402
from loky_document_tools import export_docx, export_pptx, export_xlsx  # noqa: E402

XLSX_TABLE = "| أ | ب |\n| --- | --- |\n| 1 | 2 |"
EXPORTERS = [export_docx, export_pptx, export_xlsx]
EXPORTERS_WITH_CONTENT = [
    (export_docx, "سطر واحد"),
    (export_pptx, "سطر واحد"),
    (export_xlsx, XLSX_TABLE),
]


def _patch_reparse_lstat(monkeypatch, reparse_targets: dict) -> None:
    """قلّد سمة reparse الخاصة بـ Windows (0x0400) دون امتيازات إنشاء روابط."""
    real_lstat = Path.lstat

    def fake_lstat(path):
        kind = reparse_targets.get(Path(path))
        if kind is not None:
            return SimpleNamespace(st_mode=kind, st_file_attributes=0x0400)
        return real_lstat(path)

    monkeypatch.setattr(Path, "lstat", fake_lstat)


def _write_zip(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("note.txt", "hello")


@pytest.mark.parametrize("exporter,content", EXPORTERS_WITH_CONTENT)
def test_plain_generated_media_path_stays_inside_project(tmp_path, exporter, content):
    project = tmp_path / "project"
    project.mkdir()
    result = exporter(project, "تقرير عادي", content)
    assert result.is_file()
    assert result.resolve().parent == (project / "generated_media").resolve()
    assert ".." not in result.parts


@pytest.mark.parametrize("exporter,content", EXPORTERS_WITH_CONTENT)
def test_dotdot_title_cannot_escape_generated_media(tmp_path, exporter, content):
    project = tmp_path / "project"
    project.mkdir()
    result = exporter(project, "../../..", content)
    assert result.resolve().parent == (project / "generated_media").resolve()
    assert ".." not in result.parts


@pytest.mark.parametrize("exporter", EXPORTERS)
def test_export_refuses_reparse_generated_media_attribute(tmp_path, exporter, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    target = project / "generated_media"
    _patch_reparse_lstat(monkeypatch, {target: stat.S_IFDIR})
    with pytest.raises(OSError, match="redirected export target"):
        exporter(project, "تقرير", "سطر واحد")
    assert not target.exists()


def test_export_refuses_symlinked_generated_media(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (project / "generated_media").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")
    with pytest.raises(OSError, match="redirected export target"):
        export_docx(project, "تقرير", "سطر واحد")
    assert list(outside.iterdir()) == []


def test_backup_refuses_reparse_backups_dir_attribute(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    manager = BackupManager(project)
    _patch_reparse_lstat(monkeypatch, {manager.backup_dir: stat.S_IFDIR})
    with pytest.raises(OSError, match="redirected backup directory"):
        manager.create_backup()
    with pytest.raises(OSError, match="redirected backup directory"):
        manager.create_daily_backup(retention_days=2)
    assert not manager.backup_dir.exists()


def test_backup_refuses_symlinked_backups_dir(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    manager = BackupManager(project)
    try:
        manager.backup_dir.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")
    with pytest.raises(OSError, match="redirected backup directory"):
        manager.create_backup()
    assert list(outside.iterdir()) == []


def test_restore_refuses_reparse_archive_attribute(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    archive = tmp_path / "backup.zip"
    _write_zip(archive)
    manager = BackupManager(project)
    _patch_reparse_lstat(monkeypatch, {archive: stat.S_IFREG})
    with pytest.raises(OSError, match="redirected backup archive"):
        manager.restore_backup(archive, confirm=True)
    assert list(project.iterdir()) == []


def test_restore_refuses_symlinked_archive(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    real_zip = tmp_path / "real.zip"
    _write_zip(real_zip)
    link = tmp_path / "link.zip"
    try:
        link.symlink_to(real_zip)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")
    manager = BackupManager(project)
    with pytest.raises(OSError, match="redirected backup archive"):
        manager.restore_backup(link, confirm=True)
    assert list(project.iterdir()) == []


def test_index_folder_skips_reparse_file_and_junction_dir(tmp_path, monkeypatch):
    state = tmp_path / "state"
    source = tmp_path / "sources"
    source.mkdir()
    (source / "real.md").write_text("# ملاحظات\nنص عادي للفهرسة", encoding="utf-8")
    (source / "fake.md").write_text("# مفبرك\nنص لا يجب فهرسته", encoding="utf-8")
    linked = source / "linked"
    linked.mkdir()
    (linked / "secret.md").write_text("سر خارج الحدود", encoding="utf-8")
    _patch_reparse_lstat(monkeypatch, {source / "fake.md": stat.S_IFREG, linked: stat.S_IFDIR})
    knowledge = LocalKnowledgeBase(state)
    result = knowledge.index_folder(source)
    assert result["files"] == 1
