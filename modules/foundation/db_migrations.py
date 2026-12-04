# -*- coding: utf-8 -*-
"""أساس ترحيلات قاعدة البيانات — إصدارية وذرّية (transactional) على SQLite.

حالة واضحة: **LUNA اليوم يخزن كل شيء JSON** (لا sqlite3 في المستودع). هذا
الوحدة أساس مُهيّأ ومُختبَر للترحيلات المستقبلية — وليست جزءًا من تشغيل
التطبيق الحالي. عند اعتماد SQLite فعليًا تُستخدم MIGRATIONS هنا كما هي.

- جدول `schema_version` يسجل الإصدار الحالي.
- كل ترحيل يعمل داخل معاملة واحدة (تُراجع كاملة عند الفشل).
- الترتيب إلزامي: لا يمكن تطبيق ترحيل قبل سابقه.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Migration:
    """ترحيل واحد: إصدار + اسم + دالة تطبق التغييرات على اتصال SQLite."""
    version: int
    name: str
    apply: Callable[[sqlite3.Connection], None]


class MigrationError(RuntimeError):
    pass


def _ensure_version_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        'CREATE TABLE IF NOT EXISTS schema_version ('
        ' version INTEGER NOT NULL, applied_at TEXT NOT NULL DEFAULT'
        " (datetime('now')))"
    )
    count = conn.execute('SELECT COUNT(*) FROM schema_version').fetchone()[0]
    if count == 0:
        conn.execute('INSERT INTO schema_version (version) VALUES (0)')


def current_version(conn: sqlite3.Connection) -> int:
    _ensure_version_table(conn)
    return int(conn.execute('SELECT COALESCE(MAX(version), 0) FROM schema_version').fetchone()[0])


def apply_migrations(conn: sqlite3.Connection, migrations: list) -> int:
    """يطبق كل الترحيلات الأحدث من الإصدار الحالي بالترتيب — يرجع عدد المطبق.

    الفشل يتراجع به عن المعاملة الحالية كاملة ويوقف الباقي (آمن لإعادة المحاولة).

    ملاحظة: الدالة تضبط `conn.isolation_level = None` (autocommit) لتتحكم
    صراحةً في BEGIN/COMMIT/ROLLBACK لكل ترحيل على حدة.
    """
    conn.isolation_level = None  # تحكم صريح بالمعاملات — انظر docstring
    ordered = sorted(migrations, key=lambda m: m.version)
    seen: set = set()
    for migration in ordered:
        if migration.version in seen:
            raise MigrationError(f'duplicate migration version: {migration.version}')
        seen.add(migration.version)
    _ensure_version_table(conn)
    applied = 0
    for migration in ordered:
        version = current_version(conn)
        if migration.version <= version:
            continue
        if migration.version != version + 1:
            raise MigrationError(
                f'gap: current v{version}, migration v{migration.version} skips a version')
        try:
            conn.execute('BEGIN')
            migration.apply(conn)
            conn.execute('INSERT INTO schema_version (version) VALUES (?)',
                         (migration.version,))
            conn.commit()
        except Exception as exc:
            conn.rollback()
            raise MigrationError(f'v{migration.version} ({migration.name}) failed: {exc}') from exc
        applied += 1
    return applied
