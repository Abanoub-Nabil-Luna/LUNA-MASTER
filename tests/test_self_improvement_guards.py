"""Guards around AI-driven self modification and autonomous learning (2026-11-04)."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def _stub_gui_deps():
    """Let these pure-logic tests run where PySide6/groq are not installed."""
    try:
        import PySide6.QtCore  # noqa: F401
    except ImportError:
        qt = types.ModuleType("PySide6")
        core = types.ModuleType("PySide6.QtCore")

        class QThread:
            def __init__(self, *a, **k):
                self._interrupted = False

            def isInterruptionRequested(self):
                return self._interrupted

            def requestInterruption(self):
                self._interrupted = True

        core.QThread = QThread
        core.Signal = lambda *a, **k: None
        qt.QtCore = core
        sys.modules.update({"PySide6": qt, "PySide6.QtCore": core})
    try:
        import groq  # noqa: F401
    except ImportError:
        g = types.ModuleType("groq")
        g.Groq = object
        sys.modules["groq"] = g


_stub_gui_deps()
import self_improvement as si  # noqa: E402
import autonomous_learning as al  # noqa: E402


def test_added_dangerous_call_is_detected():
    before = "def f():\n    return 1\n"
    after = "import os\ndef f():\n    os.system('calc')\n    return 1\n"
    assert "call:os.system" in si.introduced_risks(before, after)


def test_added_risky_import_is_detected():
    assert "import:subprocess" in si.introduced_risks("x = 1\n", "import subprocess\nx = 1\n")


def test_harmless_fix_passes():
    before = "def add(a, b):\n    return a - b\n"
    after = "def add(a, b):\n    return a + b\n"
    assert si.introduced_risks(before, after) == []


def test_existing_risky_calls_are_not_penalised():
    src = "import os\nos.remove('a')\n"
    assert si.introduced_risks(src, src + "y = 2\n") == []


def test_more_of_an_existing_risk_is_rejected():
    before = "import os\nos.remove('a')\n"
    after = "import os\nos.remove('a')\nos.remove('b')\n"
    assert "call:os.remove" in si.introduced_risks(before, after)


def _engine(tmp_path):
    engine = si.SelfImprovementEngine.__new__(si.SelfImprovementEngine)
    engine.project_dir = tmp_path.resolve()
    engine.max_file_size = 1024 * 1024
    engine.excluded_dirs = {".git", "self_improvement_data"}
    engine.excluded_files = {".env"}
    return engine


def test_security_core_files_cannot_be_auto_edited(tmp_path):
    engine = _engine(tmp_path)
    for name in ("lok_core.py", "computer_control.py", "self_improvement.py"):
        (tmp_path / name).write_text("x = 1\n", encoding="utf-8")
        try:
            engine._safe_target(name)
        except ValueError as exc:
            assert "ملف أمان" in str(exc)
        else:
            raise AssertionError(name + " must be protected")
    (tmp_path / "helper.py").write_text("x = 1\n", encoding="utf-8")
    assert engine._safe_target("helper.py").name == "helper.py"


def test_path_traversal_still_rejected(tmp_path):
    engine = _engine(tmp_path)
    for bad in ("../x.py", "/etc/passwd"):
        try:
            engine._safe_target(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_learning_json_corrupt_is_preserved(tmp_path):
    bad = tmp_path / "knowledge.json"
    bad.write_text("{oops", encoding="utf-8")
    assert al.load_json(bad, {"items": []}) == {"items": []}
    assert list(tmp_path.glob("knowledge.json.corrupt-*"))


def test_suggestion_ids_unique_in_tight_loop():
    engine = al.AutonomousLearningEngine.__new__(al.AutonomousLearningEngine)
    engine.suggestions = {"items": []}
    ids = []
    for _ in range(5):
        new_id = engine._next_suggestion_id()
        engine.suggestions["items"].append({"id": new_id})
        ids.append(new_id)
    assert len(set(ids)) == 5


def test_chat_cannot_open_command_shells():
    import computer_control as cc
    assert "cmd" not in cc.BUILTIN_APPS and "powershell" not in cc.BUILTIN_APPS
