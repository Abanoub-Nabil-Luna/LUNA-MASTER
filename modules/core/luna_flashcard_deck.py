"""luna_flashcard_deck — رزمة البطاقات.

إدارة بطاقات المراجعة المتباعدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

INTERVALS = [1, 3, 7, 14, 30]


def next_interval(level):
        "الفاصل التالي بالأيام."
        level = int(level)
        if level < 0:
                raise ValueError("negative level")
        if level >= len(INTERVALS):
                return INTERVALS[-1]
        return INTERVALS[level]


def promote(level, correct):
        "ترقية البطاقة."
        level = int(level)
        if level < 0:
                raise ValueError("negative level")
        if correct:
                return level + 1
        return 0


def due_cards(cards, today, last_review):
        "البطاقات المستحقة اليوم."
        if not isinstance(cards, dict):
                raise ValueError("cards must be dict")
        due = []
        for card, level in cards.items():
                interval = next_interval(level)
                if today - last_review.get(card, 0) >= interval:
                        due.append(card)
        return sorted(due)


def deck_mastery(cards):
        "إتقان الرزمة."
        if not isinstance(cards, dict) or not cards:
                raise ValueError("cards must be non-empty dict")
        max_level = len(INTERVALS)
        total = sum(min(level, max_level) / max_level for level in cards.values())
        return round(total / len(cards) * 100.0, 1)


def review_queue(cards, today, last_review, limit=10):
        "قائمة المراجعة."
        limit = int(limit)
        if limit <= 0:
                raise ValueError("limit must be positive")
        due = due_cards(cards, today, last_review)
        return due[:limit]


__all__ = [
    "INTERVALS", "next_interval", "promote",
    "due_cards", "deck_mastery", "review_queue",
]
