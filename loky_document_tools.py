"""Local exports for arbitrary LOKY chat replies (DOCX, PPTX, XLSX)."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any


def _clean_lines(content: str) -> list[str]:
    text = str(content or "").strip()
    text = re.sub(r"\[\[LOKY_LINK\|([^|\]]+)\|[^\]]+\]\]", r"\1", text)
    text = re.sub(r"\[\[LOKY_IMAGE\|[^\]]+\]\]", "[صورة مرفقة في المحادثة]", text)
    return [line.strip() for line in text.splitlines() if line.strip()]


def _title_slug(title: str) -> str:
    value = re.sub(r"[^\w\-]+", "_", str(title or "LOKY_Reply"), flags=re.UNICODE).strip("_")
    return (value or "LOKY_Reply")[:60]


def parse_markdown_table(content: str) -> list[list[str]]:
    """Extract the first Markdown pipe table; return [] if none is present."""
    for line_index, line in enumerate(str(content or "").splitlines()):
        if "|" not in line:
            continue
        candidate = str(content or "").splitlines()[line_index:line_index + 40]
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
        if len(rows) >= 2 and len(rows[0]) >= 2:
            width = max(len(row) for row in rows)
            return [row + [""] * (width - len(row)) for row in rows]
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


def export_docx(project_dir: str | Path, title: str, content: str) -> Path:
    try:
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Inches, Pt
    except ImportError as exc:
        raise RuntimeError("تصدير Word يحتاج python-docx.") from exc
    root = Path(project_dir).resolve() / "generated_media"
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"{_title_slug(title)}_{datetime.now():%Y%m%d_%H%M%S}.docx"
    doc = Document()
    doc.add_heading(str(title or "مستند LOKY")[:150], 0)
    for line in _clean_lines(content):
        heading = re.match(r"^(#{1,6})\s*(.+)$", line)
        if heading:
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
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.dml.color import RGBColor
    except ImportError as exc:
        raise RuntimeError("تصدير PowerPoint يحتاج python-pptx.") from exc
    root = Path(project_dir).resolve() / "generated_media"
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
    for index, (heading, body_lines) in enumerate(sections[:20]):
        slide = prs.slides.add_slide(blank)
        title_box = slide.shapes.add_textbox(Inches(.6), Inches(.35), Inches(12.1), Inches(.85))
        title_p = title_box.text_frame.paragraphs[0]
        title_p.text = heading[:120]
        title_p.font.size = Pt(28)
        title_p.font.bold = True
        title_p.font.color.rgb = RGBColor(29, 74, 112)
        body = slide.shapes.add_textbox(Inches(.8), Inches(1.55), Inches(11.7), Inches(5.35)).text_frame
        body.word_wrap = True
        for j, line in enumerate(body_lines[:12]):
            paragraph = body.paragraphs[0] if j == 0 else body.add_paragraph()
            paragraph.text = re.sub(r"^[-*•]\s*", "• ", line)[:500]
            paragraph.font.size = Pt(20 if len(line) < 130 else 16)
            paragraph.space_after = Pt(12)
    prs.core_properties.title = str(title)[:200]
    prs.core_properties.author = "LOKY"
    prs.save(target)
    if not target.is_file() or target.stat().st_size < 1000:
        raise RuntimeError("لم يتم إنشاء عرض PowerPoint صالح.")
    return target


def export_xlsx(project_dir: str | Path, title: str, content: str) -> Path:
    try:
        from openpyxl import Workbook, load_workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
    except ImportError as exc:
        raise RuntimeError("تصدير Excel يحتاج openpyxl.") from exc
    root = Path(project_dir).resolve() / "generated_media"
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"{_title_slug(title)}_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    rows = _table_from_text(content)
    wb = Workbook()
    ws = wb.active
    ws.title = "النتيجة"
    for row in rows:
        ws.append([str(cell)[:30000] for cell in row])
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
    wb.save(target)
    check = load_workbook(target, read_only=True)
    if check.active.max_row < 1:
        raise RuntimeError("ملف Excel الناتج فارغ.")
    check.close()
    return target


def make_markdown_table(content: str) -> str:
    rows = _table_from_text(content)
    header = rows[0]
    def row_text(items: list[str]) -> str:
        return "| " + " | ".join(str(x).replace("|", "\\|").replace("\n", " ") for x in items) + " |"
    return "\n".join([row_text(header), row_text(["---"] * len(header))] + [row_text(row) for row in rows[1:]])
