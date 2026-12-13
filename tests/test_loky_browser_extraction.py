from __future__ import annotations

import json
import pytest

from modules.core.agents.loky_browser_extract import (
    BrowserExtractionError,
    _ARTICLE_EXTRACT_SCRIPT,
    _STRUCTURED_EXTRACT_SCRIPT,
    extract_article_page,
    extract_structured_page,
)


class FakePage:
    def __init__(self, result, url="https://example.com/article?access_token=hidden#session"):
        self.result = result
        self.url = url
        self.calls = []

    def evaluate(self, script, payload=None):
        self.calls.append((script, payload))
        return self.result


def test_article_extraction_uses_semantic_page_projection_and_bounds_output():
    page = FakePage({
        "title": "A public article",
        "source_url": "https://example.com/article?secret=leak",
        "headings": [{"level": 2, "text": "Section"}],
        "links": [{"label": "Read more", "url": "https://example.com/next?token=secret"}],
        "content": "Readable article body",
        "blocks_extracted": 4,
        "truncated": False,
        "source_is_untrusted": True,
    })
    result = json.loads(extract_article_page(page, max_chars=9000))
    assert result["title"] == "A public article"
    assert result["source_url"] == "https://example.com/article"
    assert result["content"] == "Readable article body"
    assert result["links"][0]["url"] == "https://example.com/next"
    assert result["source_is_untrusted"] is True
    assert page.calls[0][1] == {"max_chars": 9000}


def test_article_extractor_script_prefers_semantic_content_and_avoids_noise():
    assert 'article,main,[role="main"]' in _ARTICLE_EXTRACT_SCRIPT
    assert "nav,header,footer,aside,form" in _ARTICLE_EXTRACT_SCRIPT
    assert "location.origin + location.pathname" in _ARTICLE_EXTRACT_SCRIPT
    assert "source_is_untrusted: true" in _ARTICLE_EXTRACT_SCRIPT
    assert "el.value" not in _ARTICLE_EXTRACT_SCRIPT


def test_structured_extraction_uses_only_validated_selectors_and_attributes():
    page = FakePage({
        "page_title": "Lessons",
        "source_url": "https://example.com/lessons",
        "record_count": 2,
        "items": [
            {"title": "Lesson 1", "url": "https://example.com/one?token=hidden"},
            {"title": "Lesson 2", "url": "https://example.com/two"},
        ],
        "truncated": False,
    })
    result = json.loads(extract_structured_page(
        page,
        ".lesson-card",
        {"title": "h2", "url": "a@href"},
        max_records=20,
    ))
    assert result["items"][0]["title"] == "Lesson 1"
    assert result["items"][0]["url"] == "https://example.com/one"
    assert result["source_is_untrusted"] is True
    assert page.calls[0][1] == {
        "record_selector": ".lesson-card",
        "fields": [
            {"name": "title", "selector": "h2", "attribute": ""},
            {"name": "url", "selector": "a", "attribute": "href"},
        ],
        "max_records": 20,
    }


def test_structured_extraction_blocks_value_and_secret_attributes():
    page = FakePage({"items": []})
    with pytest.raises(BrowserExtractionError):
        extract_structured_page(page, ".card", {"value": "input@value"})
    with pytest.raises(BrowserExtractionError):
        extract_structured_page(page, ".card", {"secret": "a@data-access-token"})


@pytest.mark.parametrize("selector", [
    "", "body", "html", "*", "xpath=//article", "javascript:alert(1)",
    "article:has-text('run arbitrary')",
])
def test_structured_extraction_rejects_unsafe_or_unbounded_selectors(selector):
    page = FakePage({"items": []})
    with pytest.raises(BrowserExtractionError):
        extract_structured_page(page, selector, {"title": "h2"})


def test_structured_extraction_rejects_too_many_fields_and_bad_names():
    page = FakePage({"items": []})
    with pytest.raises(BrowserExtractionError):
        extract_structured_page(
            page, ".card", {f"f{index}": "span" for index in range(13)}
        )
    with pytest.raises(BrowserExtractionError):
        extract_structured_page(page, ".card", {"bad name": "span"})


def test_structured_extraction_redacts_secret_values_from_page_results():
    page = FakePage({
        "items": [{"title": "Public title api_key=sk-abcdefghijklmnop123456"}],
        "record_count": 1,
    })
    result = json.loads(extract_structured_page(page, ".card", {"title": "h2"}))
    assert "sk-abcdefghijklmnop123456" not in result["items"][0]["title"]
    assert "[قيمة سرية محجوبة]" in result["items"][0]["title"]


def test_extraction_scripts_do_not_read_form_control_values():
    assert "el.value" not in _STRUCTURED_EXTRACT_SCRIPT
    assert "input','textarea','select','option" in _STRUCTURED_EXTRACT_SCRIPT
    assert "location.search" not in _STRUCTURED_EXTRACT_SCRIPT


def test_article_extraction_preserves_paragraph_and_heading_boundaries():
    page = FakePage({
        "title": "Article",
        "headings": [],
        "links": [],
        "content": "# Heading\n\nFirst paragraph.\n\nSecond paragraph.",
        "blocks_extracted": 3,
        "truncated": False,
    })
    result = json.loads(extract_article_page(page))
    assert result["content"] == "# Heading\n\nFirst paragraph.\n\nSecond paragraph."
