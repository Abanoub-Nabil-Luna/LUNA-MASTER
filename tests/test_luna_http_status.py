"""اختبارات luna_http_status — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_http_status import (
    arabic,
    backoff_hint,
    category,
    codes_in_category,
    describe,
    from_reason,
    is_client_error,
    is_redirect,
    is_server_error,
    is_success,
    should_retry,
    text,
)


def test_text_known():
    assert text(200) == "OK"
    assert text(404) == "Not Found"
    assert text(418) == "I'm a teapot"


def test_text_unknown():
    assert text(999) == ""


def test_arabic():
    assert arabic(200) == "نجاح"
    assert arabic(404) == "غير موجود"
    assert arabic(999) == ""


def test_category():
    assert category(100) == "informational"
    assert category(204) == "success"
    assert category(301) == "redirect"
    assert category(404) == "client_error"
    assert category(503) == "server_error"


def test_category_invalid():
    try:
        category(999)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_predicates():
    assert is_success(201) is True
    assert is_success(404) is False
    assert is_client_error(403) is True
    assert is_server_error(500) is True
    assert is_redirect(302) is True


def test_should_retry():
    assert should_retry(503) is True
    assert should_retry(429) is True
    assert should_retry(408) is True
    assert should_retry(501) is False
    assert should_retry(404) is False


def test_backoff_hint():
    assert backoff_hint(429) == 60
    assert backoff_hint(503) == 30
    assert backoff_hint(500) == 5
    assert backoff_hint(200) == 0


def test_from_reason():
    assert from_reason("Not Found") == 404
    assert from_reason("ok") == 200
    assert from_reason("Nonsense") is None


def test_describe():
    out = describe(404)
    assert out == "404 Not Found — غير موجود"


def test_codes_in_category():
    client = codes_in_category("client_error")
    assert 404 in client and 403 in client
    assert 200 not in client


def test_codes_in_category_invalid():
    try:
        codes_in_category("galactic")
        assert False, "expected ValueError"
    except ValueError:
        pass
