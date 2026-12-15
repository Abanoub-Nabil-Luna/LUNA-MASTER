# -*- coding: utf-8 -*-
"""المصدر الوحيد لأنماط الأسرار: الكشف والتنظيف (المرحلة الثانية من خطة التطوير).

تُدمج هنا أفضل ما في الأنظمة السابقة — خط أنابيب `sanitize_log_text` المُختبَر
في `loky_safety_net` (ترتيب التنظيف المثبت) وأنماط التوكينات الأوسع من
`outbound_guard` (gsk_/AIza/xox) وعتبات `sk-` الأدق (≥16):
- `TOKEN_PATTERNS` — أنماط التوكينات المعروفة بالاسم (كشف بلا قيم).
- `scrub_text()` — التنظيف الكامل لسجل نصي (قناع موحد لكل الفئات).
- `detect()` — أسماء أنماط الأسرار الموجودة في نص (بلا قيم أبدًا).

أي وحدة تحتاج تنظيف أسرار تستورد من هنا — لا تُنشئ نمطًا خاصًا بها
(يفرض ذلك `tests/test_architecture_guards.py`).
"""
from __future__ import annotations

import re

DEFAULT_REPLACEMENT = '[redacted]'

# أنماط التوكينات المعروفة — الاسم هو المُعرِّف المتعاقد عليه (يستخدمه
# outbound_guard في نتائجه، فلا تُغيَّر الأسماء).
TOKEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ('private_key', re.compile(
        r'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----', re.IGNORECASE)),
    ('openai_or_compatible_key', re.compile(r'\bsk-[A-Za-z0-9_-]{16,}\b')),
    ('groq_key', re.compile(r'\bgsk_[A-Za-z0-9_-]{16,}\b')),
    ('google_api_key', re.compile(r'\bAIza[0-9A-Za-z_-]{30,}\b')),
    ('aws_access_key', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('github_token', re.compile(r'\bgh[pousr]_[A-Za-z0-9_]{20,}\b')),
    ('slack_token', re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{10,}\b')),
    ('bearer_token', re.compile(
        r'\bBearer\s+[A-Za-z0-9._~+/=-]{20,}', re.IGNORECASE)),
)

# حقول التخصيص الحساسة (key=value / "key": "value" / ?key=value).
_SENSITIVE_LOG_KEYS = (
    r'api[-_]?key|access[-_]?token|refresh[-_]?token|token|secret|password|'
    r'passwd|authorization|cookie|session|client[-_]?secret|private[-_]?key'
)
SECRET_ASSIGNMENT_PATTERN = re.compile(
    rf'(?i)\b({_SENSITIVE_LOG_KEYS})\b(\s*[:=]\s*)'
    r'(?:\"([^\"\r\n]*)\"|\'([^\'\r\n]*)\'|([^\s,;&\"\']+))'
)
JSON_SECRET_VALUE_PATTERN = re.compile(
    rf'(?i)(\"(?:{_SENSITIVE_LOG_KEYS})\"\s*:\s*)\"((?:\\.|[^\"\\])*)\"'
)
QUERY_SECRET_PATTERN = re.compile(
    rf'(?i)([?&](?:{_SENSITIVE_LOG_KEYS})=)[^&#\s\"\x27<>]+'
)

_SENSITIVE_LOG_KEY_PATTERN = re.compile(rf'(?i)^(?:{_SENSITIVE_LOG_KEYS})
# أشكال بنيوية (كتل مفاتيح خاصة، مخططات Basic/Bearer، بيانات مستخدم في URL).
PRIVATE_KEY_BLOCK_PATTERN = re.compile(
    r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----',
    re.DOTALL,
)
SCHEME_CREDENTIAL_PATTERN = re.compile(
    r'(?i)\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]+'
)
URL_USERINFO_PATTERN = re.compile(r'(?i)\b(https?://)[^\s/@:]+:[^\s/@]+@')

# التوكينات العارية تُنظَّف بعد المعالجات البنيوية (الترتيب المثبت في
# safety_net: البنية أولًا كي لا تنقسم بيانات الاعتماد بالمسافات).
_BARE_TOKEN_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    pattern for name, pattern in TOKEN_PATTERNS
    if name not in ('private_key', 'bearer_token')
)


def detect(text: str) -> tuple[str, ...]:
    """أسماء أنماط الأسرار الموجودة في النص — بلا قيم مطلقًا."""
    found = tuple(name for name, pattern in TOKEN_PATTERNS
                  if pattern.search(text or ''))
    return found


def scrub_text(text: str, *, replacement: str | None = None,
               max_chars: int | None = None) -> str:
    """تنظيف نص من الأسرار بالخط الأنابيب الكامل.

    - replacement=None: الأقنعة القانونية لكل فئة ('[redacted ...]') —
      مطابقة لسلوك `sanitize_log_text` التاريخي.
    - replacement='[REDACTED]': قناع موحد لكل الفئات.
    - max_chars: اقتصاص بعد التنظيف بعلامة الحد المعروفة.
    """
    mask = DEFAULT_REPLACEMENT if replacement is None else replacement
    private_mask = '[redacted private key]' if replacement is None else mask
    token_mask = '[redacted token]' if replacement is None else mask
    value = str(text or '')
    value = PRIVATE_KEY_BLOCK_PATTERN.sub(private_mask, value)
    # مخططات Bearer/Basic قبل تخصيص key=value كي لا ينقسم المخطط عن بياناته.
    value = SCHEME_CREDENTIAL_PATTERN.sub(
        lambda match: f'{match.group(1)} {mask}', value)
    value = SECRET_ASSIGNMENT_PATTERN.sub(
        lambda match: f'{match.group(1)}{match.group(2)}{mask}', value)
    value = JSON_SECRET_VALUE_PATTERN.sub(
        lambda match: match.group(1) + f'\"{mask}\"', value)
    value = QUERY_SECRET_PATTERN.sub(r'\1' + mask, value)
    value = URL_USERINFO_PATTERN.sub(r'\1' + f'{mask}@', value)
    for pattern in _BARE_TOKEN_PATTERNS:
        value = pattern.sub(token_mask, value)
    if max_chars is not None:
        limit = max(0, int(max_chars))
        marker = '\n[log entry truncated]'
        if len(value) > limit:
            if limit <= len(marker):
                return marker[:limit]
            value = value[:limit - len(marker)] + marker
    return value
)


def is_sensitive_log_key(value: object) -> bool:
    """Return whether a mapping key names a credential-bearing field."""
    return isinstance(value, str) and bool(_SENSITIVE_LOG_KEY_PATTERN.fullmatch(value.strip()))

# أشكال بنيوية (كتل مفاتيح خاصة، مخططات Basic/Bearer، بيانات مستخدم في URL).
PRIVATE_KEY_BLOCK_PATTERN = re.compile(
    r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----',
    re.DOTALL,
)
SCHEME_CREDENTIAL_PATTERN = re.compile(
    r'(?i)\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]+'
)
URL_USERINFO_PATTERN = re.compile(r'(?i)\b(https?://)[^\s/@:]+:[^\s/@]+@')

# التوكينات العارية تُنظَّف بعد المعالجات البنيوية (الترتيب المثبت في
# safety_net: البنية أولًا كي لا تنقسم بيانات الاعتماد بالمسافات).
_BARE_TOKEN_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    pattern for name, pattern in TOKEN_PATTERNS
    if name not in ('private_key', 'bearer_token')
)


def detect(text: str) -> tuple[str, ...]:
    """أسماء أنماط الأسرار الموجودة في النص — بلا قيم مطلقًا."""
    found = tuple(name for name, pattern in TOKEN_PATTERNS
                  if pattern.search(text or ''))
    return found


def scrub_text(text: str, *, replacement: str | None = None,
               max_chars: int | None = None) -> str:
    """تنظيف نص من الأسرار بالخط الأنابيب الكامل.

    - replacement=None: الأقنعة القانونية لكل فئة ('[redacted ...]') —
      مطابقة لسلوك `sanitize_log_text` التاريخي.
    - replacement='[REDACTED]': قناع موحد لكل الفئات.
    - max_chars: اقتصاص بعد التنظيف بعلامة الحد المعروفة.
    """
    mask = DEFAULT_REPLACEMENT if replacement is None else replacement
    private_mask = '[redacted private key]' if replacement is None else mask
    token_mask = '[redacted token]' if replacement is None else mask
    value = str(text or '')
    value = PRIVATE_KEY_BLOCK_PATTERN.sub(private_mask, value)
    # مخططات Bearer/Basic قبل تخصيص key=value كي لا ينقسم المخطط عن بياناته.
    value = SCHEME_CREDENTIAL_PATTERN.sub(
        lambda match: f'{match.group(1)} {mask}', value)
    value = SECRET_ASSIGNMENT_PATTERN.sub(
        lambda match: f'{match.group(1)}{match.group(2)}{mask}', value)
    value = JSON_SECRET_VALUE_PATTERN.sub(
        lambda match: match.group(1) + f'\"{mask}\"', value)
    value = QUERY_SECRET_PATTERN.sub(r'\1' + mask, value)
    value = URL_USERINFO_PATTERN.sub(r'\1' + f'{mask}@', value)
    for pattern in _BARE_TOKEN_PATTERNS:
        value = pattern.sub(token_mask, value)
    if max_chars is not None:
        limit = max(0, int(max_chars))
        marker = '\n[log entry truncated]'
        if len(value) > limit:
            if limit <= len(marker):
                return marker[:limit]
            value = value[:limit - len(marker)] + marker
    return value
