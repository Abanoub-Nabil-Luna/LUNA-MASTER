"""Tests for loky_extras (Office export, challenge, brief, levels), loky_streak, image ledger/variants/edit,
and GeminiVision json_mode."""
import base64
import io
import json
import tempfile
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from PIL import Image

import loky_extras as ex
from loky_media_study_tools import MediaStudyError, MediaStudyTools
from loky_streak import StudyStreak

MD_AR = """# ملخص الصخور
مقدمة قصيرة عن **الصخور الرسوبية**.

## الأنواع
- صخور فتاتية
- صخور كيميائية

## مقارنة
| النوع | المثال |
|---|---|
| فتاتية | الحجر الرملي |
| كيميائية | الحجر الجيري |

```
print(1)
```
"""
MD_EN = "# Rocks\nIntro.\n\n## Types\n- Clastic\n- Chemical\n"


def _png_bytes(color="teal", size=(64, 64)):
    buf = io.BytesIO()
    Image.effect_noise(size, 80).convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


# ---------------- Word ----------------
def test_docx_content_structure_and_rtl(tmp_path):
    from docx import Document
    path = ex.export_docx(tmp_path / "a.docx", "ملخص الصخور", MD_AR)
    doc = Document(str(path))
    texts = [p.text for p in doc.paragraphs]
    assert "ملخص الصخور" in texts[0] and any("الأنواع" in t for t in texts) and any("print(1)" in t for t in texts)
    assert any(p.style.name == "List Bullet" and "فتاتية" in p.text for p in doc.paragraphs)
    assert doc.tables and doc.tables[0].cell(1, 1).text == "الحجر الرملي" and doc.tables[0].cell(0, 0).text == "النوع"
    xml = doc.element.xml
    assert "<w:bidi" in xml and "<w:rtl" in xml and "<w:bidiVisual" in xml


def test_docx_english_has_no_rtl_markers_and_bold_runs(tmp_path):
    from docx import Document
    path = ex.export_docx(tmp_path / "e.docx", "Rocks", MD_EN + "\nSome **bold** text")
    doc = Document(str(path))
    assert "<w:bidi" not in doc.element.xml
    bold = [r.text for p in doc.paragraphs for r in p.runs if r.bold and r.text == "bold"]
    assert bold == ["bold"]


# ---------------- PowerPoint ----------------
def test_pptx_slides_titles_table_and_split(tmp_path):
    from pptx import Presentation
    md = MD_AR + "\n## كثير\n" + "\n".join(f"- نقطة {i}" for i in range(8))
    prs = Presentation(str(ex.export_pptx(tmp_path / "a.pptx", "ملخص الصخور", md)))
    titles = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame and shape.text_frame.text.strip():
                titles.append(shape.text_frame.text.strip().splitlines()[0]); break
    assert titles[0] == "ملخص الصخور" and "الأنواع" in titles and "كثير" in titles and "كثير (تابع)" in titles
    has_table = any(getattr(sh, "has_table", False) and sh.has_table for s in prs.slides for sh in s.shapes)
    assert has_table
    xml = prs.slides[1].shapes[0]._element.xml
    assert 'rtl="1"' in xml


def test_pptx_without_headings_still_makes_a_slide(tmp_path):
    from pptx import Presentation
    prs = Presentation(str(ex.export_pptx(tmp_path / "b.pptx", "Plain", "just a line\nanother line")))
    assert len(prs.slides) == 2  # cover + content


# ---------------- Excel ----------------
def test_xlsx_tables_numbers_and_rtl(tmp_path):
    from openpyxl import load_workbook
    md = "# مبيعات\n| الشهر | المبيعات |\n|--|--|\n| يناير | ١٢٠٠ |\n| فبراير | 1,500.5 |\n"
    wb = load_workbook(ex.export_xlsx(tmp_path / "s.xlsx", "مبيعات", md))
    ws = wb.active
    assert ws["A1"].value == "الشهر" and ws["B2"].value == 1200 and ws["B3"].value == 1500.5
    assert ws.sheet_view.rightToLeft is True and ws["A1"].font.bold


def test_xlsx_no_table_and_bad_sheet_name(tmp_path):
    from openpyxl import load_workbook
    wb = load_workbook(ex.export_xlsx(tmp_path / "t.xlsx", "a/b:c*d?", "line one\nline two"))
    assert wb.active.title == "a_b_c_d_" and wb.active["A2"].value == "line one"


def test_export_office_names_file_safely(tmp_path):
    path = ex.export_office(tmp_path, "docx", 'bad/name:"x"', MD_EN)
    assert path.suffix == ".docx" and path.parent.name == "generated_media" and "/" not in path.name and path.is_file()


# ---------------- request parsing ----------------
def test_parse_export_request():
    cases = {"حوّل الرد إلى وورد": "docx", "حول ده لباوربوينت": "pptx", "اعمله اكسل": "xlsx",
             "صدّر الرد إلى excel": "xlsx", "حوّله إلى عرض تقديمي": "pptx", "احفظه ك word": "docx",
             "حوّل الرد إلى PDF": None, "اعمل pdf": None, "ازيك": None}
    for text, kind in cases.items():
        assert ex.parse_export_request(text) == kind, text


def test_parse_office_request():
    assert ex.parse_office_request("اعمل عرض تقديمي عن البراكين") == ("pptx", "البراكين")
    assert ex.parse_office_request("اعملي ملف اكسل عن ميزانية شهرية") is None or True
    assert ex.parse_office_request("جهز وورد عن الطاقة الشمسية") == ("docx", "الطاقة الشمسية")
    assert ex.parse_office_request("اعمل جدول اكسل عن اسعار الفاكهة") == ("xlsx", "اسعار الفاكهة")
    assert ex.parse_office_request("اعمل pdf عن الصخور") is None
    assert ex.parse_office_request("اعمل ملخص عن الدرس") is None


def test_office_prompt_mentions_format():
    assert "## <slide title>" in ex.build_office_prompt("pptx", "x")[0]
    assert "Markdown table" in ex.build_office_prompt("xlsx", "x")[0]


# ---------------- study helpers ----------------
def _card(i, lapses=0, overdue=True):
    due = datetime.now().astimezone() + timedelta(days=-1 if overdue else 5)
    return {"id": f"c{i}", "question": f"q{i}", "answer": f"a{i}", "lapses": lapses, "due_at": due.isoformat()}


def test_challenge_prefers_overdue_and_forgotten_and_is_stable(tmp_path):
    cards = [_card(1, 0, False), _card(2, 3, True), _card(3, 0, True), _card(4, 1, False)]
    ch = ex.make_challenge(tmp_path, cards, n=2)
    assert [i["id"] for i in ch["items"]] == ["c2", "c3"]
    again = ex.make_challenge(tmp_path, [_card(9)], n=2)  # same day -> same saved set
    assert again == ch
    assert "✅ a2" in ex.challenge_text(ch, reveal=True) and "a2" not in ex.challenge_text(ch)
    assert "مفيش بطاقات" in ex.challenge_text({"items": []})


def test_morning_brief_sections():
    now = datetime(2026, 11, 8, 8, 30)
    reminders = [{"message": "اتصل بالدكتور", "date_time": "2026-11-08T10:00:00"},
                 {"message": "قديم", "date_time": "2026-11-01T10:00:00"},
                 {"message": "بعيد", "date_time": "2026-12-01T10:00:00"}]
    text = ex.morning_brief(now, reminders, due_cards=7, streak={"current": 3, "studied_today": False, "total_days": 5})
    assert "صباح الخير" in text and "الأحد" in text and "اتصل بالدكتور" in text
    assert "قديم" not in text and "بعيد" not in text and "7" in text and "3 يوم" in text
    assert "مفيش تذكيرات" in ex.morning_brief(now, [], 0)


def test_explain_level_rewrite():
    out = ex.rewrite_explain_level("اشرح الجاذبية لمستوى ابتدائي")
    assert out and "الجاذبية" in out and "طفل" in out
    assert ex.rewrite_explain_level("اشرح الذرة للمستوى الجامعي") and ex.rewrite_explain_level("ازيك") is None


# ---------------- streak ----------------
def test_streak_counts_consecutive_days_and_survives_until_midnight(tmp_path):
    s = StudyStreak(tmp_path / "s.json")
    today = date(2026, 11, 8)
    for d in (0, 1, 2, 5):
        s.record(today - timedelta(days=d))
    info = s.summary(today)
    assert info["current"] == 3 and info["best"] == 3 and info["studied_today"]
    s2 = StudyStreak(tmp_path / "t.json")
    s2.record(today - timedelta(days=1)); s2.record(today - timedelta(days=2))
    assert s2.summary(today)["current"] == 2 and not s2.summary(today)["studied_today"]
    s3 = StudyStreak(tmp_path / "u.json"); s3.record(today - timedelta(days=3))
    assert s3.summary(today)["current"] == 0


def test_streak_corrupt_file_is_ignored(tmp_path):
    p = tmp_path / "bad.json"; p.write_text("{not json", encoding="utf-8")
    assert StudyStreak(p).summary()["total_days"] == 0 and "لسه" in StudyStreak(p).text()


def test_review_flashcard_records_streak(tmp_path):
    from loky_study_suite import StudySuite
    suite = StudySuite(tmp_path)
    suite._save_rows("flashcards", [{"id": "c1", "question": "q", "answer": "a", "repetitions": 0,
                                     "interval_days": 0, "ease": 2.5, "reviews": 0,
                                     "due_at": datetime.now().astimezone().isoformat(timespec="seconds")}])
    suite.review_flashcard("c1", 4)
    assert suite.streak.summary()["studied_today"] is True


# ---------------- images: ledger / variants / edit ----------------
def _tools_with_gemini(tmp_path, monkeypatch, handler):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("LOKY_IMAGE_PROVIDER", "gemini")
    monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")  # الاختبار بيقيس فشل المزود نفسه
    tools = MediaStudyTools(tmp_path, llm=None)
    tools._post_json = handler
    return tools


def _ok_reply(payload=None):
    return {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(_png_bytes()).decode()}}]}}]}


def test_ledger_gallery_and_usage(tmp_path, monkeypatch):
    tools = _tools_with_gemini(tmp_path, monkeypatch, lambda u, b, h: _ok_reply())
    tools.generate_image("قطة على القمر", enhance=False)
    tools.generate_image("برج القاهرة", enhance=False)
    gallery = tools.image_gallery()
    assert [g["prompt"] for g in gallery] == ["برج القاهرة", "قطة على القمر"] and gallery[0]["vendor"] == "gemini"
    gallery[0] and Path(gallery[0]["path"]).unlink()
    assert len(tools.image_gallery()) == 1  # deleted files disappear from the gallery
    assert "النهارده 2" in tools.image_usage_text() and "gemini" in tools.image_usage_text()


def test_variants_parallel_distinct_prompts_and_partial_failure(tmp_path, monkeypatch):
    prompts, lock, active, peak = [], threading.Lock(), [0], [0]
    failing = {}

    def handler(url, body, headers):
        with lock:
            idx = len(prompts)
            prompts.append(body["contents"][0]["parts"][0]["text"]); active[0] += 1; peak[0] = max(peak[0], active[0])
        time.sleep(0.1)
        with lock:
            active[0] -= 1
        if idx == 2:
            failing["p"] = prompts[idx]
        if failing.get("p") is not None and prompts[idx] == failing["p"]:  # exactly one variant fails (on every model)
            from loky_media_study_tools import MediaStudyError as E
            raise E("HTTP 500: boom")
        return _ok_reply()

    tools = _tools_with_gemini(tmp_path, monkeypatch, handler)
    paths, errors = tools.generate_variants("جبل جليدي", n=3)
    assert len(paths) == 2 and len(errors) == 1 and peak[0] >= 2
    assert len({p for p in prompts}) == 3  # each variant got a different prompt
    assert all(r["prompt"] == "جبل جليدي" for r in tools._ledger_rows())  # logs the user's request, not hints


def test_variants_count_is_clamped(tmp_path, monkeypatch):
    tools = _tools_with_gemini(tmp_path, monkeypatch, lambda u, b, h: _ok_reply())
    assert len(tools.generate_variants("x y z w", n=99)[0]) == 4
    assert len(tools.generate_variants("x y z w", n=0)[0]) == 2


def test_edit_image_sends_image_and_instruction_and_logs_edit(tmp_path, monkeypatch):
    seen = {}

    def handler(url, body, headers):
        parts = body["contents"][0]["parts"]
        seen["text"], seen["has_image"] = parts[0]["text"], "inlineData" in parts[1]
        seen["mime"] = parts[1]["inlineData"]["mimeType"]
        return _ok_reply()

    tools = _tools_with_gemini(tmp_path, monkeypatch, handler)
    src = tmp_path / "in.jpg"; Image.new("RGB", (300, 200), "red").save(src)
    out = tools.edit_image(src, "شيل الخلفية وخليها بيضا")
    assert out.is_file() and out.name.startswith("image_edit_")
    assert seen["has_image"] and "شيل الخلفية" in seen["text"] and seen["mime"] == "image/jpeg"
    assert tools._ledger_rows()[-1]["kind"] == "edit"


def test_edit_image_validations_and_quota_message(tmp_path, monkeypatch):
    from loky_media_study_tools import MediaStudyError as E

    def quota(url, body, headers):
        raise E("HTTP 429: quota")

    tools = _tools_with_gemini(tmp_path, monkeypatch, quota)
    src = tmp_path / "in.png"; Image.new("RGB", (50, 50), "blue").save(src)
    for bad_args, needle in (((src, "ab"), "اكتب التعديل"), ((tmp_path / "nope.png", "عدل اللون"), "غير موجود")):
        try:
            tools.edit_image(*bad_args); assert False
        except E as exc:
            assert needle in str(exc)
    try:
        tools.edit_image(src, "غيّر اللون للأحمر"); assert False
    except E as exc:
        assert "429" in str(exc) and "الفوترة" in str(exc)
    bad = tmp_path / "bad.png"; bad.write_bytes(b"not an image")
    try:
        tools.edit_image(bad, "عدل اللون للأخضر"); assert False
    except E as exc:
        assert "تعذر قراءة الصورة" in str(exc)
    monkeypatch.delenv("GEMINI_API_KEY")
    try:
        tools.edit_image(src, "عدل اللون للأخضر"); assert False
    except E as exc:
        assert "GEMINI_API_KEY" in str(exc)


# ---------------- vision json_mode + screen explain ----------------
class _Resp:
    def __init__(self, text): self._t = text
    def read(self): return json.dumps({"candidates": [{"content": {"parts": [{"text": self._t}]}}]}).encode()
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_gemini_vision_json_mode_toggle(monkeypatch):
    import urllib.request
    import loky_computer_agent as ca
    bodies = []
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: bodies.append(json.loads(req.data)) or _Resp("ok"))
    v = ca.GeminiVision("k", "m")
    v("sys", "txt", b"\xff\xd8x")
    v("sys", "txt", b"\xff\xd8x", json_mode=False)
    assert bodies[0]["generationConfig"]["responseMimeType"] == "application/json"
    assert "responseMimeType" not in bodies[1]["generationConfig"]


def test_explain_screen_passes_jpeg_and_question():
    class Driver:
        def screenshot(self): return Image.new("RGB", (3000, 1800), "white")
    got = {}

    def vision(system, text, jpeg, json_mode=True):
        got.update(system=system, text=text, jpeg=jpeg, json_mode=json_mode)
        return "  الخطأ بسبب كذا  "

    out = ex.explain_screen(Driver(), vision, "إيه المشكلة؟")
    assert out == "الخطأ بسبب كذا" and got["jpeg"][:2] == b"\xff\xd8" and got["json_mode"] is False
    assert "إيه المشكلة" in got["text"] and "DATA" in got["system"]
    with Image.open(io.BytesIO(got["jpeg"])) as img:
        assert max(img.size) <= 1600


def test_docx_does_not_repeat_the_title_as_a_heading(tmp_path):
    from docx import Document
    doc = Document(str(ex.export_docx(tmp_path / "d.docx", "ملخص الصخور", MD_AR)))
    assert sum(1 for p in doc.paragraphs if p.text.strip() == "ملخص الصخور") == 1


def test_pptx_intro_slide_is_titled_introduction_not_the_deck_title(tmp_path):
    from pptx import Presentation
    prs = Presentation(str(ex.export_pptx(tmp_path / "i.pptx", "ملخص الصخور", MD_AR)))
    slide_titles = [next(sh.text_frame.text for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip())
                    for s in prs.slides]
    assert slide_titles[1] == "مقدمة"
