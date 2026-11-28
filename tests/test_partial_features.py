import tempfile
import unittest
import base64
import sys
import threading
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
from lok_partial_features import PartialFeatureSuite, is_image_attachment
from lok_capabilities import DocumentReader

class PartialFeatureSuiteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.suite = PartialFeatureSuite(self.root)

    def tearDown(self):
        self.suite.shutdown_background_jobs(timeout=2.0)
        self.tmp.cleanup()

    def test_download_monitor_sets_baseline_then_reports_new_file_without_execution(self):
        downloads = self.root / "Downloads"
        downloads.mkdir()
        (downloads / "old.txt").write_text("existing", encoding="utf-8")
        first = self.suite.monitor_downloads(downloads)
        self.assertIn("خط أساس", first)
        suspicious = downloads / "new.exe"
        suspicious.write_bytes(b"MZ test payload")
        with patch("lok_capabilities.subprocess.run", side_effect=AssertionError("must not execute")):
            result = self.suite.monitor_downloads(downloads)
        self.assertIn("new.exe", result)
        self.assertIn("قابل للتنفيذ", result)
        self.assertIn("لا يتم فتح الملفات أو تشغيلها", result)

    def test_natural_device_status_phrases_are_handled_locally(self):
        with patch.object(self.suite, 'health', return_value='تقرير حالة الجهاز') as health:
            for phrase in ('ايه اخبار الجهاز', 'إيه أخبار الجهاز؟', 'اخبار الجهاز', 'الجهاز عامل ايه'):
                self.assertEqual(self.suite.handle(phrase), 'تقرير حالة الجهاز')
            self.assertEqual(health.call_count, 4)

    def test_health_report_is_read_only_and_includes_platform(self):
        report = self.suite.health()
        self.assertIn('تقرير حالة الجهاز', report)
        self.assertIn('النظام:', report)
        self.assertIn('قراءة فقط', report)

    def test_privacy_mode_persists(self):
        self.suite.privacy('خاص')
        self.assertEqual(PartialFeatureSuite(self.root).state['privacy_mode'], 'private')

    def test_source_log_is_not_claimed_verified(self):
        self.assertIn('لا يعني التحقق', self.suite.log_source('https://example.com'))
        self.assertIn('غير متحقق', self.suite.sources_report())

    def test_file_creation_never_overwrites(self):
        self.suite.permission('إنشاء ملفات', 'سماح')
        first = self.suite.create_file('note.txt', 'one')
        second = self.suite.create_file('note.txt', 'two')
        self.assertIn('تم إنشاء الملف', first)
        self.assertIn('لن أستبدله', second)
        self.assertEqual((self.root/'generated'/'note.txt').read_text(), 'one')

    def test_sandbox_does_not_execute_python(self):
        path = self.root/'sample.py'
        path.write_text('value = 1 + 2', encoding='utf-8')
        self.assertIn('لم يتم تشغيل', self.suite.sandbox_check(str(path)))
        path.write_text('if True print(1)', encoding='utf-8')
        self.assertIn('خطأ صياغة', self.suite.sandbox_check(str(path)))

    def test_learning_path_persists(self):
        self.suite.learning_path('تعلم Python')
        self.assertIn('تعلم Python', self.suite.learning_path(''))
        self.assertGreaterEqual(len(self.suite.state['learning_paths'][0]['steps']), 5)

    def test_simulation_disclaims_prediction(self):
        self.assertIn('ليست تنبؤًا', self.suite.simulate('شراء جهاز'))

    def test_background_hash(self):
        path=self.root/'x.txt'; path.write_text('abc',encoding='utf-8')
        self.assertIn('SHA-256:', self.suite.background_job('hash',str(path)))

    def test_workflow_permission_persists(self):
        self.suite.permission('تشغيل سير العمل', 'سماح')
        self.assertTrue(self.suite.state['permission_gates']['workflow_automation'])

    def test_mouse_keyboard_permission_defaults_to_deny(self):
        self.assertIn('ممنوع افتراضيًا', self.suite.mouse_keyboard_action('press', 'enter'))
        self.suite.permission('ماوس وكيبورد', 'سماح')
        self.assertTrue(self.suite.state['permission_gates']['mouse_keyboard'])

    def test_mouse_keyboard_command_router_and_bounds(self):
        self.suite.permission('ماوس وكيبورد', 'سماح')
        fake = SimpleNamespace(FAILSAFE=False, PAUSE=0, size=lambda: (800, 600), click=lambda **kw: None,
                               moveTo=lambda *a, **kw: None, write=lambda *a, **kw: None,
                               press=lambda *a, **kw: None)
        with patch.dict(sys.modules, {'pyautogui': fake}), patch('lok_partial_features.os.name', 'nt'):
            self.assertIn('تم النقر مرة واحدة', self.suite.handle('انقر عند 500 300'))
            self.assertIn('خارج مساحة الشاشة', self.suite.handle('انقر عند 900 700'))
            self.assertIn('تم إرسال النص', self.suite.handle('اكتب على الكيبورد مرحبا'))

    def test_window_automation_permission_defaults_to_deny(self):
        self.assertIn('ممنوعة افتراضيًا', self.suite.window_action('focus', 'Notepad'))

    def test_permissions_default_deny_and_persist(self):
        self.assertIn('ممنوع افتراضيًا', self.suite.permission())
        self.suite.permission('إنشاء ملفات', 'سماح')
        self.assertTrue(PartialFeatureSuite(self.root).state['permission_gates']['file_create'])

    def test_learning_progress_persists(self):
        self.suite.learning_path('تعلم Python')
        result = self.suite.learning_progress(1, 'المتغيرات وأنواع البيانات')
        self.assertIn('1/8', result)
        self.assertEqual(PartialFeatureSuite(self.root).state['learning_paths'][0]['status'], 'قيد التنفيذ')

    def test_file_scan_reports_hash_without_executing(self):
        path = self.root / 'safe.txt'
        path.write_text('hello', encoding='utf-8')
        result = self.suite.file_scan(str(path))
        self.assertIn('SHA-256:', result)
        self.assertIn('ليس مضاد فيروسات', result)

    def test_knowledge_index_and_search(self):
        folder = self.root / 'docs'; folder.mkdir()
        (folder / 'notes.txt').write_text('LOKY local knowledge test', encoding='utf-8')
        self.assertIn('تم فهرسة', self.suite.index_knowledge(str(folder)))
        self.assertIn('notes.txt', self.suite.search_knowledge('local knowledge'))

    def test_router_exposes_new_local_commands(self):
        self.assertIn('حالة الصلاحيات', self.suite.handle('اعرض الصلاحيات التفصيلية'))
        self.assertIn('مؤشرات', self.suite.handle('افحص العمليات المشبوهة'))

    def test_file_edit_requires_permission_and_confirmation(self):
        path = self.root / 'edit.txt'; path.write_text('before', encoding='utf-8')
        preview = self.suite.prepare_file_edit(str(path), 'before', 'after')
        self.assertIn('لم يتم تغيير الملف بعد', preview)
        edit_id = preview.split('المعرّف ')[1].split('.')[0]
        denied = self.suite.approve_file_edit(edit_id)
        self.assertIn('ممنوع افتراضيًا', denied)
        self.suite.permission('تعديل ملفات', 'سماح')
        approved = self.suite.approve_file_edit(edit_id)
        self.assertIn('تم تطبيق التعديل', approved)
        self.assertEqual(path.read_text(encoding='utf-8'), 'after')

    def test_next_action_uses_pending_tasks(self):
        self.assertIn('مهمة مهمة', self.suite.next_action([{'title': 'مهمة مهمة', 'done': False}]))

    def test_project_tests_run_in_disposable_copy(self):
        project = self.root / 'sample_project'; tests = project / 'tests'
        tests.mkdir(parents=True)
        (tests / 'test_ok.py').write_text('import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertEqual(2, 1+1)\n', encoding='utf-8')
        result = self.suite.run_project_tests(str(project), timeout_seconds=30)
        self.assertIn('نجحت الاختبارات', result)
        self.assertIn('نسخة مؤقتة', result)

    def test_project_audit_is_static_and_reports_syntax(self):
        folder = self.root / 'project'; folder.mkdir()
        (folder / 'good.py').write_text('x = 1', encoding='utf-8')
        (folder / 'bad.py').write_text('if True print(1)', encoding='utf-8')
        result = self.suite.audit_project(str(folder))
        self.assertIn('أخطاء الصياغة: 1', result)
        self.assertIn('لا يشغّل الملفات', result)

    def test_camera_capture_requires_permission(self):
        self.assertIn('ممنوع افتراضيًا', self.suite.camera_capture_analysis('صف الصورة', 'fake-key'))

    def test_camera_capture_is_one_shot_and_releases_device(self):
        self.suite.permission('استخدام الكاميرا', 'سماح')
        events = []
        class FakeCapture:
            def isOpened(self): return True
            def read(self): return True, object()
            def release(self): events.append('released')
        fake_cv2 = SimpleNamespace(VideoCapture=lambda index: (events.append(('open', index)) or FakeCapture()),
                                   imwrite=lambda path, frame: (Path(path).write_bytes(b'fake-image') >= 0))
        with patch.dict(sys.modules, {'cv2': fake_cv2}), patch.object(self.suite, 'analyze_media', return_value='تحليل تجريبي') as analyze:
            result = self.suite.camera_capture_analysis('صف الصورة', 'fake-key')
        self.assertEqual(result, 'تحليل تجريبي')
        self.assertIn(('open', 0), events)
        self.assertIn('released', events)
        analyze.assert_called_once()
        self.assertFalse(Path(analyze.call_args.args[0]).exists())

    def test_vision_requires_supported_media(self):
        path = self.root / 'fake.unsupported'; path.write_text('x', encoding='utf-8')
        self.assertIn('الصيغ المدعومة', self.suite.analyze_media(str(path), api_key='x'))

    def test_readiness_report_lists_external_requirements(self):
        report = self.suite.readiness_report(None)
        self.assertIn('GROQ_API_KEY', report)
        self.assertIn('FFmpeg', report)
        self.assertNotIn('Android ADB', report)
        self.assertIn('LibreOffice', report)
        self.assertIn('sounddevice', report)

    def test_feature_help_lists_commands(self):
        self.assertIn('تحقق من ادعاء', self.suite.handle('اعرض أوامر الميزات'))

    def test_claim_verification_uses_browser_search_tool(self):
        captured = {}
        class FakeGroq:
            def __init__(self, **kwargs):
                self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
            def create(self, **kwargs):
                captured.update(kwargs)
                return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='نتيجة تجريبية مع مصدر'))])
        with patch.dict(sys.modules, {'groq': SimpleNamespace(Groq=FakeGroq)}):
            result = self.suite.verify_claim('اختبار ادعاء', 'fake-key')
        self.assertIn('نتيجة تجريبية', result)
        self.assertEqual(captured['tools'], [{'type': 'browser_search'}])

    def test_image_attachment_detection_uses_existing_files_and_supported_formats(self):
        png = self.root / 'photo.PNG'
        png.write_bytes(b'placeholder')
        txt = self.root / 'notes.txt'
        txt.write_text('not an image', encoding='utf-8')
        self.assertTrue(is_image_attachment(png))
        self.assertFalse(is_image_attachment(txt))
        self.assertFalse(is_image_attachment(self.root / 'missing.jpg'))

    def test_image_analysis_sends_image_payload_to_vision_model(self):
        captured = {}
        class FakeGroq:
            def __init__(self, **kwargs):
                self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
            def create(self, **kwargs):
                captured.update(kwargs)
                return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='وصف صورة تجريبي'))])
        image_path = self.root / 'tiny.png'
        image_path.write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/pWQAAAAASUVORK5CYII='))
        with patch.dict(sys.modules, {'groq': SimpleNamespace(Groq=FakeGroq)}):
            result = self.suite.analyze_media(str(image_path), 'صف الصورة', 'fake-key')
        self.assertIn('وصف صورة تجريبي', result)
        self.assertEqual(captured['model'], 'qwen/qwen3.8-27b')
        self.assertEqual(captured['messages'][0]['content'][1]['type'], 'image_url')

    def test_claim_verification_requires_api_key(self):
        self.assertIn('مفتاح API', self.suite.verify_claim('ادعاء تجريبي'))

    def test_source_verification_rejects_invalid_scheme(self):
        self.assertIn('غير صالح', self.suite.verify_source('file:///etc/passwd'))

    def test_background_job_persists_completion_before_shutdown(self):
        path = self.root / 'work.bin'
        path.write_bytes(b'content')
        started = threading.Event()
        release = threading.Event()
        def slow_job(kind, target):
            started.set()
            self.assertTrue(release.wait(2.0))
            return 'نتيجة المهمة'
        with patch.object(self.suite, 'background_job', side_effect=slow_job):
            result = self.suite.start_background_job('hash', str(path))
            job_id = result.split()[3].rstrip('.')
            self.assertTrue(started.wait(2.0))
            release.set()
            self.suite.shutdown_background_jobs(timeout=2.0)
        job = next(x for x in self.suite.state['background_jobs'] if x['id'] == job_id)
        self.assertEqual(job['status'], 'completed')
        self.assertEqual(job['result'], 'نتيجة المهمة')

    def test_background_jobs_stop_cleanly_on_shutdown(self):
        path = self.root / 'large.bin'
        path.write_bytes(b'x' * (2 * 1024 * 1024))
        result = self.suite.start_background_job('hash', str(path))
        self.assertIn('بدأت المهمة الخلفية', result)
        self.suite.shutdown_background_jobs(timeout=2.0)
        self.assertIn('لا يمكن بدء مهمة جديدة', self.suite.start_background_job('hash', str(path)))

    def test_background_job_is_queued(self):
        path = self.root / 'data.txt'; path.write_text('data', encoding='utf-8')
        result = self.suite.start_background_job('hash', str(path))
        self.assertIn('بدأت المهمة الخلفية', result)
        self.assertIn('background_jobs', self.suite.state)

if __name__ == '__main__': unittest.main()

class PdfOcrTests(unittest.TestCase):
    def test_scanned_pdf_ocr_reads_up_to_forty_pages_and_reports_remaining_pages(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        pdf = Path(tmp.name) / 'scan.pdf'
        pdf.write_bytes(b'%PDF-fake')
        rendered = []

        class FakeImage:
            def close(self): pass
        class FakeBitmap:
            def to_pil(self): return FakeImage()
            def close(self): pass
        class FakePage:
            def __init__(self, index): self.index = index
            def render(self, scale):
                self.assert_scale = scale
                rendered.append(self.index)
                return FakeBitmap()
            def close(self): pass
        class FakeDocument:
            def __init__(self, path): self.pages = [FakePage(i) for i in range(43)]
            def __len__(self): return len(self.pages)
            def __getitem__(self, index): return self.pages[index]
            def close(self): pass

        fake_pdfium = SimpleNamespace(PdfDocument=FakeDocument)
        fake_tesseract = SimpleNamespace(image_to_string=lambda image, lang: 'نص الصفحة')
        fake_pil = SimpleNamespace(Image=object())
        with patch.dict(sys.modules, {'pypdfium2': fake_pdfium, 'pytesseract': fake_tesseract, 'PIL': fake_pil}), \
             patch.object(DocumentReader, '_configure_tesseract', return_value=None):
            result = DocumentReader._ocr_pdf(pdf)
        self.assertEqual(rendered, list(range(40)))
        self.assertIn('أول 40 صفحة', result)
        self.assertIn('43 صفحة', result)
        self.assertIn('نص الصفحة', result)

    def test_image_ocr_rejects_unsupported_extensions_and_large_files(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        suite = PartialFeatureSuite(root)
        unsupported = root / 'archive.exe'
        unsupported.write_bytes(b'MZ')
        self.assertIn('صيغة الملف غير مدعومة', suite.image_ocr(str(unsupported)))
        oversized = root / 'large.png'
        with oversized.open('wb') as handle:
            handle.truncate(30 * 1024 * 1024 + 1)
        self.assertIn('30 ميجابايت', suite.image_ocr(str(oversized)))
        suite.shutdown_background_jobs(timeout=1)



class DownloadMonitorEnhancementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.suite = PartialFeatureSuite(self.root)

    def tearDown(self):
        self.suite.shutdown_background_jobs(timeout=2.0)
        self.tmp.cleanup()

    def test_download_monitor_reports_partial_downloads_without_scanning_as_complete(self):
        downloads = self.root / "DownloadsPartial"
        downloads.mkdir()
        self.suite.monitor_downloads(downloads)
        partial = downloads / "archive.zip.crdownload"
        partial.write_bytes(b"partial")
        report = self.suite.monitor_downloads(downloads)
        self.assertIn("لم يكتمل نقلها بعد", report)
        self.assertIn(partial.name, report)
        self.assertNotIn("ملفًا جديدًا أو متغيرًا", report)

    def test_download_monitor_never_installs_installer_files(self):
        downloads = self.root / "DownloadsInstall"
        downloads.mkdir()
        self.suite.monitor_downloads(downloads)
        installer = downloads / "setup.msi"
        installer.write_bytes(b"not a real installer")
        report = self.suite.monitor_downloads(downloads)
        self.assertIn("setup.msi", report)
        self.assertIn("راجعه يدويًا قبل تشغيله", report)
        self.assertIn("لا يتم فتح الملفات أو تشغيلها أو تثبيتها", report)
