"""اختبارات قبول: الشخصية الاجتماعية، الإشعارات، الصور الدائرية، وتوصيلها في main.py."""
import re
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

import loky_notify as N
import lok_ui_kit as UI
from lok_avatars import AvatarStore
from loky_social_engine import SocialPersonalityEngine, classify, parse_time

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")


@pytest.fixture
def eng(tmp_path):
    return SocialPersonalityEngine(tmp_path)


# ---------------- الشخصية الاجتماعية ----------------
@pytest.mark.parametrize("text,kind", [
    ("إنت غبي يا لوكي 😂", "banter_insult"),
    ("يا عم انت غبي ههههه", "banter_insult"),
    ("انت غبي", "serious_insult"),
    ("خلاص يا لوكي متزعلش، أنت صاحبي", "reconcile"),
    ("نجحت في الامتحان!", "joy"),
    ("انا متضايق اوي النهارده", "sad"),
    ("صباح الخير", "greeting"),
    ("اشرح لي الدرس", "neutral"),
    ("تابع الشرح", "neutral"),
    ("", "neutral"),
])
def test_classify(text, kind):
    assert classify(text)["kind"] == kind


def test_guidance_distinguishes_banter_from_serious_and_states_simulation(eng):
    banter = eng.message_guidance("إنت غبي يا لوكي 😂")
    assert "زعلت" in banter and "مش مشاعر بشرية حقيقية" in banter
    serious = eng.message_guidance("انت غبي")
    assert "ما تهزرش" in serious and "مش مشاعر بشرية حقيقية" in serious
    assert eng.message_guidance("اشرح الدرس") == ""


def test_social_personality_can_be_stopped_and_resumed(eng):
    assert "وقفت" in eng.command("وقف الشخصية الاجتماعية")
    assert eng.message_guidance("إنت غبي 😂") == ""
    assert "رجعت" in eng.command("فعّل الشخصية الاجتماعية")
    assert eng.message_guidance("إنت غبي 😂") != ""


def test_style_is_learned_without_storing_raw_text(eng, tmp_path):
    for _ in range(12):
        eng.observe("ازيك يا عم عايز اعرف دي بتشتغل ازاي 😂")
    saved = tmp_path / "lok_data" / "social_settings.json"
    assert saved.exists() and "ازيك" not in saved.read_text(encoding="utf-8")
    assert "عامية" in eng.message_guidance("ازيك يا عم")


def test_initiative_is_opt_in_user_timed_and_once_per_day(eng):
    now = datetime(2026, 11, 10, 20, 5)
    assert eng.due_messages(now) == []                      # مقفولة افتراضيًا
    assert "20:00" in eng.command("اسألني عن يومي الساعة 8 مساء", now)
    first = eng.due_messages(now)
    assert first and first[0][0] == "checkin"
    assert eng.due_messages(now) == []                      # مرة واحدة
    assert eng.due_messages(datetime(2026, 11, 11, 20, 5))  # واليوم اللي بعده
    eng.command("وقف المبادرة", now)
    assert eng.due_messages(datetime(2026, 11, 12, 20, 5)) == []


def test_checkin_respects_quiet_hours_passed_by_notification_settings(eng):
    now = datetime(2026, 11, 10, 20, 5)
    eng.command("اسألني عن يومي الساعة 8 مساء", now)
    assert eng.due_messages(now, quiet=("19:00", "22:00")) == []


def test_followups_are_scheduled_listed_cancelled_and_dont_hijack(eng):
    now = datetime(2026, 11, 10, 2, 0)
    assert "مقابلة الشغل" in eng.command("تابع معايا مقابلة الشغل بعد 3 ايام", now)
    assert eng.command("تابع الشرح", now) is None and eng.command("كمل", now) is None
    assert "مقابلة الشغل" in eng.command("اعرض متابعات", now)
    assert "شلت" in eng.command("الغ متابعة 1", now)
    assert "مقابلة الشغل" not in eng.command("اعرض متابعات", now)


def test_parse_time():
    assert parse_time("الساعة 8", True) == "20:00" and parse_time("8 صباحا") == "08:00"
    assert parse_time("9:30 مساء") == "21:30" and parse_time("25") is None


# ---------------- الإشعارات ----------------
def test_notification_defaults_and_quiet_hours_across_midnight():
    st = {}
    assert N.should_notify("reply", st, datetime(2026, 11, 10, 15, 0))
    assert not N.should_notify("reply", st, datetime(2026, 11, 10, 23, 30))
    assert not N.should_notify("reply", st, datetime(2026, 11, 10, 2, 0))
    assert N.should_notify("reminder", st, datetime(2026, 11, 10, 2, 0))        # التذكير بيعدّي
    assert not N.should_notify("checkin", st, datetime(2026, 11, 10, 15, 0))    # بإذنه فقط


def test_notification_commands_and_privacy():
    st = {}
    when = datetime(2026, 11, 10, 15)
    assert N.handle_command("وقف إشعارات الردود", st)[1] and not N.should_notify("reply", st, when)
    assert N.handle_command("فعّل إشعارات الردود", st)[1] and N.should_notify("reply", st, when)
    N.handle_command("ساعات الهدوء من 10 مساء إلى 7 صباحا", st)
    assert st["notifications"]["quiet"] == {"enabled": True, "start": "22:00", "end": "07:00"}
    N.handle_command("اخفي محتوى الإشعارات", st)
    title, body = N.render("reply", "t", "سر", st)
    assert "سر" not in body and body.startswith("وصول رد من LUNA")
    N.handle_command("وقف كل الاشعارات", st)
    assert not N.should_notify("reminder", st)
    assert "ساعات الهدوء" in N.handle_command("اعرض الإشعارات", st)[0]
    assert N.handle_command("ازيك", st) is None


def test_due_events_once_per_day_and_summary_command_exists():
    st = {}
    now = datetime(2026, 11, 10, 21, 5)
    ev = N.due_events(st, now, first_open=True)
    assert {c for c, *_ in ev} == {"welcome", "daily_summary"}
    assert N.due_events(st, now, first_open=True) == []
    assert not N.should_notify("welcome", {}, now)          # الترحيب مقفول افتراضيًا
    assert re.search(r"ملخص\s+اليوم", N.due_events({}, now)[0][2]) and "ملخص\\s+اليوم" in MAIN


def test_category_for_legacy_titles():
    assert N.category_for("LOKY — تعذر إكمال المهمة") == "error"
    assert N.category_for("LOKY — اكتمل تحليل الصورة") == "media_done"
    assert N.category_for("LOKY — اكتمل الرد") == "reply"


# ---------------- الصور الدائرية ----------------
def _img(path, color):
    Image.new("RGB", (300, 200), color).save(path)
    return path


def test_avatar_change_reset_and_disable(tmp_path):
    store = AvatarStore(tmp_path)
    assert store.path("user") is None                       # لسه الافتراضي
    src = _img(tmp_path / "me.png", (200, 30, 30))
    reply, changed = store.handle_command("خلي دي صورتي", str(src))
    assert changed and "صورتك" in reply
    out = Path(store.path("user"))
    with Image.open(out) as im:
        assert im.size == (128, 128) and im.mode == "RGBA"
        assert im.getpixel((0, 0))[3] == 0 and im.getpixel((64, 64))[3] == 255   # دائرية
    assert AvatarStore(tmp_path).path("user")               # بتفضل بعد إعادة التشغيل
    _img(tmp_path / "bot.png", (30, 30, 200))
    assert store.handle_command("غيّر صورة لوكي", str(tmp_path / "bot.png"))[1] and store.path("loky")
    assert store.handle_command("رجّع صورتي للافتراضي")[1] and store.path("user") is None
    assert store.handle_command("وقف الصور الشخصية")[1] and not store.enabled
    assert store.handle_command("فعّل الصور الشخصية")[1] and store.enabled
    assert store.handle_command("اشرح الدرس") is None


def test_avatar_rejects_non_images(tmp_path):
    store = AvatarStore(tmp_path)
    bad = tmp_path / "x.png"; bad.write_text("not an image")
    reply, changed = store.handle_command("غيّر صورتي", str(bad))
    assert not changed and "مش صورة" in reply


def test_ui_uses_custom_avatar_and_can_hide_it(tmp_path):
    store = AvatarStore(tmp_path)
    store.set_image("user", _img(tmp_path / "me.png", (10, 200, 10)))
    UI.set_avatars(store.path("user"), None, True)
    try:
        html_user = UI.render_message_html("أنت", "ازيك")
        assert "data:image/png;base64," in html_user and "width='42'" in html_user
        default_html = UI.render_message_html("LOKY", "اهلا")
        assert "data:image/png;base64," in default_html
        UI.set_avatars(None, None, False)
        assert "data:image/png" not in UI.render_message_html("أنت", "ازيك")
    finally:
        UI.set_avatars(None, None, True)


def test_inline_image_token_only_allows_local_images():
    ok = UI.inline_markdown("تمام\n[[LOKY_IMAGE|file:///tmp/a.png]]")
    assert '<img src="file:///tmp/a.png"' in ok
    bad = UI.inline_markdown("[[LOKY_IMAGE|http://evil.example/a.png]]")
    assert "<img" not in bad and "evil" not in bad


# ---------------- التوصيل في main.py ----------------
def test_main_is_wired_to_social_notify_avatars_and_dialog_memory():
    for needle in (
        "SOCIAL = SocialPersonalityEngine(BASE_DIR)", "SOCIAL.command(message)", "SOCIAL.observe(message)",
        "SOCIAL.message_guidance(message)", "SOCIAL.due_messages(now, quiet=_qs)",
        "NOTIFY.handle_command(message, PARTIAL_FEATURES.state)", "NOTIFY.should_notify(", "NOTIFY.render(",
        "NOTIFY.due_events(state, now, first_open)", "AVATARS.handle_command(message, _att_img)",
        "UI.set_avatars(", "SOCIAL_TICK.setInterval(60000)", "recent = build_model_context(conversation_ref(), message)",
        "_mirror_to_conversation(sender, message)",
    ):
        assert needle in MAIN, needle
    assert main_private_guard()


def main_private_guard():
    # المبادرة والتعلّم من الأسلوب لا يشتغلوا في وضع الخصوصية الخاص
    return MAIN.count("PARTIAL_FEATURES.state.get('privacy_mode') != 'private'") >= 3 and \
        "if state.get('privacy_mode') != 'private':" in MAIN
