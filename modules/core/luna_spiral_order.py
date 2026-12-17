"""luna_spiral_order — الترتيب الحلزوني.

قراءة المصفوفة حلزونيًا وطبقاتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def spiral_order(matrix):
        "عناصر المصفوفة بترتيب حلزوني."
        if not matrix or not matrix[0]:
                return []
        top = 0
        bottom = len(matrix) - 1
        left = 0
        right = len(matrix[0]) - 1
        out = []
        while top <= bottom and left <= right:
                for col in range(left, right + 1):
                        out.append(matrix[top][col])
                top += 1
                for row in range(top, bottom + 1):
                        out.append(matrix[row][right])
                right -= 1
                if top <= bottom:
                        for col in range(right, left - 1, -1):
                                out.append(matrix[bottom][col])
                        bottom -= 1
                if left <= right:
                        for row in range(bottom, top - 1, -1):
                                out.append(matrix[row][left])
                        left += 1
        return out


def spiral_layers(matrix):
        "طبقات الحلزون كقوائم منفصلة."
        if not matrix or not matrix[0]:
                return []
        working = [list(row) for row in matrix]
        layers = []
        while working and working[0]:
                layer = working.pop(0)
                layers.append(layer)
                if not working or not working[0]:
                        break
                for row in working:
                        layer.append(row.pop())
                if not working[0]:
                        break
                layers.append(list(reversed(working.pop())))
                for row in working:
                        if row:
                                layer.insert(0, row.pop(0))
        return layers


def spiral_fill(rows, cols, start=1):
        "مصفوفة ممتلئة حلزونيًا بأرقام متتالية."
        rows = int(rows)
        cols = int(cols)
        if rows <= 0 or cols <= 0:
                return []
        matrix = [[0] * cols for _ in range(rows)]
        value = int(start)
        top, bottom, left, right = 0, rows - 1, 0, cols - 1
        while top <= bottom and left <= right:
                for col in range(left, right + 1):
                        matrix[top][col] = value
                        value += 1
                top += 1
                for row in range(top, bottom + 1):
                        matrix[row][right] = value
                        value += 1
                right -= 1
                if top <= bottom:
                        for col in range(right, left - 1, -1):
                                matrix[bottom][col] = value
                                value += 1
                        bottom -= 1
                if left <= right:
                        for row in range(bottom, top - 1, -1):
                                matrix[row][left] = value
                                value += 1
                        left += 1
        return matrix


def anti_diagonal_order(matrix):
        "الأقطار المضادة كقوائم."
        if not matrix or not matrix[0]:
                return []
        rows = len(matrix)
        cols = len(matrix[0])
        out = []
        for diag in range(rows + cols - 1):
                layer = []
                for row in range(rows):
                        col = diag - row
                        if 0 <= col < cols:
                                layer.append(matrix[row][col])
                out.append(layer)
        return out


__all__ = [
        "spiral_order", "spiral_layers",
        "spiral_fill", "anti_diagonal_order",
]
