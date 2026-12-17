"""luna_tournament_winner — فائز البطولة.

حساب النقاط والترتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def apply_results(teams, results):
        "يحسب النقاط؛ results: [(فريق أ, فريق ب, 0|1), ...] 1 يعني فاز أ."
        points = {team: 0 for team in teams}
        wins = {team: 0 for team in teams}
        losses = {team: 0 for team in teams}
        for team_a, team_b, winner in results:
                if team_a not in points or team_b not in points:
                        raise KeyError("unknown team")
                if winner == 1:
                        points[team_a] += 3
                        wins[team_a] += 1
                        losses[team_b] += 1
                else:
                        points[team_b] += 3
                        wins[team_b] += 1
                        losses[team_a] += 1
        return points, wins, losses


def standings(teams, results):
        "الترتيب تنازليًا بالنقاط (ثم بالاسم)."
        points, _, _ = apply_results(teams, results)
        return sorted(teams, key=lambda team: (-points[team], team))


def winner(teams, results):
        "الفائز أو None."
        order = standings(teams, results)
        return order[0] if order else None


def round_robin_fixtures(teams):
        "جدول مواجهات ذهاب فقط."
        fixtures = []
        for i in range(len(teams)):
                for j in range(i + 1, len(teams)):
                        fixtures.append((teams[i], teams[j]))
        return fixtures


def win_rate(teams, results):
        "نسبة الفوز لكل فريق."
        _, wins, losses = apply_results(teams, results)
        rates = {}
        for team in teams:
                played = wins[team] + losses[team]
                rates[team] = round(wins[team] / played, 2) if played else 0.0
        return rates


__all__ = [
        "apply_results", "standings", "winner", "round_robin_fixtures", "win_rate",
]
