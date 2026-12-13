"""المحادثة مترابطة: النموذج يفتكر كل اللي اتقال (حتى أول رسالة) وحتى الأوامر اللي اتنفذت محليًا."""
import ast
import types
from pathlib import Path

from loky_dialog_memory import build_model_context, clean_text, keywords

ROOT = Path(__file__).resolve().parents[1]


def _chat(first_pairs, filler=80):
    conv = [{"role": "system", "content": "SYS"}]
    for u, a in first_pairs:
        conv += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
    for i in range(filler):
        conv += [{"role": "user", "content": f"سؤال عادي رقم {i} عن الطبخ والرياضة والسفر " * 4},
                 {"role": "assistant", "content": f"رد رقم {i} على السؤال العادي " * 10}]
    return conv


def test_old_fact_is_recalled_after_it_left_the_window():
    conv = _chat([("اسم مشروعي نخلة وبيستخدم PostgreSQL على بورت 5433", "تمام يا صاحبي")])
    out = build_model_context(conv, "كان رقم بورت قاعدة البيانات كام؟")
    assert "5433" in out[0]["content"] and "ذاكرة المحادثة" in out[0]["content"]
    assert all(set(m) == {"role", "content"} for m in out)           # مفيش حقول زيادة للمزود


def test_back_reference_to_the_beginning_includes_first_messages():
    conv = _chat([("بعتلك ده: كود الخصم SAVE20 وتاريخه 2026-12-01", "استلمته"), ("وكمان رقم الطلب A-77", "تمام")])
    out = build_model_context(conv, "ايه اللي بعتهولك في الاول؟")
    assert "SAVE20" in out[0]["content"] and "A-77" in out[0]["content"]


def test_chit_chat_does_not_pull_old_memory():
    conv = _chat([("اسم مشروعي نخلة", "تمام يا صاحبي")])
    assert "ذاكرة المحادثة" not in build_model_context(conv, "تمام شكرا")[0]["content"]


def test_short_chat_is_sent_whole_without_recall():
    conv = [{"role": "system", "content": "SYS"}, {"role": "user", "content": "اسمي مازن"},
            {"role": "assistant", "content": "اهلا مازن"}, {"role": "user", "content": "انا اسمي ايه؟"}]
    out = build_model_context(conv, "انا اسمي ايه؟")
    assert [m["role"] for m in out] == ["system", "user", "assistant", "user"] and out[0]["content"] == "SYS"


def test_size_is_bounded_and_latest_message_with_file_is_kept_whole():
    big = "[محتوى الملف: a.txt]\n" + "س" * 9000
    conv = _chat([], filler=200) + [{"role": "user", "content": big}]
    out = build_model_context(conv, "لخص الملف")
    assert out[-1]["content"] == big
    assert sum(len(m["content"]) for m in out) < 16000 + 12000 * 6 and len(out) <= 62


def test_older_big_messages_are_clipped():
    conv = [{"role": "system", "content": "S"}, {"role": "user", "content": "ك" * 9000}] + _chat([], 3)[1:]
    out = build_model_context(conv, "x y z")
    assert all(len(m["content"]) < 9000 for m in out)


def test_link_markup_becomes_readable_with_file_name():
    t = clean_text("تم [[LOKY_LINK|فتح الصورة|file:///tmp/gen/image_1.png]]")
    assert "فتح الصورة" in t and "image_1.png" in t and "LOKY_LINK" not in t


def test_keywords_strip_arabic_prefixes_and_stopwords():
    assert "بيانات" in keywords("قاعدة البيانات") and "قاعده" in keywords("قاعدة البيانات")
    assert not keywords("تمام شكرا يا لوكي")


# ---- الربط في main.py (بدون Qt): الدالتين الحقيقيتين بتتنفذ ----
def _load_helpers(privacy="normal"):
    src = (ROOT / "modules" / "services" / "chat_runtime.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("_mirror_to_conversation", "_replace_mirrored_user_turn")]
    ns = {"conversation": [{"role": "system", "content": "S"}],
          "PARTIAL_FEATURES": types.SimpleNamespace(state={"privacy_mode": privacy}),
          "UI": types.SimpleNamespace(USER_SENDERS=("أنت", "أنت (صوت)"))}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "main_extract", "exec"), ns)
    return ns


def test_local_commands_enter_the_conversation_and_ai_reply_is_not_duplicated():
    ns = _load_helpers(); conv = ns["conversation"]
    ns["_mirror_to_conversation"]("أنت", "اعمل صورة قطة")
    ns["_mirror_to_conversation"]("LOKY", "تم إنشاء الصورة (image_1.png)")
    assert [m["role"] for m in conv[1:]] == ["user", "assistant"]
    # رد نموذج: المعالج بيضيف الأول ثم add_chat_message يعمل mirror -> لازم ما يتكررش
    ns["_mirror_to_conversation"]("أنت", "ايه اللي عملته؟")
    ns["_replace_mirrored_user_turn"]("ايه اللي عملته؟\n[محتوى الملف: x]\nنص")
    conv.append({"role": "assistant", "content": "عملت صورة قطة"})
    ns["_mirror_to_conversation"]("LOKY", "عملت صورة قطة")
    assert [m["role"] for m in conv[1:]] == ["user", "assistant", "user", "assistant"]
    assert "[محتوى الملف: x]" in conv[3]["content"]     # النسخة الكاملة هي اللي فضلت


def test_private_mode_is_never_mirrored():
    ns = _load_helpers("private")
    ns["_mirror_to_conversation"]("أنت", "سر")
    ns["_mirror_to_conversation"]("LOKY", "رد")
    assert len(ns["conversation"]) == 1


def test_main_uses_the_context_builder_not_a_fixed_24_window():
    src = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "recent = build_model_context(conversation_ref(), message)" in src
    assert "conversation[1:][-MAX_CONVERSATION_MESSAGES:]" not in src
    assert "_mirror_to_conversation(sender, message)" in src
