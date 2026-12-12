# -*- coding: utf-8 -*-
"""المصدر الوحيد لأنماط الأسرار: الكشف والتنظيف (المرحلة الثانية من خطة التطوير).

تُدمج هنا أفضل ما في الأنظمة السابقة — خط أنابيب `sanitize_log_text` المُختبَر
في `loky_safety_net` (ترتيب التنظيف المثبت) وأنماط التوكينات الأوسع من
`outbound_guard` (gsk_/AIza/xox) بالعتبات الموحدة الأوسع المدموجة من كل الأنظمة السابقة (≥8-20):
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
    # العتبات الموحدة = الأوسع بين الأنظمة السابقة (safety_net 16 / logging_setup
    # وgroup6 8-12): البادئات مميزة ولا يُعرف عنها إيجابيات كاذبة عمليًا.
    ('openai_or_compatible_key', re.compile(r'\bsk-[A-Za-z0-9_-]{8,}\b')),
    ('groq_key', re.compile(r'\bgsk_[A-Za-z0-9_-]{8,}\b')),
    ('google_api_key', re.compile(r'\bAIza[0-9A-Za-z_-]{20,}\b')),
    ('aws_access_key', re.compile(r'\bAKIA[0-9A-Z]{12,}\b')),
    ('github_token', re.compile(
        r'\b(?:gh[pousr]_[A-Za-z0-9_]{8,}|github_pat_[A-Za-z0-9_]{20,})\b')),
    ('slack_token', re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{10,}\b')),
    ('bearer_token', re.compile(
        r'\bBearer\s+[A-Za-z0-9._~+/=-]{20,}', re.IGNORECASE)),
)

# نمط التوكينات المجمّع (بلا private_key — كتلة كاملة تُعالَج بنمطها البنيوي).
# يُبنى من TOKEN_PATTERNS وحدها: أي توسعة مستقبلية تنتقل لكل المستهلكين تلقائيًا.
ANY_TOKEN_PATTERN = re.compile('|'.join(
    f'(?:{pattern.pattern})' for name, pattern in TOKEN_PATTERNS
    if name != 'private_key'))

# حقول التخصيص الحساسة (key=value / "key": "value" / ?key=value).
_SENSITIVE_LOG_KEYS = (
    r'api[-_]?key|access[-_]?token|refresh[-_]?token|token|secret|password|'
    r'passwd|authorization|bearer|cookie|session|client[-_]?secret|private[-_]?key'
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

# كشف «شبه السر» لرفض التخزين (ذاكرة/حقن سياق): أوسع من التنظيف عمدًا —
# ذكر الكلمة يكفي للرفض (سياسة الذاكرة: الأسرار لا تُخزَّن أصلًا)، بينما
# التنظيف يعالج فقط ما فيه قيمة فعلية. عتبات التوكينات الأدق هنا (≥8).
_SECRET_LIKE_KEYS = (
    r'password|passwd|api[_ -]?key|secret|token'
    r'|كلمة\s*(?:المرور|السر)'
    r'|مفتاح\s*api'
    r'|رقم\s*(?:البطاقة|الحساب)'
)
SECRET_LIKE_PATTERN = re.compile(
    r'(?i)(' + _SECRET_LIKE_KEYS
    + r'|sk-[A-Za-z0-9_-]{8,}'
    r'|gsk_[A-Za-z0-9_-]{8,}'
    r'|AKIA[0-9A-Z]{16}'
    r'|gh[pousr]_[A-Za-z0-9_]{20,}'
    r'|xox[baprs]-[A-Za-z0-9-]{10,}'
    r'|AIza[0-9A-Za-z_-]{20,}'
    r')'
)


def looks_like_secret(text: str) -> bool:
    """هل النص يحتاج رفضًا قبل التخزين؟ (ذكر الكلمة يكفي — سياسة الذاكرة)."""
    return bool(SECRET_LIKE_PATTERN.search(str(text or '')))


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
