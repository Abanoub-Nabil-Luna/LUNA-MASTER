# -*- coding: utf-8 -*-
"""Safe, bounded extraction helpers for VEIO's existing Playwright browser.

Concepts adapted from Stagehand's structured extraction operation and Crawl4AI's
clean-content/Markdown result model. This module adds no browser, crawler, LLM,
network client, or arbitrary JavaScript execution surface: it evaluates fixed
read-only scripts in the currently approved Playwright page.
"""
from __future__ import annotations

import json
import re
from typing import Any, Mapping
from urllib.parse import urlsplit

from modules.foundation.secrets import TOKEN_PATTERNS

MAX_ARTICLE_CHARS = 12_000
MAX_RECORDS = 100
MAX_FIELDS = 12
MAX_SELECTOR_CHARS = 180
MAX_FIELD_CHARS = 240
MAX_JSON_CHARS = 24_000

# المصدر الوحيد لأنماط التوكينات هو foundation.secrets (حارس المعمارية).
_SECRET_VALUE = re.compile(
    "|".join(pattern.pattern for _, pattern in TOKEN_PATTERNS),
    re.IGNORECASE,
)
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(password|passwd|passcode|token|api[_-]?key|client[_-]?secret|"
    r"access[_-]?token|refresh[_-]?token|authorization|cookie|credential)"
    r"(\s*[:=]\s*)[^\s,;]+"
)
_CSS_SELECTOR = re.compile(r"^[A-Za-z0-9_\-#.*\[\]=\"'() >+~,:^$|]+$")
_FIELD_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,31}$")
_ATTRIBUTE_NAME = re.compile(r"^[A-Za-z_:][A-Za-z0-9_.:-]{0,63}$")
_BASIC_ATTRIBUTES = {
    "href", "src", "alt", "title", "datetime", "role", "id", "class",
    "aria-label", "aria-labelledby", "data-testid",
}
_SENSITIVE_ATTRIBUTE = re.compile(
    r"(?:password|passwd|passcode|token|secret|auth|credential|cookie|"
    r"api[_-]?key|access[_-]?key|session|csrf|xsrf|signature)",
    re.IGNORECASE,
)


class BrowserExtractionError(ValueError):
    """A selector, field schema, or page extraction failed safely."""


def _redact_text(
    value: Any,
    *,
    limit: int = MAX_FIELD_CHARS,
    preserve_lines: bool = False,
) -> str:
    text = str(value or "")
    if preserve_lines:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
    else:
        text = re.sub(r"\s+", " ", text).strip()
    text = _SECRET_VALUE.sub("[قيمة سرية محجوبة]", text)
    text = _SECRET_ASSIGNMENT.sub(r"\1\2[قيمة سرية محجوبة]", text)
    return text[:limit]

def _safe_page_url(raw: Any) -> str:
    try:
        parts = urlsplit(str(raw or ""))
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            return "[رابط محجوب]"
        if parts.username or parts.password:
            return "[رابط محجوب]"
        host = parts.hostname
        if parts.port:
            host = f"{host}:{parts.port}"
        return f"{parts.scheme}://{host}{parts.path or '/'}"[:500]
    except (TypeError, ValueError):
        return "[رابط غير صالح]"


def _validate_selector(value: Any, label: str) -> str:
    selector = str(value or "").strip()
    if (
        not selector
        or len(selector) > MAX_SELECTOR_CHARS
        or not _CSS_SELECTOR.fullmatch(selector)
        or selector.strip().casefold() in {"html", "body", "*", ":root"}
        or re.search(r"(?i)(?:xpath\s*=|text\s*=|javascript:|:has-text|:text\()", selector)
    ):
        raise BrowserExtractionError(
            f"محدد CSS الخاص بـ{label} فارغ أو غير صالح أو واسع أكثر من اللازم."
        )
    return selector


def _normalize_fields(fields: Any) -> list[dict[str, str]]:
    if not isinstance(fields, Mapping) or not fields:
        raise BrowserExtractionError("الحقول يجب أن تكون كائنًا يربط أسماء الحقول بمحددات CSS.")
    if len(fields) > MAX_FIELDS:
        raise BrowserExtractionError(f"الحد الأقصى لحقول الاستخراج هو {MAX_FIELDS}.")
    normalized: list[dict[str, str]] = []
    seen: set[str] = set()
    for raw_name, raw_spec in fields.items():
        name = str(raw_name or "").strip()
        if not _FIELD_NAME.fullmatch(name) or name.casefold() in seen:
            raise BrowserExtractionError("اسم الحقل غير صالح أو مكرر.")
        spec = str(raw_spec or "").strip()
        if not spec or len(spec) > MAX_SELECTOR_CHARS + 80:
            raise BrowserExtractionError(f"محدد الحقل {name} فارغ أو أطول من الحد.")
        if "@" in spec:
            selector, attribute = spec.rsplit("@", 1)
            attribute = attribute.strip().lower()
            if not _ATTRIBUTE_NAME.fullmatch(attribute):
                raise BrowserExtractionError(f"خاصية الحقل {name} غير صالحة.")
            if (
                attribute not in _BASIC_ATTRIBUTES
                and not (attribute.startswith("data-") and len(attribute) <= 48)
            ) or _SENSITIVE_ATTRIBUTE.search(attribute):
                raise BrowserExtractionError(
                    f"استخراج الخاصية {attribute} محظور لأنها قد تحتوي على بيانات حساسة."
                )
        else:
            selector, attribute = spec, ""
        selector = _validate_selector(selector or ":scope", f"الحقل {name}")
        normalized.append({"name": name, "selector": selector, "attribute": attribute})
        seen.add(name.casefold())
    return normalized


_ARTICLE_EXTRACT_SCRIPT = r"""
(config) => {
  const maxChars = Math.max(500, Math.min(12000, Number(config?.max_chars || 12000)));
  const clean = (value, max = 1200) => String(value || '').replace(/\s+/g, ' ').trim().slice(0, max);
  const visible = (el) => {
    if (!el || el.hidden || el.getAttribute('aria-hidden') === 'true') return false;
    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    return style.display !== 'none' && style.visibility !== 'hidden' &&
      Number(style.opacity || 1) > 0 && rect.width > 0 && rect.height > 0;
  };
  const skip = 'nav,header,footer,aside,form,button,script,style,noscript,'
    + '[role="navigation"],[role="menu"],[role="dialog"],[role="banner"],'
    + '[role="contentinfo"],[aria-hidden="true"],[hidden],'
    + '.sidebar,.cookie,.cookie-banner,.advert,.advertisement,.ad-container,.modal';
  const isSkipped = (el, root) => {
    let node = el;
    while (node && node !== root) {
      if (node.matches?.(skip)) return true;
      node = node.parentElement;
    }
    return false;
  };
  const candidates = Array.from(document.querySelectorAll(
    'article,main,[role="main"],[itemprop="articleBody"],.article-content,.post-content,.entry-content'
  )).filter(visible);
  let root = candidates.sort((a, b) =>
    clean(b.innerText || '', 18000).length - clean(a.innerText || '', 18000).length
  )[0] || document.body;
  if (!root || !visible(root)) root = document.body;
  const title = clean(
    root.querySelector('h1')?.innerText || document.querySelector('h1')?.innerText ||
    document.title, 220
  );
  const headings = [];
  const blocks = [];
  const seen = new Set();
  const nodes = Array.from(root.querySelectorAll('h1,h2,h3,h4,p,li,blockquote,pre'));
  for (const el of nodes.slice(0, 500)) {
    if (!visible(el) || isSkipped(el, root)) continue;
    if (el.closest('li') && el.tagName !== 'LI') continue;
    if (el.tagName === 'LI' && el.querySelector('li')) continue;
    if (el.tagName === 'PRE') {
      const code = clean(el.innerText || '', 1000);
      if (code && !seen.has(code)) {
        seen.add(code);
        blocks.push('[مقطع برمجي]\n' + code);
      }
      continue;
    }
    const text = clean(el.innerText || el.textContent || '', 1200);
    if (text.length < 2 || seen.has(text)) continue;
    seen.add(text);
    if (/^H[1-4]$/.test(el.tagName)) {
      const level = Number(el.tagName.slice(1));
      headings.push({level, text});
      blocks.push('#'.repeat(level) + ' ' + text);
    } else if (el.tagName === 'LI') {
      blocks.push('- ' + text);
    } else if (el.tagName === 'BLOCKQUOTE') {
      blocks.push('> ' + text);
    } else {
      blocks.push(text);
    }
  }
  const links = [];
  const seenLinks = new Set();
  for (const anchor of Array.from(root.querySelectorAll('a[href]')).slice(0, 120)) {
    if (!visible(anchor) || isSkipped(anchor, root)) continue;
    try {
      const u = new URL(anchor.getAttribute('href'), document.baseURI);
      if (!['http:', 'https:'].includes(u.protocol) || u.username || u.password) continue;
      const url = u.origin + u.pathname;
      const label = clean(anchor.innerText || anchor.getAttribute('aria-label') || '', 160);
      if (!label || seenLinks.has(url)) continue;
      seenLinks.add(url);
      links.push({label, url: url.slice(0, 500)});
    } catch (_) {}
    if (links.length >= 40) break;
  }
  let content = '';
  let truncated = false;
  for (const block of blocks) {
    const next = (content ? '\n\n' : '') + block;
    if (content.length + next.length > maxChars) {
      content += next.slice(0, Math.max(0, maxChars - content.length));
      truncated = true;
      break;
    }
    content += next;
  }
  return {
    title,
    source_url: location.origin + location.pathname,
    headings: headings.slice(0, 40),
    links,
    content,
    blocks_extracted: blocks.length,
    truncated,
    source_is_untrusted: true
  };
}
"""


_STRUCTURED_EXTRACT_SCRIPT = r"""
(payload) => {
  const clean = (value, max = 240) => String(value || '').replace(/\s+/g, ' ').trim().slice(0, max);
  const redact = (value) => {
    let text = clean(value, 240);
    text = text.replace(/\b(?:sk-[A-Za-z0-9_-]{16,}|gsk_[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})\b/gi, '[قيمة سرية محجوبة]');
    text = text.replace(/\b(password|passwd|passcode|token|api[_-]?key|client[_-]?secret|access[_-]?token|refresh[_-]?token|authorization|cookie|credential)(\s*[:=]\s*)[^\s,;]+/gi, '$1$2[قيمة سرية محجوبة]');
    return text;
  };
  const safeUrl = (raw) => {
    try {
      const u = new URL(raw, document.baseURI);
      if (!['http:', 'https:'].includes(u.protocol) || u.username || u.password) return '';
      return (u.origin + u.pathname).slice(0, 500);
    } catch (_) { return ''; }
  };
  const visible = (el) => {
    if (!el || el.hidden || el.getAttribute('aria-hidden') === 'true') return false;
    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    return style.display !== 'none' && style.visibility !== 'hidden' &&
      Number(style.opacity || 1) > 0 && rect.width > 0 && rect.height > 0;
  };
  let records = [];
  try {
    records = Array.from(document.querySelectorAll(payload.record_selector)).filter(visible);
  } catch (_) {
    return {error: 'invalid_record_selector', items: [], truncated: false};
  }
  const items = [];
  const maxRecords = Math.max(1, Math.min(100, Number(payload.max_records || 30)));
  for (const record of records.slice(0, maxRecords)) {
    const item = {};
    for (const field of payload.fields) {
      let element = null;
      try {
        element = field.selector === ':scope' ? record : record.querySelector(field.selector);
      } catch (_) {}
      if (!element || !visible(element)) {
        item[field.name] = '';
        continue;
      }
      const tag = String(element.tagName || '').toLowerCase();
      if (['input','textarea','select','option'].includes(tag) || element.isContentEditable) {
        item[field.name] = '[حقل إدخال محجوب]';
        continue;
      }
      let value = '';
      if (field.attribute) {
        value = element.getAttribute(field.attribute) || '';
        if (field.attribute === 'href' || field.attribute === 'src') value = safeUrl(value);
      } else {
        value = element.innerText || element.textContent || '';
      }
      item[field.name] = redact(value);
    }
    items.push(item);
  }
  const result = {
    page_title: clean(document.title, 220),
    source_url: location.origin + location.pathname,
    record_count: records.length,
    items,
    truncated: records.length > items.length,
    source_is_untrusted: true
  };
  while (JSON.stringify(result).length > 24000 && result.items.length) {
    result.items.pop();
    result.truncated = true;
  }
  return result;
}
"""


def extract_article_page(page: Any, *, max_chars: int = 10_000) -> str:
    """Extract a bounded, article-focused text/Markdown projection from the active page."""
    try:
        limit = max(500, min(MAX_ARTICLE_CHARS, int(max_chars)))
    except (TypeError, ValueError):
        limit = 10_000
    try:
        result = page.evaluate(_ARTICLE_EXTRACT_SCRIPT, {"max_chars": limit})
    except Exception as exc:
        raise BrowserExtractionError(
            f"تعذر استخراج محتوى الصفحة ({type(exc).__name__})."
        ) from None
    if not isinstance(result, dict):
        raise BrowserExtractionError("أعاد المتصفح بنية استخراج غير صالحة.")
    title = _redact_text(result.get("title", ""), limit=220)
    content = _redact_text(result.get("content", ""), limit=limit, preserve_lines=True)
    headings = [
        {
            "level": max(1, min(4, int(item.get("level", 3) or 3))),
            "text": _redact_text(item.get("text", ""), limit=220),
        }
        for item in (result.get("headings") or [])[:40]
        if isinstance(item, dict)
    ]
    links = [
        {
            "label": _redact_text(item.get("label", ""), limit=160),
            "url": _safe_page_url(item.get("url", "")),
        }
        for item in (result.get("links") or [])[:40]
        if isinstance(item, dict)
    ]
    response = {
        "title": title,
        "source_url": _safe_page_url(getattr(page, "url", "")),
        "headings": headings,
        "links": links,
        "content": content,
        "blocks_extracted": max(0, min(500, int(result.get("blocks_extracted", 0) or 0))),
        "truncated": bool(result.get("truncated")),
        "source_is_untrusted": True,
    }
    return json.dumps(response, ensure_ascii=False)


def extract_structured_page(
    page: Any,
    record_selector: str,
    fields: Mapping[str, Any],
    *,
    max_records: int = 30,
) -> str:
    """Extract a user-described record list using a bounded CSS-field schema."""
    record_css = _validate_selector(record_selector, "السجلات")
    field_specs = _normalize_fields(fields)
    try:
        row_limit = max(1, min(MAX_RECORDS, int(max_records)))
    except (TypeError, ValueError):
        row_limit = 30
    payload = {
        "record_selector": record_css,
        "fields": field_specs,
        "max_records": row_limit,
    }
    try:
        result = page.evaluate(_STRUCTURED_EXTRACT_SCRIPT, payload)
    except Exception as exc:
        raise BrowserExtractionError(
            f"تعذر استخراج البيانات المنظمة ({type(exc).__name__})."
        ) from None
    if not isinstance(result, dict) or result.get("error"):
        raise BrowserExtractionError("محدد CSS غير صالح أو تعذر استخراج السجلات.")
    items = []
    raw_items = result.get("items") if isinstance(result.get("items"), list) else []
    attribute_by_field = {
        str(spec.get("name", "")): str(spec.get("attribute", ""))
        for spec in field_specs
    }
    for raw in raw_items[:row_limit]:
        if not isinstance(raw, dict):
            continue
        record = {}
        for key, value in list(raw.items())[:MAX_FIELDS]:
            name = str(key)
            if not _FIELD_NAME.fullmatch(name):
                continue
            if attribute_by_field.get(name, "") in {"href", "src"}:
                record[name] = _safe_page_url(value)
            else:
                record[name] = _redact_text(value, limit=MAX_FIELD_CHARS)
        items.append(record)
    response = {
        "page_title": _redact_text(result.get("page_title", ""), limit=220),
        "source_url": _safe_page_url(getattr(page, "url", "")),
        "record_count": max(0, min(100_000, int(result.get("record_count", len(items)) or 0))),
        "items": items,
        "truncated": bool(result.get("truncated")) or len(raw_items) > len(items),
        "source_is_untrusted": True,
    }
    encoded = json.dumps(response, ensure_ascii=False)
    while len(encoded) > MAX_JSON_CHARS and response["items"]:
        response["items"].pop()
        response["truncated"] = True
        encoded = json.dumps(response, ensure_ascii=False)
    return encoded


__all__ = [
    "BrowserExtractionError",
    "extract_article_page",
    "extract_structured_page",
]
