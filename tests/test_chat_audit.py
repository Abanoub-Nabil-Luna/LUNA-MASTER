from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loky_chat_audit import run_audit

class Registry:
    def rows(self):
        return [{"state": "ready"}, {"state": "partial"}, {"state": "needs_setup"}]
class Router:
    provider = "groq"
    fallbacks = ["gemini"]
    KEY_ENVS = {"gemini": "GEMINI_API_KEY"}
    def api_key(self): return "test-key"
    def _model_for(self, provider): return "test-model"
class Architecture:
    def report(self): return "11 systems"
class Hub:
    def integrity_report(self): return "registered tools"

def test_audit_is_callable_and_truthfully_marks_missing_provider_key(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    report = run_audit(tmp_path, Registry(), Router(), Architecture(), Hub())
    assert "الأنظمة المعمارية" in report
    assert "المزود الاحتياطي gemini" in report
    assert "GEMINI_API_KEY" in report
    assert "ليس اختبارًا وظيفيًا لكل قدرة" in report

def test_audit_detects_python_syntax_failure(tmp_path, monkeypatch):
    (tmp_path / "bad.py").write_text("def broken(:\n", encoding="utf-8")
    report = run_audit(tmp_path, Registry(), Router(), Architecture(), Hub())
    assert "[فشل] ترجمة ملفات Python" in report
