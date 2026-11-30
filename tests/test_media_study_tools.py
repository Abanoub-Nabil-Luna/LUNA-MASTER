from pathlib import Path

from pypdf import PdfReader
from PIL import Image

from loky_media_study_tools import (
    MediaStudyError, MediaStudyTools, create_pdf, parse_mcq_answers, clean_reply_for_pdf,
)
from loky_study_suite import StudySuite


def test_parse_mcq_answers_arabic_and_latin():
    assert parse_mcq_answers("1-أ، 2-ب، 3-ج، 4-د") == [0, 1, 2, 3]
    assert parse_mcq_answers("A, B, C, D") == [0, 1, 2, 3]
    assert parse_mcq_answers("1 2 3 4") == [0, 1, 2, 3]


def test_pdf_created_with_local_image(tmp_path):
    image_path = tmp_path / "diagram.png"
    Image.new("RGB", (320, 180), "white").save(image_path)
    pdf_path = create_pdf(tmp_path, "LOKY test report",
                          [("Overview", "This is a generated document."),
                           ("Notes", "Image included below.")],
                          images=[image_path])
    assert pdf_path.is_file() and pdf_path.stat().st_size > 1000
    reader = PdfReader(str(pdf_path))
    assert len(reader.pages) >= 1
    extracted = " ".join(page.extract_text() or "" for page in reader.pages)
    assert "generated document" in extracted.lower()


def test_create_exam_and_answer_key_pdf(tmp_path):
    suite = StudySuite(tmp_path)
    body = ("Photosynthesis is the process by which green plants convert light energy into chemical energy. "
            "Chlorophyll absorbs light, while carbon dioxide and water are used to produce glucose and oxygen.\n\n"
            "The mitochondrion is an organelle that releases usable energy through cellular respiration. "
            "The nucleus stores genetic information and controls many cell activities.")
    source = suite.import_source("Biology", body)
    quiz = suite.generate_quiz(source["id"], count=3)
    tools = MediaStudyTools(tmp_path)
    exam, key = tools.create_exam_pdfs("Biology", quiz)
    assert exam.is_file() and key.is_file()
    assert PdfReader(str(exam)).pages
    assert PdfReader(str(key)).pages


def test_transcript_fallback_summary():
    tools = MediaStudyTools(Path.cwd(), llm=None)
    output = tools.summarize_transcript(
        "The first part explains the main idea of a scientific process. "
        "The second part describes the steps and gives an example of how the process works.",
        "lecture")
    assert "scientific process" in output


def test_missing_image_provider_is_reported(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    tools = MediaStudyTools(tmp_path)
    try:
        tools.generate_image("A simple educational diagram")
    except MediaStudyError as exc:
        assert "GEMINI_API_KEY" in str(exc) or "OPENAI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected a clear API-key setup error")


def test_read_generated_pdf(tmp_path):
    pdf_path = create_pdf(tmp_path, "Source", [("Text", "A PDF source for extraction.")])
    text = MediaStudyTools.read_pdf(pdf_path)
    assert "PDF source" in text


def test_study_suite_cards_plans_and_progress(tmp_path):
    suite = StudySuite(tmp_path)
    source = suite.import_source(
        "Physics",
        "Newton's first law states that an object remains at rest or in uniform motion unless acted on by a net external force. "
        "Mass is a measure of inertia and acceleration is the rate of change of velocity.\n\n"
        "Newton's second law relates force, mass, and acceleration using F equals m times a.",
    )
    cards = suite.generate_flashcards(source["id"], count=3)
    assert cards
    assert suite.list_flashcards(due_only=True)
    reviewed = suite.review_flashcard(cards[0]["id"], 4)
    assert reviewed["reviews"] == 1
    from datetime import date, timedelta
    exam_date = (date.today() + timedelta(days=10)).isoformat()
    plan = suite.create_study_plan("Physics", ["Newton laws", "Force calculations"], exam_date, 45)
    assert plan["schedule"]
    suite.record_study_session("Physics", 45, "Reviewed Newton's laws")
    progress = suite.progress()
    assert progress["sources"] == 1
    assert progress["flashcards"] >= 1
    assert progress["study_minutes"] == 45
    assert progress["plans"] == 1


def test_study_suite_source_grounded_question_fallback(tmp_path):
    suite = StudySuite(tmp_path)
    suite.import_source("Biology", "Chlorophyll absorbs light energy during photosynthesis in green plants.")
    result = suite.ask_sources("What does chlorophyll absorb?")
    assert "Chlorophyll" in result or "chlorophyll" in result


def test_generate_image_with_mocked_gemini_response(tmp_path, monkeypatch):
    import base64
    from io import BytesIO
    from PIL import Image

    stream = BytesIO()
    Image.effect_noise((256, 256), 100).convert("RGB").save(stream, format="PNG")
    encoded = base64.b64encode(stream.getvalue()).decode("ascii")
    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-key")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("LOKY_IMAGE_PROVIDER", "gemini")
    tools = MediaStudyTools(tmp_path)

    def fake_post(url, body, headers):
        assert "generateContent" in url
        assert body["generationConfig"]["responseModalities"] in (["TEXT", "IMAGE"], ["IMAGE"])
        return {"candidates": [{"content": {"parts": [{"inlineData": {"data": encoded}}]}}]}

    tools._post_json = fake_post
    result = tools.generate_image("Create an educational diagram of a plant cell")
    assert result.is_file()
    with Image.open(result) as img:
        assert img.size == (256, 256)


def test_clean_reply_for_pdf_keeps_plain_reply_text_and_link_labels():
    reply = ("## ملخص الدرس\n**الفكرة الأساسية** مهمة.\n"
             "راجع الصورة: [[LOKY_LINK|فتح الصورة|file:///tmp/project/generated_media/diagram.png]]")
    cleaned = clean_reply_for_pdf(reply)
    assert "ملخص الدرس" in cleaned
    assert "الفكرة الأساسية مهمة" in cleaned
    assert "فتح الصورة" in cleaned
    assert "LOKY_LINK" not in cleaned
    assert "file:///" not in cleaned


def test_read_pdf_falls_back_to_local_ocr_when_no_text(tmp_path, monkeypatch):
    from pypdf import PdfWriter
    from lok_capabilities import DocumentReader

    path = tmp_path / "scanned.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    with path.open("wb") as stream:
        writer.write(stream)
    monkeypatch.setattr(DocumentReader, "read", classmethod(lambda cls, file_path, ocr_enabled=True: "OCR extracted lecture text."))
    assert "OCR extracted lecture text" in MediaStudyTools.read_pdf(path)
