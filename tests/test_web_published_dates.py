# -*- coding: utf-8 -*-
"""اختبارات استخراج تاريخ النشر وفصله عن زمن الجلب — نظام #7."""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import lok_web as lw  # noqa: E402 — التوجيه يعرض وحدة التنفيذ نفسها
from loky_deep_research import DeepResearchEngine  # noqa: E402


def test_iso_published_handles_epoch_iso_and_rfc822():
    assert lw._iso_published(1743465600) == "2025-04-01"
    assert lw._iso_published("1743465600000") == "2025-04-01"  # ميلي ثانية
    assert lw._iso_published("2025-04-01T10:00:00Z") == "2025-04-01"
    assert lw._iso_published("Tue, 01 Apr 2025 10:00:00 GMT") == "2025-04-01"
    assert lw._iso_published("") == ""
    assert lw._iso_published("بلا تاريخ") == ""  # لا تخمين من نص حر
    assert lw._iso_published(None) == ""


def test_news_parser_extracts_pubdate_separately(monkeypatch):
    rss = """<rss><channel>
      <item><title>خبر</title><link>https://news.example.com/a</link>
        <pubDate>Tue, 01 Apr 2025 10:00:00 GMT</pubDate><source>مصدر</source></item>
    </channel></rss>"""
    monkeypatch.setattr(lw, "_xml", lambda url, **kw: ET.fromstring(rss))
    rows = lw._p_news("أحدث الأخبار", 5)
    assert rows and rows[0]["published_at"] == "2025-04-01"
    assert rows[0]["source"] == "news"


def test_arxiv_stackoverflow_github_hackernews_publish_dates(monkeypatch):
    atom = """<feed xmlns="http://www.w3.org/2005/Atom">
      <entry><id>https://arxiv.org/abs/1</id><title>ورقة</title>
        <summary>ملخص</summary><published>2025-04-01T10:00:00Z</published></entry>
    </feed>"""
    monkeypatch.setattr(lw, "_xml", lambda url, **kw: ET.fromstring(atom))
    rows = lw._p_arxiv("transformers", 5)
    assert rows[0]["published_at"] == "2025-04-01"

    monkeypatch.setattr(lw, "_json", lambda url, **kw: {"items": [{
        "title": "سؤال", "link": "https://stackoverflow.com/q/1",
        "answer_count": 2, "score": 5, "is_answered": True, "creation_date": 1743465600}]})
    rows = lw._p_stackoverflow("pytest fixture", 5)
    assert rows[0]["published_at"] == "2025-04-01"

    monkeypatch.setattr(lw, "_json", lambda url, **kw: {"items": [{
        "full_name": "o/r", "html_url": "https://github.com/o/r",
        "stargazers_count": 1, "language": "Python", "description": "d",
        "pushed_at": "2025-04-01T10:00:00Z"}]})
    rows = lw._p_github("luna", 5)
    assert rows[0]["published_at"] == "2025-04-01"

    monkeypatch.setattr(lw, "_json", lambda url, **kw: {"hits": [{
        "title": "قصة", "objectID": "1", "points": 3, "num_comments": 4,
        "created_at": "2025-04-01T10:00:00Z"}]})
    rows = lw._p_hackernews("veio", 5)
    assert rows[0]["published_at"] == "2025-04-01"


def test_tavily_publish_date_extracted(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    payload = '{"results": [{"title": "نتيجة", "url": "https://t.example.com/1", "content": "نص", "published_date": "2025-04-01"}]}'
    monkeypatch.setattr(lw, "http_get", lambda url, **kw: (200, {"Content-Type": "application/json"}, payload.encode(), url))
    monkeypatch.setattr(lw, "_decode", lambda raw, content_type="": raw.decode("utf-8"))
    rows = lw._p_tavily("سؤال", 5)
    assert rows[0]["published_at"] == "2025-04-01"


def test_recency_uses_extracted_publish_date_not_fetch_time():
    engine = DeepResearchEngine(web=object())
    evidence = [{"title": "تقرير قديم", "url": "https://example.com/a",
                 "published_at": "2020-01-01T00:00:00Z", "fetched": True}]
    result = engine.check_recency("أحدث أسعار الذهب اليوم", evidence)
    assert result["recency_sensitive"] is True
    assert result["stale"], "تاريخ النشر المستخرج يجب أن يُصنّف المصدر قديمًا"
    assert result["stale"][0]["months"] > 24


def test_index_entry_keeps_publish_date_separate_from_fetch():
    entry = DeepResearchEngine._index_entry(
        "https://example.com/a",
        {"title": "t", "domain": "example.com", "published_at": "2020-01-01", "fetched": True},
        cited=True)
    assert entry["published_at"] == "2020-01-01"
    assert entry["fetched"] is True
    assert "fetched_at" not in entry and "last_seen" not in entry
