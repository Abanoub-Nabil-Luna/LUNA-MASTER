"""luna_recipe_favorites — الوصفات المفضلة.

إدارة قائمة المفضلة والتقييمات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def add_favorite(favorites, recipe, rating=None):
        "إضافة وصفة للمفضلة."
        if not isinstance(favorites, list):
                raise ValueError("favorites must be a list")
        if not recipe:
                raise ValueError("recipe required")
        if rating is not None:
                rating = float(rating)
                if not 0 <= rating <= 5:
                        raise ValueError("rating must be 0..5")
        entry = {"recipe": recipe, "rating": rating}
        if any(f["recipe"] == recipe for f in favorites):
                raise ValueError("already favorite")
        favorites.append(entry)
        return entry


def set_rating(favorites, recipe, rating):
        "تعديل تقييم وصفة."
        rating = float(rating)
        if not 0 <= rating <= 5:
                raise ValueError("rating must be 0..5")
        for f in favorites:
                if f["recipe"] == recipe:
                        f["rating"] = rating
                        return rating
        raise KeyError("not a favorite")


def top_rated(favorites, n=3):
        "أعلى الوصفات تقييمًا."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        rated = [f for f in favorites if f["rating"] is not None]
        rated.sort(key=lambda f: (-f["rating"], f["recipe"]))
        return [f["recipe"] for f in rated[:n]]


def remove_favorite(favorites, recipe):
        "إزالة وصفة من المفضلة."
        for i, f in enumerate(favorites):
                if f["recipe"] == recipe:
                        favorites.pop(i)
                        return True
        return False


def favorites_count(favorites):
        "عدد المفضلة."
        if not isinstance(favorites, list):
                raise ValueError("favorites must be a list")
        return len(favorites)


__all__ = [
    "add_favorite", "set_rating", "top_rated",
    "remove_favorite", "favorites_count",
]
