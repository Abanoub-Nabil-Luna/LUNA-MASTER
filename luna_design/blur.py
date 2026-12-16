"""Lightweight Qt pixmap blur used by the floating glass navigation rail."""
from __future__ import annotations


def blur_factors(strength: int) -> tuple[float, ...]:
    strength = max(0, min(100, int(strength)))
    if strength == 0:
        return ()
    heavy = 1.0 / (2.0 + strength / 10.0)
    return (max(heavy * 1.8, 0.05), max(heavy, 0.04))


def blur_pixmap(pixmap, strength: int):
    factors = blur_factors(strength)
    if not factors or pixmap is None or pixmap.isNull():
        return pixmap
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap
    image = pixmap.toImage()
    width, height = image.width(), image.height()
    for factor in factors:
        small = image.scaled(max(1, int(width * factor)), max(1, int(height * factor)),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        image = small.scaled(width, height, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    result = QPixmap.fromImage(image)
    result.setDevicePixelRatio(pixmap.devicePixelRatio())
    return result
