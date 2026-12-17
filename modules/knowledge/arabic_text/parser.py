"""Lightweight intent-ish extraction from Arabic user text.

These helpers pull the structures LUNA's command layer actually uses before
dispatching to skills: explicit numbers, quoted phrases, time-like phrases,
and simple command forms ("شغل X", "قف X", "اضبط X على Y").

They are deliberately conservative: every function returns data *with a
confidence marker* (found / not found) and never guesses.  The command layer
decides what to do with a miss.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .numerals import parse_number_words
from .normalize import normalize

__all__ = [
    "QuotedPhrase",
    "extract_quoted",
    "extract_first_number",
    "extract_times",
    "extract_command",
    "yes_no",
]

_QUOTE_PATTERNS = (
    re.compile(r"«([^»]{1,120})»"),
    re.compile(r"\"([^\"\\n]{1,120})\""),
    re.compile(r"“([^”]{1,120})”"),
    re.compile(r"'([^'\n]{1,120})'"),
)

_TIME_RE = re.compile(
    r"\b(\d{1,2})\s*[:؛.]\s*(\d{2})\s*(ص|م|صباحا|مساءا|مساء|ظهرا|فجرا)?\b"
)

_YES_WORDS = {"ايوه", "أيوه", "ايوة", "نعم", "تمام", "اوك", "أوك", "اوكي", "حاضر", "موافق"}
_NO_WORDS = {"لا", "لأ", "لاء", "مش", "رفض", "مستحيل", "ابعد", "إبعد"}


@dataclass(frozen=True)
class QuotedPhrase:
    """A phrase the user explicitly quoted: treat it as literal content."""

    text: str
    start: int
    end: int


def extract_quoted(text: str) -> list[QuotedPhrase]:
    """Extract explicitly quoted phrases (Arabic guillemets, straight, curly).

    Order of results follows position in the string.  Nested quotes are not
    supported; the innermost match wins.
    """
    found: list[tuple[int, int, str]] = []
    for pattern in _QUOTE_PATTERNS:
        for match in pattern.finditer(text):
            found.append((match.start(1), match.end(1), match.group(1)))
    found.sort()
    return [QuotedPhrase(text=s, start=a, end=b) for a, b, s in found]


def extract_first_number(text: str) -> int | None:
    """First number in the text, digits or Arabic words; None if absent."""
    return parse_number_words(text, None)


@dataclass(frozen=True)
class TimeOfDay:
    hour: int
    minute: int
    meridiem: str  # "" | "ص" | "م" | ...

    def to_24h(self) -> tuple[int, int]:
        """Convert to 24h (hour, minute); 12am style is not used in Arabic."""
        hour, minute = self.hour, self.minute
        if self.meridiem == "م" and hour != 12:
            hour += 12
        elif self.meridiem == "ص" and hour == 12:
            hour = 0
        return hour, minute


def extract_times(text: str) -> list[TimeOfDay]:
    """Extract clock times like 3:30 م or 14:00 from user text."""
    out: list[TimeOfDay] = []
    for match in _TIME_RE.finditer(text):
        hour = int(match.group(1))
        minute = int(match.group(2))
        meridiem = (match.group(3) or "").strip()
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            out.append(TimeOfDay(hour=hour, minute=minute, meridiem=meridiem))
    return out


@dataclass(frozen=True)
class CommandHit:
    verb: str
    argument: str
    position: int


_COMMAND_VERBS = (
    "شغل", "شغّل", "افتح", "إفتح", "قفل", "اقفل", "إقفل", "قف", "أوقف", "وقف",
    "اضبط", "اضبّط", "غيّر", "غير", "ضيف", "أضف", "اضف", "امسح", "إمسح", "حدّث", "حدث",
)

_COMMAND_RE = re.compile(
    r"\b(" + "|".join(_COMMAND_VERBS) + r")\s+(\S[^\n]{0,80})"
)


def extract_command(text: str) -> CommandHit | None:
    """Find an explicit command verb + argument at the start of a segment.

    Only the first hit is returned; command parsing is dispatch-time, not
    NLP-time.  Argument is whitespace-collapsed but otherwise verbatim.
    """
    if not text:
        return None
    match = _COMMAND_RE.search(text)
    if not match:
        return None
    verb = match.group(1)
    argument = re.sub(r"\s+", " ", match.group(2)).strip()
    return CommandHit(verb=verb, argument=argument, position=match.start())


def yes_no(text: str) -> bool | None:
    """Classify a short confirmation as yes/no/unknown.

    Only trust this on *short* replies; on anything longer the caller should
    treat the answer as unknown (None).
    """
    if not text:
        return None
    if len(text) > 12:
        return None
    norm = normalize(text)
    tokens = set(norm.split())
    if tokens & _YES_WORDS:
        return True
    if tokens & _NO_WORDS:
        return False
    return None
