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


# ------------------------------------------------- تحليل حاوية فيديو (media_studio)
def _box(fourcc: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", 8 + len(payload)) + fourcc + payload


def _mp4_bytes() -> bytes:
    mvhd = _box(b"mvhd", bytes([0, 0, 0, 0]) + struct.pack(">IIII", 0, 0, 1000, 65_000) + b"\x00" * 80)
    tkhd_body = (bytes([0, 0, 0, 0]) + struct.pack(">IIII", 0, 0, 1, 65_000)
                 + b"\x00" * 8 + struct.pack(">HHHH", 0, 0, 0, 0) + b"\x00" * 36)
    tkhd = _box(b"tkhd", tkhd_body + struct.pack(">II", int(1920 * 65536), int(1080 * 65536)))
    stsd_entry = struct.pack(">I", 30) + b"avc1" + b"\x00" * 22
    stsd = _box(b"stsd", bytes([0, 0, 0, 0]) + struct.pack(">I", 1) + stsd_entry)
    stbl = _box(b"stbl", stsd)
    minf = _box(b"minf", stbl)
    mdia = _box(b"mdia", minf)
    trak = _box(b"trak", tkhd + mdia)
    moov = _box(b"moov", mvhd + trak)
    return _box(b"ftyp", b"isom" + struct.pack(">I", 512) + b"isomiso2mp41") + moov


def test_analyze_video_container_mp4(tmp_path):
    from loky_media_study_tools import MediaStudyError, analyze_video_file
    path = tmp_path / "clip.mp4"
    path.write_bytes(_mp4_bytes())
    res = analyze_video_file(path)
    assert res["format"] == "mp4-container"
    assert res["duration_seconds"] == pytest.approx(65.0)
    assert res["width"] == 1920 and res["height"] == 1080
    assert {"fourcc": "avc1", "label": "H.264"} in res["codecs"]
    assert res["analysis"] == "container_only"
    assert "FFmpeg" in res["note"]


def test_analyze_video_rejects_unknown_container(tmp_path):
    from loky_media_study_tools import MediaStudyError, analyze_video_file
    path = tmp_path / "clip.mkv"
    path.write_bytes(b"\x1a\x45\xdf\xa3" + b"\x00" * 64)
    with pytest.raises(MediaStudyError):
        analyze_video_file(path)
    with pytest.raises(MediaStudyError):
        analyze_video_file(tmp_path / "missing.mp4")


# ------------------------------------- usage وتكلفة تقديرية (ai_model_intelligence)
class _FakePost:
    def __init__(self, data):
        self.data = data
        self.calls = 0

    def __call__(self, url, payload, headers):
        self.calls += 1
        return dict(self.data)


def _router_with_post(tmp_path, monkeypatch, data):
    import lok_model_router as mod
    router = mod.ModelRouter(provider="openai", model="gpt-test")
    fake = _FakePost(data)
    monkeypatch.setattr(router, "_post_json", fake)
    monkeypatch.setenv("LOKY_MODEL_PRICES", str(tmp_path / "prices.json"))
    return router, fake


def test_usage_recorded_from_openai_compatible_response(tmp_path, monkeypatch):
    import lok_model_router as mod
    router, fake = _router_with_post(tmp_path, monkeypatch, {
        "choices": [{"message": {"content": "تمام"}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 120, "completion_tokens": 30},
    })
    out = router._request("openai", "gpt-test", "https://api.test/v1", "k",
                          [{"role": "user", "content": "سلام"}], 0.2, 64)
    assert out == "تمام"
    assert router.last_usage == {"provider": "openai", "model": "gpt-test",
                                 "input_tokens": 120, "output_tokens": 30}
    summary = router.last_call_summary()
    assert summary["usage"]["input_tokens"] == 120


def test_cost_estimation_only_with_declared_price(tmp_path, monkeypatch):
    import lok_model_router as mod
    router, _ = _router_with_post(tmp_path, monkeypatch, {
        "choices": [{"message": {"content": "تمام"}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 1_000_000},
    })
    router._request("openai", "gpt-test", "https://api.test/v1", "k",
                    [{"role": "user", "content": "سلام"}], 0.2, 64)
    res = router.estimate_last_cost()
    assert res["status"] == "no_price" and "usage" in res
    (tmp_path / "prices.json").write_text(json.dumps({
        "prices": {"openai": {"gpt-test": {"input": 1.0, "output": 2.0}}}}), encoding="utf-8")
    res = router.estimate_last_cost()
    assert res["status"] == "ok" and res["cost_usd"] == pytest.approx(3.0)
    assert res["approximate"] is True

    router.last_usage = {"provider": "ollama", "model": "llama", "input_tokens": 10, "output_tokens": 5}
    assert router.estimate_last_cost()["cost_usd"] == 0.0

    router.last_usage = None
    assert router.estimate_last_cost()["status"] == "no_usage"


def test_usage_from_ollama_and_gemini_shapes():
    import lok_model_router as mod
    router = mod.ModelRouter(provider="ollama", model="llama")
    router._record_usage("ollama", "llama", {"message": {"content": "أهلاً"},
                                             "prompt_eval_count": 12, "eval_count": 7})
    assert router.last_usage["output_tokens"] == 7
    router._record_usage("gemini", "gemini-x", {"candidates": [],
                                                "usageMetadata": {"promptTokenCount": 9,
                                                                  "candidatesTokenCount": 4}})
    assert router.last_usage == {"provider": "gemini", "model": "gemini-x",
                                 "input_tokens": 9, "output_tokens": 4}
    router._record_usage("groq", "m", {"choices": []})
    assert router.last_usage is None
