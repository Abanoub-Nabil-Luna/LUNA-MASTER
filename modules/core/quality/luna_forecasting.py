"""Catalog feature: LOKY-110 (محرك السيناريوهات المستقبلية).

Optional statistical time-series forecasting adapter powered by Nixtla StatsForecast.

The optional dependency is loaded lazily so the desktop application remains usable
when forecasting extras are not installed.
"""
from __future__ import annotations

import math
from typing import Any


class ForecastingUnavailable(RuntimeError):
    pass


class StatsForecastAdapter:
    def available(self) -> bool:
        try:
            import statsforecast  # noqa: F401
            import pandas  # noqa: F401
            return True
        except Exception:
            return False

    def forecast(
        self,
        values: list[float],
        horizon: int = 5,
        *,
        season_length: int = 1,
        freq: str = "D",
    ) -> dict[str, Any]:
        series = [float(x) for x in values]
        if len(series) < 8:
            raise ValueError("التوقع الإحصائي يحتاج 8 نقاط تاريخية على الأقل.")
        if len(series) > 5000:
            raise ValueError("عدد نقاط السلسلة أكبر من الحد الآمن (5000).")
        if any(not math.isfinite(x) for x in series):
            raise ValueError("السلسلة تحتوي قيمة غير صالحة أو غير منتهية.")
        horizon = max(1, min(int(horizon), 60))
        requested_season = max(1, int(season_length))
        season_length = requested_season if len(series) >= requested_season * 2 else 1
        if freq not in {"D", "W", "MS", "ME", "h", "min", "B", "Q", "Y"}:
            raise ValueError("تردد زمني غير مدعوم.")

        try:
            import pandas as pd
            from statsforecast import StatsForecast
            from statsforecast.models import AutoARIMA, AutoETS, Naive, SeasonalNaive
        except Exception as exc:
            raise ForecastingUnavailable(
                "التوقع الإحصائي غير مثبت. ثبّت الإضافة الاختيارية statsforecast."
            ) from exc

        models = [AutoARIMA(season_length=season_length), AutoETS(season_length=season_length), Naive()]
        if season_length > 1 and len(series) >= season_length * 2:
            models.append(SeasonalNaive(season_length=season_length))
        dates = pd.date_range("2020-01-01", periods=len(series), freq=freq)
        frame = pd.DataFrame({
            "unique_id": ["LUNA_SERIES"] * len(series),
            "ds": dates,
            "y": series,
        })
        engine = StatsForecast(models=models, freq=freq, n_jobs=1)
        result = engine.forecast(df=frame, h=horizon, level=[80, 95])
        records = result.to_dict(orient="records")
        if not records:
            raise RuntimeError("لم ينتج نموذج التوقع أي قيم.")
        model_names = [column for column in result.columns if column not in {"unique_id", "ds"}
                       and "-lo-" not in column and "-hi-" not in column]
        forecasts: dict[str, dict[str, Any]] = {}
        for name in model_names:
            point = [float(row[name]) for row in records if row.get(name) is not None]
            if len(point) != horizon or any(not math.isfinite(x) for x in point):
                continue
            lower80 = [float(row.get(f"{name}-lo-80")) for row in records
                       if row.get(f"{name}-lo-80") is not None]
            upper80 = [float(row.get(f"{name}-hi-80")) for row in records
                       if row.get(f"{name}-hi-80") is not None]
            lower95 = [float(row.get(f"{name}-lo-95")) for row in records
                       if row.get(f"{name}-lo-95") is not None]
            upper95 = [float(row.get(f"{name}-hi-95")) for row in records
                       if row.get(f"{name}-hi-95") is not None]
            forecasts[name] = {
                "values": point,
                "lower_80": lower80,
                "upper_80": upper80,
                "lower_95": lower95,
                "upper_95": upper95,
            }
        if not forecasts:
            raise RuntimeError("فشلت كل النماذج الإحصائية في إنشاء توقع صالح.")
        ensemble = [
            sum(model["values"][i] for model in forecasts.values()) / len(forecasts)
            for i in range(horizon)
        ]
        return {
            "history_count": len(series),
            "horizon": horizon,
            "frequency": freq,
            "season_length": season_length,
            "models": forecasts,
            "ensemble_mean": ensemble,
            "limitations": (
                "متوسط النماذج ليس ضمانًا للدقة؛ يلزم اختبار خلفي على بيانات السلسلة "
                "واختيار النموذج وفق طبيعة البيانات."
            ),
        }


def parse_series_forecast_request(text: str) -> dict[str, Any] | None:
    """Parse only an explicitly labelled numeric series to avoid mistaking dates for data."""
    import re

    value = str(text or "")
    match = re.search(
        r"(?:السلسلة|لسلسلة|البيانات|القيم|values|series)\s*(?:هي|=|:)\s*"
        r"([-+0-9٠-٩.,،;\s]+)",
        value,
        re.I,
    )
    if not match:
        return None
    raw = match.group(1).strip()
    parts = re.split(r"[,،;\s]+", raw)
    numbers = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        normalized = part.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
        # Decimal comma is not guessed; decimal points are accepted.
        try:
            number = float(normalized)
        except ValueError:
            return None
        if not math.isfinite(number):
            return None
        numbers.append(number)
    if len(numbers) < 8:
        return None
    horizon_match = re.search(
        r"(?:لمدة|لعدد|عدد)\s*(\d{1,2})\s*(?:قيم|فترات|خطوات|أيام|ايام|أسابيع|اسابيع|شهور|أشهر|steps|days)?",
        value,
        re.I,
    )
    horizon = int(horizon_match.group(1)) if horizon_match else 5
    lowered = value.lower()
    if re.search(r"(?:شهر|أشهر|شهور|monthly|month)", lowered):
        freq, season = "MS", 12
    elif re.search(r"(?:أسبوع|اسبوع|أسبوعي|weekly|week)", lowered):
        freq, season = "W", 52
    elif re.search(r"(?:ساعة|ساعات|hourly|hours)", lowered):
        freq, season = "h", 24
    else:
        freq, season = "D", 7
    return {
        "values": numbers,
        "horizon": max(1, min(horizon, 60)),
        "freq": freq,
        "season_length": season if len(numbers) >= season * 2 else 1,
    }


def format_forecast(result: dict[str, Any]) -> str:
    models = result.get("models") or {}
    lines = [
        "## التوقع الإحصائي للسلسلة",
        f"عدد القيم التاريخية: {result.get('history_count')} | "
        f"عدد الفترات المتوقعة: {result.get('horizon')}",
        "",
        "**متوسط النماذج (للمقارنة فقط):**",
        "، ".join(f"{float(x):.3f}" for x in result.get("ensemble_mean", [])),
        "",
        "**توقعات النماذج:**",
    ]
    for name, data in models.items():
        values = data.get("values") or []
        lines.append(f"- **{name}:** " + "، ".join(f"{float(x):.3f}" for x in values))
        low = data.get("lower_80") or []
        high = data.get("upper_80") or []
        if len(low) == len(values) and len(high) == len(values):
            lines.append("  - نطاق 80%: " + "، ".join(
                f"{float(a):.3f}–{float(b):.3f}" for a, b in zip(low, high)
            ))
    lines.extend([
        "",
        "ملاحظة: نطاقات التوقع تقديرات نموذجية وليست ضمانًا، ومتوسط النماذج ليس نموذجًا مُعايرًا.",
        str(result.get("limitations") or ""),
    ])
    return "\n".join(lines)
