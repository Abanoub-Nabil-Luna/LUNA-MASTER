"""Tests for: inline PDF images, image cache, image status, error log, daily backup."""
import json
import sys
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

from loky_media_study_tools import MediaStudyTools, create_pdf
from loky_safety_net import daily_backup, install_excepthook, read_error_log, sanitize_log_text, write_error


def _png(path, color="teal"):
    Image.new("RGB", (400, 300), color).save(path)
    return path


def _fake_tools(tmp_path, counter):
    tools = MediaStudyTools(tmp_path, llm=None)

    def fake(prompt, provider=None, enhance=True, aspect=None, use_cache=False):
        counter.append(prompt)
        return _png(tmp_path / f"fake_{len(counter)}.png")

    tools.generate_image = fake
    return tools


def test_section_images_land_between_sections(tmp_path):
    img = _png(tmp_path / "a.png")
    pdf = create_pdf(tmp_path, "t", [("one", "first paragraph"), ("two", "second paragraph")],
                     section_images={0: [img]})
    reader = PdfReader(str(pdf))
    assert sum(len(p.images) for p in reader.pages) == 1


def test_content_pdf_interleaves_generated_images(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    calls = []
    tools = _fake_tools(tmp_path, calls)
    text = "\n\n".join(f"paragraph number {i} " + "word " * 30 for i in range(6))
    pdf = tools.create_content_pdf("topic", text, auto_images=3)
    reader = PdfReader(str(pdf))
    assert sum(len(p.images) for p in reader.pages) == 3
    assert len(calls) == 3


def test_image_cache_avoids_second_paid_call(tmp_path, monkeypatch):
    import base64
    import io
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("LOKY_IMAGE_PROVIDER", "gemini")
    buf = io.BytesIO()
    Image.effect_noise((128, 128), 90).convert("RGB").save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode()
    tools = MediaStudyTools(tmp_path, llm=None)
    calls = []

    def post(url, body, headers):
        calls.append(1)
        return {"candidates": [{"content": {"parts": [{"inlineData": {"data": encoded}}]}}]}

    tools._post_json = post
    first = tools.generate_image("a red cube on a table", enhance=False, use_cache=True)
    second = tools.generate_image("a red cube on a table", enhance=False, use_cache=True)
    assert len(calls) == 1 and first != second and second.is_file()
    third = tools.generate_image("a red cube on a table", enhance=False, use_cache=False)
    assert len(calls) == 2 and third.is_file()


def test_image_status_reports_last_failure(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("LOKY_IMAGE_PROVIDER", "gemini")
    monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    tools = MediaStudyTools(tmp_path, llm=None)

    def post(url, body, headers):
        from loky_media_study_tools import MediaStudyError
        raise MediaStudyError("HTTP 429: quota")

    tools._post_json = post
    try:
        tools.generate_image("anything goes", enhance=False)
    except Exception:
        pass
    text = tools.image_status_text()
    assert "فشلت" in text and "429" in text


def test_error_log_written_and_readable(tmp_path):
    try:
        1 / 0
    except ZeroDivisionError:
        write_error(tmp_path / "logs", "unit", *sys.exc_info())
    assert "ZeroDivisionError" in read_error_log(tmp_path / "logs")


def test_excepthook_installs_and_logs(tmp_path):
    old = sys.excepthook
    try:
        install_excepthook(tmp_path / "logs")
        try:
            raise ValueError("boom")
        except ValueError:
            sys.excepthook(*sys.exc_info())
    finally:
        sys.excepthook = old
    assert "boom" in read_error_log(tmp_path / "logs")


def test_daily_backup_copies_once_and_keeps_last_days(tmp_path):
    (tmp_path / "chat_history.json").write_text(json.dumps([{"a": 1}]), encoding="utf-8")
    (tmp_path / "study_data").mkdir()
    (tmp_path / "study_data" / "flashcards.json").write_text("[]", encoding="utf-8")
    first = daily_backup(tmp_path)
    assert first and (first / "chat_history.json").is_file() and (first / "study_data" / "flashcards.json").is_file()
    assert daily_backup(tmp_path) is None  # already done today
    for day in range(20250101, 20250115):  # 14 old backups
        (tmp_path / "backups" / str(day)).mkdir()
    (tmp_path / "backups" / first.name).rename(tmp_path / "backups" / "29990101")
    daily_backup(tmp_path, keep_days=5)
    left = sorted(p.name for p in (tmp_path / "backups").iterdir())
    assert len(left) <= 6


# ---------------- PDF Markdown structure ----------------
def test_parse_blocks_headings_tables_code_and_bullets():
    from loky_media_study_tools import _parse_blocks
    blocks = _parse_blocks("# Title\n## Sub\n- item\n| a | b |\n|---|---|\n| 1 | 2 |\n---\n```\ncode line\n```\nplain")
    kinds = [k for k, _ in blocks]
    assert kinds == ["h1", "h2", "p", "table", "hr", "code", "p"]
    assert blocks[2][1] == "• item"
    assert blocks[3][1] == [["a", "b"], ["1", "2"]]  # separator row removed


def test_negative_number_is_not_turned_into_bullet():
    from loky_media_study_tools import _parse_blocks
    assert _parse_blocks("-5 degrees")[0] == ("p", "-5 degrees")


def test_clean_reply_keep_structure_keeps_headings_and_fences():
    from loky_media_study_tools import clean_reply_for_pdf
    out = clean_reply_for_pdf("## Head\n**bold** and `inline`\n```\nx=1\n```", keep_structure=True)
    assert "## Head" in out and "```" in out and "**" not in out and "`inline`" not in out


def test_pdf_with_table_and_code_builds_and_contains_text(tmp_path):
    from loky_media_study_tools import create_pdf
    pdf = create_pdf(tmp_path, "t", [("", "# Big\n| A | B |\n|--|--|\n| one | two |\n```\nprint(1)\n```")])
    text = " ".join(p.extract_text() or "" for p in PdfReader(str(pdf)).pages)
    assert "Big" in text and "one" in text and "print(1)" in text


def test_generated_images_are_made_in_parallel_and_ordered(tmp_path, monkeypatch):
    import threading
    import time
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    tools = MediaStudyTools(tmp_path, llm=None)
    active, peak, lock = [0], [0], threading.Lock()

    def fake(prompt, provider=None, enhance=True, aspect=None, use_cache=False):
        with lock:
            active[0] += 1; peak[0] = max(peak[0], active[0])
        time.sleep(0.15)
        with lock:
            active[0] -= 1
        return _png(tmp_path / f"p_{abs(hash(prompt)) % 10**8}.png")

    tools.generate_image = fake
    text = "\n\n".join("para " + "word " * 40 for _ in range(6))
    started = time.time()
    pdf = tools.create_content_pdf("t", text, auto_images=3)
    assert peak[0] >= 2 and time.time() - started < 0.15 * 3 + 1
    assert sum(len(p.images) for p in PdfReader(str(pdf)).pages) == 3


# ---------------- SM-2 improvements ----------------
def _suite_with_card(tmp_path):
    from datetime import datetime
    from loky_study_suite import StudySuite
    suite = StudySuite(tmp_path)
    suite._save_rows("flashcards", [{"id": "c1", "question": "q", "answer": "a", "repetitions": 0,
                                     "interval_days": 0, "ease": 2.5, "reviews": 0,
                                     "due_at": datetime.now().astimezone().isoformat(timespec="seconds")}])
    return suite


def test_failed_card_returns_in_ten_minutes_and_counts_lapse(tmp_path):
    from datetime import datetime, timedelta
    from loky_study_suite import _parse_dt
    suite = _suite_with_card(tmp_path)
    suite.review_flashcard("c1", 4); suite.review_flashcard("c1", 4)
    card = suite.review_flashcard("c1", 1)
    gap = _parse_dt(card["due_at"]) - datetime.now().astimezone()
    assert card["lapses"] == 1 and card["scheduler"] == "fsrs" and card["fsrs"]["state"] == 3
    assert timedelta(minutes=8) < gap < timedelta(minutes=12)


def test_card_becomes_leech_after_many_lapses(tmp_path):
    suite = _suite_with_card(tmp_path)
    for _ in range(8):
        card = suite.review_flashcard("c1", 0)
    assert card["leech"] is True and card["lapses"] == 8


def test_interval_growth(tmp_path):
    suite = _suite_with_card(tmp_path)
    for _ in range(10):
        card = suite.review_flashcard("c1", 5)
    assert card["interval_days"] >= 1 and card["fsrs"]["stability"] > 8


def test_due_cards_sorted_most_overdue_first(tmp_path):
    from datetime import datetime, timedelta
    from loky_study_suite import StudySuite
    suite = StudySuite(tmp_path)
    now = datetime.now().astimezone()
    rows = [{"id": n, "question": n, "answer": n, "due_at": (now - timedelta(days=d)).isoformat(timespec="seconds")}
            for n, d in (("recent", 1), ("oldest", 9), ("middle", 4))]
    suite._save_rows("flashcards", rows)
    assert [c["id"] for c in suite.list_flashcards(due_only=True)] == ["oldest", "middle", "recent"]


def test_error_log_redacts_credentials_tokens_and_url_userinfo(tmp_path):
    secrets = [
        "api_super_secret_value",
        "bearer_super_secret_value",
        "password_super_secret_value",
        "query_super_secret_value",
        "url_user_super",
        "url_pass_super",
        "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890",
        "where-secret",
    ]
    message = (
        f"api_key={secrets[0]} "
        f"Authorization: Bearer {secrets[1]} "
        f"password='{secrets[2]}' "
        f"https://service.invalid/callback?access_token={secrets[3]} "
        f"https://{secrets[4]}:{secrets[5]}@service.invalid/private "
        f"token={secrets[6]}"
    )
    try:
        raise RuntimeError(message)
    except RuntimeError as exc:
        write_error(tmp_path / "logs", "worker Authorization: Bearer where-secret", RuntimeError, exc, None)

    saved = (tmp_path / "logs" / "loky_errors.log").read_text(encoding="utf-8")
    for secret in secrets:
        assert secret not in saved
    assert "api_key=[redacted]" in saved
    assert "password=[redacted]" in saved
    assert "access_token=[redacted]" in saved
    assert "Authorization: [redacted]" in saved
    assert "https://[redacted]@service.invalid/private" in saved


def test_historical_error_log_is_sanitized_when_displayed(tmp_path):
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    raw_secret = "HISTORICAL_API_SECRET_SHOULD_NOT_BE_SHOWN"
    (log_dir / "loky_errors.log").write_text(
        f"RuntimeError: API_KEY={raw_secret}\n",
        encoding="utf-8",
    )

    displayed = read_error_log(log_dir)
    assert raw_secret not in displayed
    assert "API_KEY=[redacted]" in displayed


def test_log_sanitizer_redacts_private_keys_and_caps_entries():
    private_key = (
        "-----BEGIN PRIVATE KEY-----\\n"
        "PRIVATE_KEY_MATERIAL_SHOULD_NEVER_BE_LOGGED\\n"
        "-----END PRIVATE KEY-----"
    )
    clean = sanitize_log_text(private_key)
    assert "PRIVATE_KEY_MATERIAL_SHOULD_NEVER_BE_LOGGED" not in clean
    assert "[redacted private key]" in clean

    capped = sanitize_log_text("x" * 200, max_chars=40)
    assert len(capped) <= 40
    assert "[log entry truncated]" in capped
