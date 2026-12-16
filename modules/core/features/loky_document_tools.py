"""Local exports for arbitrary LOKY chat replies (DOCX, PPTX, XLSX)."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from modules.foundation.path_safety import has_reparse_component

# تدقيق المرحلة 12: حدود معلنة بلا انحياز — لا حذف صامت.
MAX_PPTX_SECTIONS = 20
MAX_PPTX_BODY_LINES = 12
MAX_XLSX_CELL_CHARS = 30000  # أقل من حد Excel (32,767)


def _clean_lines(content: str) -> list[str]:
    text = str(content or "").strip()
    text = re.sub(r"\[\[LOKY_LINK\|([^|\]]+)\|[^\]]+\]\]", r"\1", text)
    text = re.sub(r"\[\[LOKY_IMAGE\|[^\]]+\]\]", "[صورة مرفقة في المحادثة]", text)
    return [line.strip() for line in text.splitlines() if line.strip()]


def _title_slug(title: str) -> str:
    value = re.sub(r"[^\w\-]+", "_", str(title or "LOKY_Reply"), flags=re.UNICODE).strip("_")
    return (value or "LOKY_Reply")[:60]


def _sheet_name(title: str) -> str:
    """اسم ورقة Excel صالح: ≤31 حرفًا، بلا : / \ ? * [ ]، وبلا فاصلة عليا طرفية، وبلا اسم محجوز."""
    value = re.sub(r"[:/\\?*\[\]]", " ", str(title or ""))
    value = re.sub(r"\s+", " ", value).strip().strip("'")
    if not value:
        return "النتيجة"
    value = value[:31].strip().strip("'")
    if value.casefold() == "history":
        value = "سجل النتيجة"
    return (value or "النتيجة")[:31]


def parse_markdown_table(content: str) -> list[list[str]]:
    """Extract the first Markdown pipe table; return [] if none is present."""
    all_lines = str(content or "").splitlines()
    for line_index, line in enumerate(all_lines):
        if "|" not in line:
            continue
        candidate = all_lines[line_index:line_index + 40]
        rows: list[list[str]] = []
        for row in candidate:
            if "|" not in row:
                if rows:
                    break
                continue
            cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
            if cells and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
                continue
            rows.append(cells)
        if len(rows) >= 2 and any(len(row) >= 2 for row in rows):
            width = len(rows[0])
            return [
                row[: width - 1] + [" | ".join(row[width - 1 :])]
                if len(row) > width
                else row + [""] * (width - len(row))
                for row in rows
            ]
    return []


def _table_from_text(content: str) -> list[list[str]]:
    parsed = parse_markdown_table(content)
    if parsed:
        return parsed
    rows = [["الجزء", "المحتوى"]]
    heading = "النص"
    for line in _clean_lines(content):
        clean = re.sub(r"^#{1,6}\s*", "", line)
        if re.match(r"^[-=]{3,}$", clean):
            continue
        if len(clean) <= 100 and (clean.endswith(":") or line.startswith("#")):
            heading = clean.rstrip(":")
            continue
        rows.append([heading, clean])
    return rows if len(rows) > 1 else [["النتيجة", str(content or "").strip()]]


def _ensure_local_export_target(target: Path) -> Path:
    """النظام 5: فحص حدود المسارات — رفض وجهة تصدير تمر عبر رابط رمزي أو نقطة إعادة معالجة (reparse)."""
    if has_reparse_component(target):
        raise OSError("Refusing redirected export target (symlink or reparse point).")
    return target


def export_docx(project_dir: str | Path, title: str, content: str) -> Path:
    root = Path(project_dir).resolve() / "generated_media"
    _ensure_local_export_target(root)
    try:
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Pt
    except ImportError as exc:
        raise RuntimeError("تصدير Word يحتاج python-docx.") from exc
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"{_title_slug(title)}_{datetime.now():%Y%m%d_%H%M%S}.docx"
    doc = Document()
    doc.add_heading(str(title or "مستند LOKY")[:150], 0)
    for line in _clean_lines(content):
        heading = re.match(r"^(#{1,6})\s*(.+)$", line)
        if heading:
            # Word heading levels 1-3 فقط؛ العناوين الأعمق تُرفع للمستوى 3 عمدًا.
            doc.add_heading(heading.group(2), min(3, len(heading.group(1))))
            continue
        bullet = re.match(r"^[-*•]\s+(.+)$", line)
        paragraph = doc.add_paragraph(style="List Bullet" if bullet else None)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        paragraph.paragraph_format.space_after = Pt(6)
        paragraph.add_run(bullet.group(1) if bullet else line)
    doc.core_properties.title = str(title)[:200]
    doc.core_properties.author = "LOKY"
    doc.save(target)
    if not target.is_file() or target.stat().st_size < 500:
        raise RuntimeError("لم يتم إنشاء ملف Word صالح.")
    return target


def export_pptx(project_dir: str | Path, title: str, content: str) -> Path:
    root = Path(project_dir).resolve() / "generated_media"
    _ensure_local_export_target(root)
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.dml.color import RGBColor
    except ImportError as exc:
        raise RuntimeError("تصدير PowerPoint يحتاج python-pptx.") from exc
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"{_title_slug(title)}_{datetime.now():%Y%m%d_%H%M%S}.pptx"
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    lines = _clean_lines(content)
    sections: list[tuple[str, list[str]]] = []
    current_title, current_lines = str(title or "ملخص"), []
    for line in lines:
        heading = re.match(r"^#{1,6}\s*(.+)$", line)
        if heading and current_lines:
            sections.append((current_title, current_lines))
            current_title, current_lines = heading.group(1), []
        elif heading:
            current_title = heading.group(1)
        else:
            current_lines.append(line)
    if current_lines or not sections:
        sections.append((current_title, current_lines or [str(content or "")[:500]]))
    # تدقيق المرحلة 12: لا حذف صامت — يُضاف شريط تنبيه يعلن ما اختُصر فعلًا.
    dropped_sections = max(0, len(sections) - MAX_PPTX_SECTIONS)
    dropped_lines = sum(
        max(0, len(body_lines) - MAX_PPTX_BODY_LINES)
        for _heading, body_lines in sections[:MAX_PPTX_SECTIONS]
    )
    for index, (heading, body_lines) in enumerate(sections[:MAX_PPTX_SECTIONS]):
        slide = prs.slides.add_slide(blank)
        title_box = slide.shapes.add_textbox(Inches(.6), Inches(.35), Inches(12.1), Inches(.85))
        title_p = title_box.text_frame.paragraphs[0]
        title_p.text = heading[:120]
        title_p.font.size = Pt(28)
        title_p.font.bold = True
        title_p.font.color.rgb = RGBColor(29, 74, 112)
        body = slide.shapes.add_textbox(Inches(.8), Inches(1.55), Inches(11.7), Inches(5.35)).text_frame
        body.word_wrap = True
        for j, line in enumerate(body_lines[:MAX_PPTX_BODY_LINES]):
            paragraph = body.paragraphs[0] if j == 0 else body.add_paragraph()
            paragraph.text = re.sub(r"^[-*•]\s*", "• ", line)[:500]
            paragraph.font.size = Pt(20 if len(line) < 130 else 16)
            paragraph.space_after = Pt(12)
    if dropped_sections or dropped_lines:
        slide = prs.slides.add_slide(blank)
        note = slide.shapes.add_textbox(Inches(.6), Inches(.35), Inches(12.1), Inches(.85))
        note_p = note.text_frame.paragraphs[0]
        note_p.text = "تنبيه اختصار"
        note_p.font.size = Pt(28)
        note_p.font.bold = True
        note_p.font.color.rgb = RGBColor(154, 44, 44)
        body = slide.shapes.add_textbox(Inches(.8), Inches(1.55), Inches(11.7), Inches(5.35)).text_frame
        body.word_wrap = True
        parts = []
        if dropped_sections:
            parts.append(f"تم حذف {dropped_sections} قسمًا تجاوز حد {MAX_PPTX_SECTIONS} شريحة.")
        if dropped_lines:
            parts.append(f"تم حذف {dropped_lines} سطرًا تجاوز حد {MAX_PPTX_BODY_LINES} أسطر لكل شريحة.")
        paragraph = body.paragraphs[0]
        paragraph.text = " ".join(parts)[:500]
        paragraph.font.size = Pt(20)
    prs.core_properties.title = str(title)[:200]
    prs.core_properties.author = "LOKY"
    prs.save(target)
    if not target.is_file() or target.stat().st_size < 1000:
        raise RuntimeError("لم يتم إنشاء عرض PowerPoint صالح.")
    return target


def export_xlsx(project_dir: str | Path, title: str, content: str) -> Path:
    root = Path(project_dir).resolve() / "generated_media"
    _ensure_local_export_target(root)
    try:
        from openpyxl import Workbook, load_workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
    except ImportError as exc:
        raise RuntimeError("تصدير Excel يحتاج openpyxl.") from exc
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"{_title_slug(title)}_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    rows = _table_from_text(content)
    wb = Workbook()
    ws = wb.active
    # تدقيق المرحلة 12: اسم الورقة مشتق من العنوان ومطابق لقواعد Excel بدل الاسم الثابت.
    ws.title = _sheet_name(title)
    for row in rows:
        ws.append([str(cell)[:MAX_XLSX_CELL_CHARS] for cell in row])
    # Chat content is untrusted text, not spreadsheet code. openpyxl treats
    # strings beginning with "=" as formulas; force every exported cell to text.
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"
    if ws.max_row and ws.max_column:
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="245B82")
        for row in ws.iter_rows():
            for cell in row:
                cell.alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)
        for column in range(1, ws.max_column + 1):
            values = [len(str(ws.cell(r, column).value or "")) for r in range(1, min(ws.max_row, 80) + 1)]
            ws.column_dimensions[get_column_letter(column)].width = min(60, max(14, max(values or [14]) + 2))
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    wb.properties.title = str(title)[:200]
    wb.properties.creator = "LOKY"
    wb.save(target)
    check = load_workbook(target, read_only=True)
    if check.active is None or check.active.max_row < 1:
        raise RuntimeError("ملف Excel الناتج فارغ.")
    check.close()
    return target


def make_markdown_table(content: str) -> str:
    rows = _table_from_text(content)
    header = rows[0]
    def row_text(items: list[str]) -> str:
        return "| " + " | ".join(str(x).replace("|", "\\|").replace("\n", " ") for x in items) + " |"
    return "\n".join([row_text(header), row_text(["---"] * len(header))] + [row_text(row) for row in rows[1:]])
