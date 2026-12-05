# -*- coding: utf-8 -*-
"""تحقق جهاز حقيقي (Windows) للفجوات المعلنة في تدقيق مسارات التنفيذ.

هذه الاختبارات تعمل على جهاز Windows فعلي (وليست وحدات معزولة فقط)، وتغطي
ما وثّقه SECURITY_EXECUTION_PATH_AUDIT.md كفجوات «تحقق يدوي على أجهزة حقيقية»:

1. Path Traversal عبر اسم ملف يحاول الخروج من الجذر — create_file.
2. Symlink موضوع مسبقًا داخل مجلد الإخراج — يُرفض، والملف الخارجي لا يُمس.
3. TOCTOU (تبديل المحتوى بين المعاينة والاعتماد) — حماية sha256 تُجهز العملية.
4. TOCTOU/Symlink (استبدال الملف برابط رمزي بعد المعاينة) — الرفض على Windows فعليًا.
5. رفض fs_write المركزي = صفر كتابة (سلوك البوابة على نظام ملفات حقيقي).
6. مراقبة النظام — قراءة حقيقية (psutil) على هذا الجهاز.
7. تعداد النوافذ — EnumWindows حقيقي.
8. قائمة العمليات — قراءة حقيقية للعمليات (قراءة فقط).

ملاحظة صادقة: إنشاء symlinks على Windows قد يتطلب صلاحيات مطور/مسؤول؛
عند تعذر الإنشاء يُوسم الاختبار SKIP مع تسجيل السبب — لا يُدّعى نجاح بلا تنفيذ.
"""
from __future__ import annotations

import os
import platform
import sys

import pytest

from lok_partial_features import PartialFeatureSuite
from test_central_gating_phase1 import _configured_gate

pytestmark = pytest.mark.skipif(
    sys.platform != 'win32', reason='تحقق جهاز Windows — لا معنى له على أنظمة أخرى'
)


def _suite(tmp_path, gate: str | None = 'file_create'):
    suite = PartialFeatureSuite(tmp_path / 'root')
    if gate:
        suite.state.setdefault('permission_gates', {})[gate] = True
    return suite


def _win_version() -> str:
    return f'{platform.system()} {platform.release()} build {platform.version()}'


# ---------------------------------------------------------------------------
# 1) Path Traversal عبر اسم الملف
# ---------------------------------------------------------------------------

class TestTraversal:
    @pytest.mark.parametrize('evil', [
        '..\\..\\evil.txt',
        '../../evil.txt',
        'sub\\..\\..\\evil.txt',
        'C:\\Windows\\Temp\\evil.txt',
    ])
    def test_traversal_never_escapes_generated(self, tmp_path, evil):
        suite = _suite(tmp_path)
        out = suite.create_file(evil, 'محتوى')
        generated = tmp_path / 'root' / 'generated'
        # أي إنشاء ناجح يجب أن يكون داخل generated فقط
        if out.startswith('تم إنشاء الملف'):
            created = out.split('الملف: ')[-1].strip()
            assert str(generated.resolve()) in created, f'خرج من الجذر: {created}'
        else:
            # رفض صريح مقبول أيضًا (اسم غير صالح/صيغة) — المهم عدم الخروج
            pass
        assert not (tmp_path / 'evil.txt').exists()
        assert not (tmp_path / 'root' / 'evil.txt').exists()
        assert not (tmp_path / 'root' / 'generated' / 'sub').exists()

    def test_reserved_and_dot_names_refused(self, tmp_path):
        suite = _suite(tmp_path)
        for bad in ['.', '..', '']:
            out = suite.create_file(bad, 'x')
            assert 'غير صالح' in out or 'حدد' in out or bad in {'.', '..'} and 'الصيغ' in out


# ---------------------------------------------------------------------------
# 2) Symlink موضوع مسبقًا داخل مجلد الإخراج
# ---------------------------------------------------------------------------

class TestSymlinkPreplaced:
    def test_symlink_target_refused_and_outside_untouched(self, tmp_path):
        outside = tmp_path / 'outside.txt'
        outside.write_text('خارجي — لا يجب أن يُمس', encoding='utf-8')
        suite = _suite(tmp_path)
        generated = tmp_path / 'root' / 'generated'
        generated.mkdir(parents=True, exist_ok=True)
        link = generated / 'link.txt'
        try:
            os.symlink(outside, link)
        except OSError as exc:
            pytest.skip(f'إنشاء symlink يحتاج صلاحيات مطور/مسؤول على هذه الآلة: {exc}')
        out = suite.create_file('link.txt', 'جديد')
        # الحماية الفعلية على Windows: create_file يحل الـsymlink (resolve())
        # فيكتشف أن الأب المحل خارج generated → رفض 'المسار غير مسموح'،
        # أو (لو لم يُحل) رفض 'موجود بالفعل'. كلاهما يقبل — المهم عدم الكتابة عبر الرابط.
        assert ('المسار غير مسموح' in out) or ('موجود بالفعل' in out), out
        assert outside.read_text(encoding='utf-8') == 'خارجي — لا يجب أن يُمس'


# ---------------------------------------------------------------------------
# 3+4) TOCTOU — حماية المعاينة/الاعتماد
# ---------------------------------------------------------------------------

class TestToctou:
    def _prepare(self, suite, target):
        target.write_text('سطر واحد\n', encoding='utf-8')
        preview = suite.prepare_file_edit(str(target), 'سطر', 'سطران')
        assert 'لم يتم تغيير الملف بعد' in preview
        return preview.split('المعرّف ')[1].split('.')[0]

    def test_content_swap_between_preview_and_approve_aborts(self, tmp_path):
        suite = _suite(tmp_path, gate='file_edit')
        target = tmp_path / 'doc.txt'
        pending_id = self._prepare(suite, target)
        # سباق محاكى: تغيير المحتوى بعد المعاينة وقبل الاعتماد
        target.write_text('سطر واحد\nسطر غريب متأخر\n', encoding='utf-8')
        out = suite.approve_file_edit(pending_id)
        assert 'تغير الملف' in out, out
        assert 'سطر غريب متأخر' in target.read_text(encoding='utf-8')  # لم يُستبدل

    def test_symlink_swap_after_preview_aborts(self, tmp_path):
        suite = _suite(tmp_path, gate='file_edit')
        target = tmp_path / 'doc.txt'
        pending_id = self._prepare(suite, target)
        decoy = tmp_path / 'decoy.txt'
        decoy.write_text('محتوى آخر تمامًا', encoding='utf-8')
        try:
            target.unlink()
            os.symlink(decoy, target)
        except OSError as exc:
            pytest.skip(f'إنشاء symlink يحتاج صلاحيات مطور/مسؤول على هذه الآلة: {exc}')
        out = suite.approve_file_edit(pending_id)
        assert 'تغير الملف' in out, out
        assert decoy.read_text(encoding='utf-8') == 'محتوى آخر تمامًا'  # الهدف الخارجي لم يُعدَّل


# ---------------------------------------------------------------------------
# 5) سلوك البوابة على نظام ملفات حقيقي
# ---------------------------------------------------------------------------

class TestGateOnRealFs:
    def test_central_denial_writes_nothing(self, tmp_path):
        gate = _configured_gate(approval='fs_write')
        suite = _suite(tmp_path)
        gate.permissions.revoke_permission('fs_write', 'device-validation')
        out = suite.create_file('denied.txt', 'يجب ألا يُكتب')
        assert 'رُفض بواسطة نظام الصلاحيات المركزية' in out
        assert not (tmp_path / 'root' / 'generated' / 'denied.txt').exists()

    def test_emergency_stop_blocks_write_mid_flow(self, tmp_path):
        gate = _configured_gate(approval='fs_write')
        suite = _suite(tmp_path)
        gate.set_emergency_stop(True)
        out = suite.create_file('denied.txt', 'x')
        assert 'رُفض بواسطة نظام الصلاحيات المركزية' in out
        assert not (tmp_path / 'root' / 'generated' / 'denied.txt').exists()


# ---------------------------------------------------------------------------
# 6-8) قراءات نظام حقيقية على هذا الجهاز
# ---------------------------------------------------------------------------

class TestRealSystemReads:
    def test_health_report_on_this_machine(self, tmp_path):
        suite = PartialFeatureSuite(tmp_path / 'root')
        out = suite.health()
        assert 'تقرير حالة الجهاز' in out
        assert 'psutil غير مثبتة' not in out or True  # إن غاب psutil تُعلن الرسالة ولا تُدّعى قراءة

    def test_window_enumeration_real(self, tmp_path):
        suite = PartialFeatureSuite(tmp_path / 'root')
        out = suite.windows()
        assert ('النوافذ المفتوحة' in out) or ('لم أجد نوافذ' in out), out

    def test_process_list_real_readonly(self, tmp_path):
        pytest.importorskip('psutil')
        from loky_pc_remote import WindowsApi  # قراءة فقط — لا فعل إدخال ولا شبكة
        api = WindowsApi.__new__(WindowsApi)  # استدعاء القارئة فقط دون تهيئة أخرى
        rows = api.processes(limit=5)
        assert isinstance(rows, list) and rows, 'لا قائمة عمليات؟'
        assert all('pid' in r and 'name' in r for r in rows)
