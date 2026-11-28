from pathlib import Path

from loky_document_tools import export_docx, export_pptx, export_xlsx, make_markdown_table, parse_markdown_table


def test_export_last_reply_to_word_and_read_back(tmp_path):
    from docx import Document
    path = export_docx(tmp_path, "الملخص", "## العنوان\n- نقطة أولى\nنقطة ثانية")
    doc = Document(path)
    text = " ".join(p.text for p in doc.paragraphs)
    assert "العنوان" in text and "نقطة أولى" in text


def test_export_last_reply_to_powerpoint_and_read_back(tmp_path):
    from pptx import Presentation
    path = export_pptx(tmp_path, "الملخص", "## مقدمة\nالفكرة الأولى\n## النتائج\nالنتيجة النهائية")
    deck = Presentation(path)
    assert len(deck.slides) == 2
    text = " ".join(shape.text for slide in deck.slides for shape in slide.shapes if shape.has_text_frame)
    assert "مقدمة" in text and "النتائج" in text


def test_export_markdown_table_to_excel_and_read_back(tmp_path):
    from openpyxl import load_workbook
    content = "| المادة | الدرجة |\n| --- | --- |\n| رياضيات | 90 |\n| علوم | 95 |"
    assert parse_markdown_table(content)[1] == ["رياضيات", "90"]
    assert "| المادة | الدرجة |" in make_markdown_table(content)
    path = export_xlsx(tmp_path, "درجات", content)
    book = load_workbook(path, data_only=True)
    rows = list(book.active.values)
    book.close()
    assert rows[0] == ("المادة", "الدرجة")
    assert rows[1] == ("رياضيات", "90")


def test_prose_can_be_converted_to_a_chat_table():
    table = make_markdown_table('## الدرجات\nرياضيات: 90\nعلوم: 95')
    assert '| الجزء | المحتوى |' in table
    assert 'رياضيات: 90' in table and 'علوم: 95' in table


def test_chat_ui_renders_saved_image_tokens_inline():
    from lok_ui_kit import inline_markdown
    html = inline_markdown('قبل الصورة\n[[LOKY_IMAGE|file:///tmp/loky-image.png]]\nبعد الصورة')
    assert '<img src="file:///tmp/loky-image.png"' in html
    assert 'قبل الصورة' in html and 'بعد الصورة' in html
