import tempfile
import json
import unittest
import zipfile
from pathlib import Path

from lok_assistant_profiles import AssistantProfileManager
from lok_capabilities import (
    BackupManager, CapabilityRegistry, DocumentReader, LocalKnowledgeBase,
    PluginRegistry, VSCodeTools, FileSafetyInspector, UsageAnalytics, safe_calculate,
)


class CapabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_status_registry_matches_ready_partial_setup_counts(self):
        status = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'catalogs' / 'CAPABILITY_STATUS_AR.json').read_text(encoding='utf-8'))
        counts = status['counts']
        derived = {}
        for row in status['features']:
            derived[row['state']] = derived.get(row['state'], 0) + 1
        # The summary must always equal what the detailed rows actually say.
        self.assertEqual(counts, {k: derived.get(k, 0) for k in ('ready', 'partial', 'needs_setup')})
        self.assertEqual(status['total'], len(status['features']))
        self.assertEqual(status['total'], 77)
        self.assertNotIn('phone_integration', {row['key'] for row in status['features']})
        self.assertNotIn('phone_notifications', {row['key'] for row in status['features']})

    def test_feature_registry_persists_switches(self):
        registry = CapabilityRegistry(self.root)
        self.assertGreaterEqual(len(registry.rows()), 50)
        registry.set_enabled("ocr", True)
        self.assertTrue(CapabilityRegistry(self.root).enabled("ocr"))

    def test_accept_all_enables_every_in_scope_feature_but_not_phone(self):
        registry = CapabilityRegistry(self.root)
        count = registry.set_all_enabled(True)
        self.assertEqual(count, 77)
        self.assertTrue(all(row["enabled"] for row in registry.rows()))
        self.assertFalse(registry.enabled("phone_integration"))
        self.assertFalse(registry.enabled("phone_notifications"))

    def test_assistant_profiles_persist_and_validate(self):
        manager = AssistantProfileManager(self.root)
        self.assertEqual(manager.current, "balanced")
        manager.select("تقني")
        self.assertEqual(AssistantProfileManager(self.root).current, "operator")
        self.assertIn("لا تدّع الوعي", manager.system_guidance())
        with self.assertRaises(ValueError):
            manager.select("unknown-profile")

    def test_assistant_briefing(self):
        manager = AssistantProfileManager(self.root)
        report = manager.briefing([{"title": "اختبار", "done": False}, {"title": "قديم", "done": True}])
        self.assertIn("المهام المعلقة: 1", report)
        self.assertIn("اختبار", report)

    def test_text_document_reader(self):
        path = self.root / "sample.txt"
        path.write_text("LOK offline context", encoding="utf-8")
        self.assertIn("LOK offline context", DocumentReader.read(path))

    def test_local_knowledge_index(self):
        (self.root / "notes.md").write_text("memory planning context", encoding="utf-8")
        kb = LocalKnowledgeBase(self.root)
        self.assertEqual(kb.index_folder(self.root)["files"], 1)
        self.assertTrue(kb.search("planning context"))

    def test_plugin_registry_is_not_auto_enabled(self):
        registry = PluginRegistry(self.root)
        item = registry.register("sample", "metadata only")
        self.assertFalse(item["enabled"])
        self.assertFalse(item["trusted"])

    def test_backup_excludes_environment_file(self):
        (self.root / "main.py").write_text("print('ok')", encoding="utf-8")
        (self.root / ".env").write_text("GROQ_API_KEY=secret", encoding="utf-8")
        archive_path = BackupManager(self.root).create_backup()
        with zipfile.ZipFile(archive_path) as archive:
            self.assertIn("main.py", archive.namelist())
            self.assertNotIn(".env", archive.namelist())

    def test_safe_calculator_rejects_code(self):
        self.assertEqual(safe_calculate("2 + 3 * (4 - 1)"), 11)
        with self.assertRaises(Exception):
            safe_calculate('__import__("os").system("whoami")')

    def test_file_safety_report_is_static(self):
        path = self.root / 'sample.exe'
        path.write_bytes(b'MZ sample')
        report = FileSafetyInspector.inspect(path)
        self.assertEqual(len(report['sha256']), 64)
        self.assertTrue(report['flags'])

    def test_usage_analytics_counts_audit_events(self):
        (self.root / 'audit_log.jsonl').write_text(
            '{"event":"chat"}\n{"event":"chat"}\n{"event":"task_created"}\n',
            encoding='utf-8'
        )
        summary = dict(UsageAnalytics(self.root).summary())
        self.assertEqual(summary['chat'], 2)
        self.assertEqual(summary['task_created'], 1)

    def test_diagnostic_manifest_does_not_require_user_runtime_config(self):
        from tools.diagnostics import diagnose_lok
        self.assertNotIn('lok_config.json', diagnose_lok.FILES)
        self.assertIn('OpenCV', diagnose_lok.MODULES)
        self.assertIn('FFprobe', diagnose_lok.TOOLS)
        self.assertIn('LibreOffice', diagnose_lok.TOOLS)

    def test_python_syntax_checker(self):
        path = self.root / "valid.py"
        path.write_text("value = 10\n", encoding="utf-8")
        self.assertEqual(VSCodeTools.check_python(path), [])
        path.write_text("if True print(1)", encoding="utf-8")
        self.assertTrue(VSCodeTools.check_python(path))


if __name__ == "__main__":
    unittest.main()


def test_pdf_pages_keep_their_numbers_for_citation():
    """كل معلومة من PDF ترتبط بصفحتها: [صفحة N] قبل نص الصفحة، والفارغة تُتخطى."""
    import sys
    import types

    fake_pypdf = types.ModuleType("pypdf")

    class _FakePage:
        def __init__(self, text):
            self._text = text

        def extract_text(self):
            return self._text

    class _FakeReader:
        def __init__(self, _path, strict=False):
            self.pages = [_FakePage("الصفحة الأولى"), _FakePage(""), _FakePage("الصفحة الثالثة")]

    fake_pypdf.PdfReader = _FakeReader
    original = sys.modules.get("pypdf")
    sys.modules["pypdf"] = fake_pypdf
    try:
        path = Path(tempfile.mkdtemp()) / "fake.pdf"
        path.write_bytes(b"%PDF-fake")
        text = DocumentReader.read(path)
    finally:
        if original is None:
            sys.modules.pop("pypdf", None)
        else:
            sys.modules["pypdf"] = original
    assert "[صفحة 1]" in text and "الصفحة الأولى" in text
    assert "[صفحة 3]" in text and "الصفحة الثالثة" in text
    assert "[صفحة 2]" not in text, "الصفحات الفارغة لا تُرقَّم كمحتوى"
