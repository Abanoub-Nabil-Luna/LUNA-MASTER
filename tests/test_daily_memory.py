from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from loky_daily_memory import DailyAdaptiveMemory, DailyMemoryError


def test_daily_memory_records_preferences_and_day_items_separately(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    memory.add_preference("أفضل شرح الخطوات واحدة واحدة")
    memory.set_daily_item("goals", "إنهاء مراجعة الرياضيات")
    memory.set_daily_item("notes", "اليوم أحتاج إجابات مختصرة")
    context = memory.prompt_context()
    assert "أفضل شرح الخطوات واحدة واحدة" in context
    assert "إنهاء مراجعة الرياضيات" in context
    assert "اليوم أحتاج إجابات مختصرة" in context
    assert "لا تُنقل تلقائيًا إلى الغد" in context


def test_daily_memory_counts_messages_without_storing_raw_text(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    private_content = "هذه جملة خاصة لا يجب حفظها حرفيًا"
    memory.observe_message(private_content)
    raw = memory.path.read_text(encoding="utf-8")
    assert private_content not in raw
    assert '"messages": 1' in raw


def test_daily_memory_rejects_secrets_and_sensitive_notes(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    for value in ("api_key=abc123", "عنوان المنزل: شارع تجريبي"):
        try:
            memory.add_preference(value)
            assert False, "unsafe item should be rejected"
        except DailyMemoryError:
            pass


def test_daily_memory_can_be_paused_and_daily_state_cleared(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    memory.set_daily_item("goals", "هدف تجريبي")
    assert memory.clear_day() is True
    assert "هدف تجريبي" not in memory.prompt_context()
    memory.set_enabled(False)
    memory.observe_message("رسالة بعد الإيقاف")
    assert '"messages": 0' not in memory.path.read_text(encoding="utf-8")
    assert memory.prompt_context() == ""


def test_corrections_create_temporary_style_signals_not_raw_text(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    correction = "لا، قصدي اختصر الإجابة وبالمصري"
    memory.observe_message(correction)
    raw = memory.path.read_text(encoding="utf-8")
    assert correction not in raw
    prompt = memory.prompt_context()
    assert "تفضيل الاختصار ظهر في تصحيح اليوم" in prompt
    assert "تفضيل لغة/لهجة معينة ظهر اليوم" in prompt


def test_day_notes_do_not_carry_into_next_calendar_day(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    import loky_daily_memory as daily_module

    memory = DailyAdaptiveMemory(tmp_path)
    monkeypatch.setattr(daily_module, "_now", lambda: datetime(2026, 11, 6, 12, tzinfo=timezone.utc))
    memory.set_daily_item("notes", "ملاحظة خاصة بيوم الجمعة")
    friday_context = memory.prompt_context()
    assert "ملاحظة خاصة بيوم الجمعة" in friday_context

    monkeypatch.setattr(daily_module, "_now", lambda: datetime(2026, 11, 7, 12, tzinfo=timezone.utc))
    saturday_context = memory.prompt_context()
    assert "ملاحظة خاصة بيوم الجمعة" not in saturday_context
    assert "تفضيلات ثابتة صرّح بها المستخدم" not in saturday_context


def test_persona_gate_blocks_preferences_and_corrections_when_denied(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path, allowed_kinds=lambda: ())
    result = memory.add_preference("أفضل إجابات مختصرة")
    assert "غير مصرَّح" in result
    memory.observe_message("لا، قصدي اختصر")
    raw = memory.path.read_text(encoding="utf-8")
    assert "أفضل إجابات مختصرة" not in raw
    assert '"corrections": 0' not in raw or '"corrections": 1' not in raw
    assert "preferences" not in raw or raw.count('"corrections": 1') == 0


def test_persona_gate_allows_granted_kinds(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path, allowed_kinds=lambda: ("preferences", "corrections"))
    assert "حفظت التفضيل" in memory.add_preference("أفضل إجابات مختصرة")
    memory.observe_message("لا، قصدي اختصر")
    day = memory._read()["days"][memory._day_key()]
    assert day["corrections"] == 1


def test_persona_gate_fails_closed_on_provider_error(tmp_path):
    def broken():
        raise RuntimeError("profile unavailable")

    memory = DailyAdaptiveMemory(tmp_path, allowed_kinds=broken)
    assert "غير مصرَّح" in memory.add_preference("أي تفضيل")
    memory.observe_message("لا، قصدي اختصر")
    day = memory._read()["days"][memory._day_key()]
    assert day["corrections"] == 0


def test_no_provider_keeps_legacy_behavior(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    assert "حفظت التفضيل" in memory.add_preference("أفضل إجابات مختصرة")
    memory.observe_message("لا، قصدي اختصر")
    day = memory._read()["days"][memory._day_key()]
    assert day["corrections"] == 1


def test_persona_tag_is_stamped_and_persisted(tmp_path):
    tag = {"persona_name": "LUNA", "persona_version": 1, "grants": ("preferences",)}
    memory = DailyAdaptiveMemory(tmp_path, persona_tag=lambda: dict(tag))
    memory.set_daily_item("notes", "ملاحظة")
    data = memory._read()
    assert data["persona"]["persona_name"] == "LUNA"
    assert '"persona_name": "LUNA"' in memory.path.read_text(encoding="utf-8")


def test_persona_tag_provider_error_does_not_break_reads(tmp_path):
    def broken():
        raise RuntimeError("profile unavailable")

    memory = DailyAdaptiveMemory(tmp_path, persona_tag=broken)
    memory.set_daily_item("notes", "ملاحظة")
    assert "persona" not in memory._read()
