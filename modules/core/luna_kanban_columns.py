"""luna_kanban_columns — أعمدة كانبان.

لوحة مهام بأعمدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class KanbanBoard:
        "لوحة كانبان بأعمدة مسماة."

        def __init__(self, columns):
                if not columns:
                        raise ValueError("need at least one column")
                self.columns = {name: [] for name in columns}
                self.order = list(columns)

        def add(self, column, card):
                "يضيف بطاقة لعمود."
                if column not in self.columns:
                        raise KeyError("unknown column " + str(column))
                self.columns[column].append(card)

        def move(self, card, from_column, to_column):
                "ينقل بطاقة بين عمودين."
                if from_column not in self.columns or to_column not in self.columns:
                        raise KeyError("unknown column")
                if card not in self.columns[from_column]:
                        raise ValueError("card not in column")
                self.columns[from_column].remove(card)
                self.columns[to_column].append(card)

        def count(self, column):
                "عدد بطاقات عمود."
                if column not in self.columns:
                        raise KeyError("unknown column")
                return len(self.columns[column])

        def total_cards(self):
                "إجمالي البطاقات."
                return sum(len(cards) for cards in self.columns.values())

        def wip_violations(self, limits):
                "الأعمدة المتجاوزة للحدود."
                violations = {}
                for column, limit in limits.items():
                        if column in self.columns and len(self.columns[column]) > limit:
                                violations[column] = len(self.columns[column]) - limit
                return violations


__all__ = ["KanbanBoard"]
