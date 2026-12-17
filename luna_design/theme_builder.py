# -*- coding: utf-8 -*-
"""بنّاء الثيمات من توكنز التصميم (النظام 29) — تحقق تباين WCAG قبل العرض.

luna_design/tokens.py يملك البدائيين الكانونيين (الإضاءة النسبية ونسبة
التباين) وأسماء الأدوار الدلالية؛ هذا البنّاء فوقه: يستقبل ألوان أدوار،
يتحقق من عقد التباين لكل زوج دلالي، ويشتق الأدوار الناقصة من الأساس،
فلا تصل لوحة غير مقروءة إلى QSS أصلًا.

العقد:
- ألوان بصيغة #rrggbb فقط؛ أي شيء آخر يُرفض عند البناء.
- عقد التباين مثبت في ROLE_CONTRACT: كل دور له حد أدنى مقابل خلفيته.
- الاشتقاق دالّ: mix بنسب مثبتة نحو الهدف — لا عشوائية ولا قراءة ساعة.
- النتيجة بنية معطلة للقراءة فقط، وvalidate_theme يعيد المشاكل نصيًا
  بلا استثناءات ليعرضها الاختبار والواجهة كما هي.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from luna_design.tokens import COLOR_ROLES, contrast_ratio, relative_luminance

__all__ = [
    "ThemeError",
    "ROLE_CONTRACT",
    "REQUIRED_ROLES",
    "ThemeDraft",
    "normalize_color",
    "mix_hex",
    "derive_missing_roles",
    "validate_theme",
    "build_theme",
]

REQUIRED_ROLES = ("bg", "surface", "text", "accent")

# عقد التباين: الدور → (خلفيته، الحد الأدنى WCAG)
ROLE_CONTRACT: dict[str, tuple[str, float]] = {
    "text": ("bg", 4.5),
    "text_secondary": ("bg", 4.0),
    "on_accent": ("accent", 4.5),
    "accent": ("bg", 3.0),
    "border": ("bg", 1.5),
    "success": ("bg", 3.0),
    "warn": ("bg", 3.0),
    "danger": ("bg", 3.0),
}

_VALID_HEX_LEN = 7


class ThemeError(ValueError):
    """ثيم غير صالح — يُرفض عند البناء لا عند الرسم."""


def normalize_color(value: str) -> str:
    """يطبع لونًا إلى #rrggbb صغير الحروف — يرفع ThemeError عند غير الصالح."""
    text = str(value).strip()
    if not text.startswith("#") or len(text) != _VALID_HEX_LEN:
        raise ThemeError(f"لون خارج #rrggbb: {value!r}")
    hex_part = text[1:]
    if any(c not in "0123456789abcdefABCDEF" for c in hex_part):
        raise ThemeError(f"لون بقداحات غير سداسية عشرية: {value!r}")
    return "#" + hex_part.lower()


def _channel(color: str, index: int) -> int:
    return int(color[1 + index * 2:3 + index * 2], 16)


def mix_hex(base: str, target: str, ratio: float) -> str:
    """خلط خطي نحو هدف بنسبة 0..1 — دالّ خالص لاشتقاق الأدوار."""
    if not (0.0 <= ratio <= 1.0):
        raise ThemeError("نسبة الخلط خارج 0..1")
    base_n = normalize_color(base)
    target_n = normalize_color(target)
    mixed = []
    for index in range(3):
        b = _channel(base_n, index)
        t = _channel(target_n, index)
        mixed.append(round(b + (t - b) * ratio))
    return "#" + "".join(f"{v:02x}" for v in mixed)


def _rel_luma(color: str) -> float:
    """إضاءة نسبية WCAG 2.x محلية — تزامُن موثق مع tokens.relative_luminance."""
    rgb = color.lstrip("#")
    parts = []
    for index in range(3):
        raw = int(rgb[index * 2:index * 2 + 2], 16) / 255
        lin = raw / 12.92 if raw <= 0.03928 else ((raw + 0.055) / 1.055) ** 2.4
        parts.append(lin)
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def _contrast(a: str, b: str) -> float:
    la, lb = _rel_luma(a), _rel_luma(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


@dataclass(frozen=True)
class ThemeDraft:
    """مسودة ثيم: ألوان أدوار كما مرت + علم الوضع الداكن للاشتقاق."""

    colors: Mapping[str, str]
    dark: bool = True

    def __post_init__(self) -> None:
        missing = [role for role in REQUIRED_ROLES if role not in self.colors]
        if missing:
            raise ThemeError(f"أدوار أساسية ناقصة: {missing}")


def derive_missing_roles(draft: ThemeDraft) -> dict[str, str]:
    """يكتمل الأدوار الناقصة اشتقاقًا من الأساس — بقواعد مثبتة تُوثق هنا.

    surface/surface_alt/hover/selected تُشتق من bg باتجاه text بنسب متدرجة،
    border وcode_bg مشتقان أخف، وaccent_dim/success_dim وإن تعذر الأصل
    تُترك غائبة بدل اختراع لون — الغياب الصريح أصدق من لون مفترض.
    """
    colors = {role: normalize_color(value) for role, value in draft.colors.items()}
    bg = colors["bg"]
    text = colors["text"]
    toward_text = 0.08 if draft.dark else 0.06
    derived: dict[str, str] = dict(colors)
    defaults = {
        "surface": mix_hex(bg, text, toward_text),
        "surface_alt": mix_hex(bg, text, toward_text * 2),
        "hover": mix_hex(bg, text, toward_text * 1.5),
        "selected": mix_hex(bg, colors.get("accent", text), 0.18),
        "border": mix_hex(bg, text, 0.22),
        "border_strong": mix_hex(bg, text, 0.34),
        "code_bg": mix_hex(bg, text, 0.12),
        "code_head": mix_hex(bg, text, 0.2),
        "bg_elevated": mix_hex(bg, text, toward_text * 0.8),
        "muted": mix_hex(text, bg, 0.35),
    }
    for role, value in defaults.items():
        derived.setdefault(role, value)
    return derived


def validate_theme(colors: Mapping[str, str]) -> list[str]:
    """يفحص عقد التباين لكل زوج معروف — يعيد المشاكل بلا استثناء."""
    problems: list[str] = []
    normalized: dict[str, str] = {}
    for role, value in colors.items():
        try:
            normalized[role] = normalize_color(value)
        except ThemeError as exc:
            problems.append(str(exc))
    for role, (background, minimum) in ROLE_CONTRACT.items():
        if role not in normalized or background not in normalized:
            continue
        ratio = _contrast(normalized[role], normalized[background])
        if ratio < minimum:
            problems.append(
                f"تباين {role} على {background} = {ratio:.2f} أقل من الحد {minimum}")
    return problems


def build_theme(draft: ThemeDraft) -> dict:
    """يبني ثيمًا كاملًا معتمدًا: اشتقاق ثم فحص — يرفع ThemeError عند فشل العقد.

    المخرج dict واحد بأدوار سداسية عشرية مطبعة؛ طبقة QSS فوقه تستهلكه
    كما هو، وأي تغيير لاحق يمر من هنا ثانية — لا تعديل خارج البوابة.
    """
    derived = derive_missing_roles(draft)
    problems = validate_theme(derived)
    if problems:
        raise ThemeError("ثيم فاشل لعقد التباين: " + "؛ ".join(problems))
    return dict(sorted(derived.items()))


def build_theme_autocontrast(draft: ThemeDraft) -> tuple[dict, list[str]]:
    """نسخة متسامحة: تُصلح النص/الثانوي بالتدرج نحو الحد ثم تبني.

    يعيد (الثيم، قائمة ما عولج تلقائيًا). الإصلاح محدود المحاولات (32 خطوة
    بنسبة 0.06 نحو الخلفية) — إن لم يبلغ الحد يفشل صراحة بلا تسامح صامت.
    """
    colors = derive_missing_roles(draft)
    adjusted: list[str] = []
    for role in ("text", "text_secondary"):
        if role not in colors:
            continue
        background_role, minimum = ROLE_CONTRACT[role]
        background = colors.get(background_role)
        if background is None:
            continue
        current = colors[role]
        for _ in range(32):
            if _contrast(current, background) >= minimum:
                break
            current = mix_hex(current, background, 0.06)
        if _contrast(current, background) < minimum:
            raise ThemeError(f"تعذر تحقيق تباين {role} حتى بسقف المحاولات")
        if current != colors[role]:
            adjusted.append(f"{role}: {colors[role]} → {current}")
            colors[role] = current
    problems = validate_theme(colors)
    if problems:
        raise ThemeError("ثيم فاشل لعقد التباين بعد الإصلاح: " + "؛ ".join(problems))
    return dict(sorted(colors.items())), adjusted
