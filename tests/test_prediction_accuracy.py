from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_accuracy import LUNAAccuracyEngine
from luna_forecasting import parse_series_forecast_request
from loky_cognition import PredictionEngine, is_prediction_request
from lok_web import needs_web


def test_forecast_request_detection_is_explicit():
    assert is_prediction_request("توقع ماذا سيحدث للمشروع خلال الشهر القادم")
    assert is_prediction_request("Give me a forecast for the next quarter")
    assert not is_prediction_request("اشرح لي الفرق بين التوقع والتخطيط")


def test_parse_series_forecast_request():
    parsed = parse_series_forecast_request(
        "توقع القيم لمدة 3 فترات للسلسلة: 10, 12, 11, 13, 14, 15, 16, 18"
    )
    assert parsed is not None
    assert parsed["values"] == [10, 12, 11, 13, 14, 15, 16, 18]
    assert parsed["horizon"] == 3
    assert parsed["freq"] == "D"
    # Eight daily points are not enough for two complete weekly cycles.
    assert parsed["season_length"] == 1


def test_series_parser_rejects_unlabelled_numbers():
    assert parse_series_forecast_request("توقع 2027 و2028 و2030") is None
    assert parse_series_forecast_request("السلسلة: 1,2,3") is None


def test_prediction_engine_formats_scenarios():
    payload = {
        "forecast": "السيناريو الأقرب هو استمرار الاتجاه الحالي مع تذبذب محدود.",
        "time_horizon": "3 أشهر",
        "most_likely_scenario": "استمرار الاتجاه الحالي",
        "scenarios": [
            {"name": "استمرار", "likelihood": "متوسط إلى مرتفع", "rationale": "الاتجاه الحالي يدعمه"}
        ],
        "drivers": ["حجم الطلب", "التغيرات الاقتصادية"],
        "assumptions": ["عدم حدوث صدمة كبيرة"],
        "indicators_to_watch": ["معدل النمو"],
        "what_changes_forecast": ["تغير جوهري في الطلب"],
        "confidence": "متوسطة",
        "data_gaps": ["بيانات حديثة أكثر"],
    }

    def llm(messages, task):
        assert task == "prediction"
        return json.dumps(payload, ensure_ascii=False)

    output = PredictionEngine(llm).predict("توقع مسار المشروع خلال 3 أشهر")
    assert "السيناريو الأقرب" in output
    assert "مؤشرات نراقبها" in output
    assert "قد يتغير" in output


def test_accuracy_engine_corrects_explicit_multiplication(tmp_path, monkeypatch):
    monkeypatch.delenv("LOKY_VERIFIER_PROVIDER", raising=False)

    def llm(messages, task):
        assert task == "verification"
        return json.dumps({"score": 95, "issues": [], "unverifiable_claims": []}, ensure_ascii=False)

    engine = LUNAAccuracyEngine(tmp_path, llm=llm)
    answer, report = engine.verify("احسب 7 × 8", "7 × 8 = 54", kind="math")
    assert "7 × 8 = 56" in answer
    assert report["corrected"] is True
    assert any(x["code"] == "arithmetic_autocorrected" for x in report["issues"])


def test_accuracy_engine_flags_source_contradiction_and_corrects(tmp_path, monkeypatch):
    monkeypatch.delenv("LOKY_VERIFIER_PROVIDER", raising=False)
    calls = []

    def llm(messages, task):
        calls.append(messages)
        if len(calls) == 1:
            return json.dumps({
                "score": 30,
                "claims": [{
                    "claim": "عدد الفروع 12",
                    "verdict": "contradicted",
                    "reason": "المصدر يذكر أن عددها 9",
                }],
                "issues": [],
                "missing_parts": [],
            }, ensure_ascii=False)
        return "عدد الفروع 9 وفقًا للمصدر."

    engine = LUNAAccuracyEngine(tmp_path, llm=llm)
    answer, report = engine.verify(
        "كم عدد الفروع؟",
        "عدد الفروع 12.",
        evidence="التقرير: عدد الفروع 9.",
        sources=["https://example.test/report"],
        kind="factual",
    )
    assert answer == "عدد الفروع 9 وفقًا للمصدر."
    assert report["corrected"] is True
    assert report["verification"]["contradicted_claims"] == 1
    assert len(calls) == 2


def test_accuracy_engine_does_not_treat_missing_evidence_as_false(tmp_path, monkeypatch):
    monkeypatch.delenv("LOKY_VERIFIER_PROVIDER", raising=False)

    def llm(messages, task):
        return json.dumps({
            "score": 52,
            "issues": [],
            "unverifiable_claims": ["الادعاء لم يتوفر له مصدر في هذه المحادثة."],
        }, ensure_ascii=False)

    engine = LUNAAccuracyEngine(tmp_path, llm=llm)
    original = "هذه معلومة قد تكون صحيحة لكنها غير موثقة هنا."
    answer, report = engine.verify("سؤال واقعي", original, kind="factual")
    assert answer == original
    assert report["corrected"] is False
    assert any(x["code"] == "unverifiable_claims" and x["level"] == "info"
               for x in report["issues"])


def test_accuracy_engine_repairs_python_syntax_only(tmp_path, monkeypatch):
    monkeypatch.delenv("LOKY_VERIFIER_PROVIDER", raising=False)
    calls = []
    fence = chr(96) * 3

    def llm(messages, task):
        calls.append(messages)
        if len(calls) == 1:
            return json.dumps({"score": 60, "issues": []}, ensure_ascii=False)
        return fence + "python\ndef add(a, b):\n    return a + b\n" + fence

    engine = LUNAAccuracyEngine(tmp_path, llm=llm)
    original = fence + "python\ndef add(a, b)\n    return a + b\n" + fence
    answer, report = engine.verify("راجع دالة الجمع", original, kind="code")
    assert "return a + b" in answer
    assert "python_syntax_error" not in [x["code"] for x in report["issues"]]
    assert report["corrected"] is True
    assert len(calls) == 2


def test_public_fact_questions_use_web_but_personal_context_does_not():
    assert needs_web("ما الفرق بين الذكاء الاصطناعي والتعلم الآلي؟")
    assert needs_web("هل يمكن أن يتغير المناخ خلال السنوات القادمة؟")
    assert not needs_web("هل تتذكر مشروعي؟")
    assert not needs_web("اعرض ملفاتي")


def test_sensitive_content_is_not_sent_to_verifier_or_persisted(tmp_path, monkeypatch):
    monkeypatch.delenv("LOKY_VERIFIER_PROVIDER", raising=False)
    calls = []

    def llm(messages, task):
        calls.append(task)
        return json.dumps({"score": 90, "issues": []}, ensure_ascii=False)

    engine = LUNAAccuracyEngine(tmp_path, llm=llm)
    answer, report = engine.verify(
        "كيف أتعامل مع password وAPI key؟",
        "لا تشارك كلمة المرور أو مفتاح API.",
        kind="factual",
    )
    assert answer
    assert calls == []
    assert report["verification"]["sensitive_content_withheld"] is True
    assert not (tmp_path / "quality_reports.json").exists()
