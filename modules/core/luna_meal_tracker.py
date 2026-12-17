"""luna_meal_tracker — متتبع الوجبات.

سجل وجبات وسعرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class MealLog:
        "سجل وجبات يومي."

        def __init__(self, calorie_goal=2000):
                calorie_goal = int(calorie_goal)
                if calorie_goal <= 0:
                        raise ValueError("goal must be positive")
                self.goal = calorie_goal
                self.meals = []

        def add_meal(self, name, calories):
                "يضيف وجبة."
                calories = int(calories)
                if calories < 0:
                        raise ValueError("negative calories")
                self.meals.append((str(name), calories))

        def total_calories(self):
                "مجموع السعرات."
                return sum(calories for _, calories in self.meals)

        def remaining(self):
                "السعرات المتبقية."
                return self.goal - self.total_calories()

        def over_budget(self):
                "هل تجاوز الميزانية؟"
                return self.total_calories() > self.goal

        def biggest_meal(self):
                "أكبر وجبة."
                if not self.meals:
                        return None
                return max(self.meals, key=lambda meal: meal[1])


def macro_split(calories, protein_pct, carbs_pct, fat_pct):
        "يقسم السعرات على المغذيات."
        total = protein_pct + carbs_pct + fat_pct
        if total != 100:
                raise ValueError("percentages must sum to 100")
        if min(protein_pct, carbs_pct, fat_pct) < 0:
                raise ValueError("negative percentage")
        return {
                "protein": round(calories * protein_pct / 100, 1),
                "carbs": round(calories * carbs_pct / 100, 1),
                "fat": round(calories * fat_pct / 100, 1),
        }


def protein_grams_target(weight_kg, per_kg=1.6):
        "هدف جرام البروتين."
        weight_kg = float(weight_kg)
        per_kg = float(per_kg)
        if weight_kg <= 0 or per_kg < 0:
                raise ValueError("bad inputs")
        return round(weight_kg * per_kg, 1)


__all__ = ["MealLog", "macro_split", "protein_grams_target"]
