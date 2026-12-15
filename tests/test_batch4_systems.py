# -*- coding: utf-8 -*-
"""دفعة 4 — فهرسة أدلة دائمة، ربط تصحيحات بالذاكرة الحية، محاكي قرارات، تحليل صور محلي."""
from __future__ import annotations

import json
import struct
import sys
import zlib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "modules" / "core"))
sys.path.insert(0, str(REPO / "modules" / "core" / "features"))
sys.path.insert(0, str(REPO / "modules" / "core" / "agents"))

from loky_deep_research import DeepResearchEngine  # noqa: E402
from loky_extra_hub import ExtraHubServices  # noqa: E402
from loky_decision_simulator import DecisionSimulator, DecisionSimulatorError  # noqa: E402
from loky_computer_agent import LocalVision, analyze_image_bytes  # noqa: E402


class _FakeWeb:
    def _log(self, *a, **k):
        pass


# --------------------------------------------------- فهرس أدلة دائم عبر الجلسات
def _evidence(url, title, providers=("gemini",), fetched=True):
    return {"url": url, "title": title, "domain": "example.org",
            "published_at": "2026-01-15", "fetched": fetched, "providers": list(providers)}


def test_persist_and_recall_evidence_across_sessions(tmp_path):
    path = tmp_path / "evidence_index.json"
    first = DeepResearchEngine(_FakeWeb(), index_path=path)
    res = first.persist_evidence_index("أسعار القهوة", [_evidence("https://example.org/a", "تقرير القهوة")])
    assert res["status"] == "ok" and res["added"] == 1 and res["stored"] == 1

    second = DeepResearchEngine(_FakeWeb(), index_path=path)
    res = second.persist_evidence_index("أسعار الشاي", [_evidence("https://example.org/a", "تقرير القهوة 2026"),
                                                       _evidence("https://example.org/b", "تقرير الشاي")])
    assert res["status"] == "ok" and res["added"] == 1 and res["updated"] == 1 and res["stored"] == 2

    hits = second.recall_evidence("قهوة")
    assert len(hits) == 1
    assert hits[0]["url"] == "https://example.org/a"
    assert set(hits[0]["topics"]) == {"أسعار القهوة", "أسعار الشاي"}

    assert second.recall_evidence("موضوع غير موجود إطلاقًا") == []
    assert DeepResearchEngine(_FakeWeb()).recall_evidence("أي شيء") == []


def test_persist_dedups_canonical_urls_and_writes_atomically(tmp_path):
    path = tmp_path / "evidence_index.json"
    engine = DeepResearchEngine(_FakeWeb(), index_path=path)
    res = engine.persist_evidence_index("موضوع", [
        _evidence("https://example.org/page?utm_source=x", "أ"),
        _evidence("https://example.org/page", "أ"),
    ])
    assert res["added"] == 1
    store = json.loads(path.read_text(encoding="utf-8"))
    assert len(store["entries"]) == 1


def test_persist_without_path_is_honest(tmp_path):
    engine = DeepResearchEngine(_FakeWeb())
    res = engine.persist_evidence_index("موضوع", [_evidence("https://example.org/a", "أ")])
    assert res["status"] == "no_index_path"


# ------------------------------------------------- ربط التصحيحات بالذاكرة الحية
def test_teach_correction_writes_into_live_semantic_memory(tmp_path):
    from loky_memory_plus import SemanticMemory
    memory = SemanticMemory(tmp_path / "mem")
    hub = ExtraHubServices(tmp_path)
    assert hub.correction_stats()["memory_bound"] is False
    hub.bind_semantic_memory(memory)
    assert hub.correction_stats()["memory_bound"] is True

    res = hub.teach_correction('اقفل الملف', 'اقفل الملف المطلوب')
    assert res["status"] == "ok"
    assert res["memory_write"]["status"] == "ok"
    hits = memory.search('اقفل الملف المطلوب', limit=5)
    assert any('تصحيح من المستخدم' in it.get('text', '') for it in hits)


def test_teach_correction_secret_refusal_never_touches_memory(tmp_path):
    from loky_memory_plus import SemanticMemory
    memory = SemanticMemory(tmp_path / "mem")
    hub = ExtraHubServices(tmp_path)
    hub.bind_semantic_memory(memory)
    res = hub.teach_correction('المفتاح هو sk-abcdefghijklmnopqrst', 'المفتاح الجديد sk-abcdefghijklmnopqrst')
    assert res["status"] == "error_possibly_secret"
    assert "memory_write" not in res
    assert memory.stats()["total"] == 0


# --------------------------------------------------------- محاكي القرارات 039/023
def _scenario(name, values, cost=0.0, notes=""):
    p = round(1.0 / len(values), 6)
    probs = [p] * (len(values) - 1) + [round(1.0 - p * (len(values) - 1), 6)]
    return {"name": name,
            "outcomes": [{"value": v, "probability": prob, "label": f"نتيجة {i}"}
                         for i, (v, prob) in enumerate(zip(values, probs), 1)],
            "cost": cost, "notes": notes}


def test_simulator_ranks_by_expected_value_and_reports_risk():
    sim = DecisionSimulator()
    sim.add_scenario(**_scenario("آمن", [90, 110]))
    sim.add_scenario(**_scenario("مخاطرة", [0, 300], cost=0.0))
    res = sim.simulate()
    assert res["ranking"][0] == "مخاطرة"  # EV 150 > 100
    by_name = {s["name"]: s for s in res["scenarios"]}
    assert by_name["آمن"]["std_dev"] < by_name["مخاطرة"]["std_dev"]
    assert by_name["مخاطرة"]["best_case"]["value"] == 300
    assert by_name["مخاطرة"]["worst_case"]["value"] == 0
    assert "التقديرات" in res["recommendation_note"]


def test_simulator_risk_of_loss_and_risk_flags():
    sim = DecisionSimulator()
    sim.add_scenario(**_scenario("هش", [-50, 250], cost=0.0, notes="استثمار أسهم"))
    sim.add_scenario(**_scenario("ثابت", [95, 105], cost=0.0))
    res = sim.simulate()
    by_name = {s["name"]: s for s in res["scenarios"]}
    assert by_name["هش"]["risk_of_loss"] == pytest.approx(0.5)
    assert by_name["ثابت"]["risk_of_loss"] == 0.0
    assert any("مالي" in flag for flag in by_name["هش"]["risk_flags"])


def test_simulator_validation_is_strict_and_honest():
    sim = DecisionSimulator()
    with pytest.raises(DecisionSimulatorError):
        sim.add_scenario("بدون نتائج", [])
    with pytest.raises(DecisionSimulatorError):
        sim.add_scenario("احتمالات خاطئة", [{"value": 1, "probability": 0.4},
                                            {"value": 2, "probability": 0.4}])
    with pytest.raises(DecisionSimulatorError):
        sim.add_scenario("احتمال خارج النطاق", [{"value": 1, "probability": 1.5},
                                                {"value": 2, "probability": -0.5}])
    sim.add_scenario("واحد", [{"value": 1, "probability": 1.0}])
    with pytest.raises(DecisionSimulatorError):
        sim.simulate()


# ------------------------------------------------------ تحليل صور محلي بلا مفتاح
def _png_bytes(width, height, pixel_fn):
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw.extend(pixel_fn(x, y))
    def chunk(ctype, payload):
        return (struct.pack(">I", len(payload)) + ctype + payload
                + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b""))


def test_local_png_analysis_full():
    data = _png_bytes(60, 40, lambda x, y: (250, 250, 245) if x < 30 else (10, 10, 15))
    res = analyze_image_bytes(data)
    assert res["format"] == "png" and res["width"] == 60 and res["height"] == 40
    assert res["analysis"] == "full"
    assert 0.3 < res["avg_luma"] < 0.8
    assert res["dominant_colors"][0]["share"] == pytest.approx(0.5, abs=0.05)
    assert "لا فهم دلالي" in res["note"]


def test_local_jpeg_dimensions_only_and_unknown():
    jpeg = b"\xff\xd8" + b"\xff\xc0" + struct.pack(">HBHH", 17, 0, 240, 320) + b"\x00" * 20
    res = analyze_image_bytes(jpeg)
    assert res["format"] == "jpeg" and res["width"] == 320 and res["height"] == 240
    assert res["analysis"] == "dimensions_only"
    assert analyze_image_bytes(b"not an image")["format"] == "unknown"


def test_local_vision_text_describes_limits():
    data = _png_bytes(20, 20, lambda x, y: (200, 30, 30))
    text = LocalVision()("system", "USER QUESTION: ايه اللي في الصورة", data, json_mode=False)
    assert "بدون مفتاح" in text
    assert "20×20" in text
