# -*- coding: utf-8 -*-
"""اختبارات قناة المزامنة الشبكية — المرحلة 2 (المواصفة 10.10).

جهازان حقيقيان على loopback: خادم رابط VEIO (بمدير دراسة حقيقي) وعميل سحب/دفع
يستدعي خادمًا آخر — نفس حمولة `veio_study_sync` وقواعد الدمج، ومصادقة توكن
وصلاحية `study:sync` يمنحها المالك صراحة. بلا Mock للخادم أو العميل أو المخزن.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "core" / "integrations"))

import loky_link as L  # noqa: E402
import study_sync_link  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

PHYSICS = ("قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع ووحدتها النيوتن. "
           "الكتلة مقدار مادة الجسم وتقاس بالكيلوجرام. الاحتكاك قوة تعاكس حركة الأجسام. " * 3)


def _seed_suite(path, device_name="جهاز"):
    suite = StudySuite(path, llm=None)
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    suite.generate_flashcards(src["id"], count=4)
    exam = (datetime.now().date() + timedelta(days=10)).isoformat()
    suite.create_study_plan("فيزياء", ["القوة", "الكتلة"], exam, minutes_per_day=45)
    suite.record_study_session("فيزياء", 30)
    return suite


@pytest.fixture()
def link_server(tmp_path):
    suite = _seed_suite(tmp_path / "server_suite")
    mgr = L.LinkManager(tmp_path, {
        "chat": lambda *a, **k: "ok",
        "facts": lambda: [],
        "add_fact": lambda f: "",
        "delete_fact": lambda k: "",
        "study_sync_export": lambda: __import__("study_sync").build_sync_payload(suite, device="لابتوب"),
        "study_sync_import": lambda payload: __import__("study_sync").import_sync_payload(suite, payload),
    }, port=0, host="127.0.0.1")
    mgr.start()
    yield mgr, suite
    mgr.stop()


def _paired_token(mgr) -> tuple[str, dict]:
    pairing = mgr.new_pairing()
    body = json.dumps({"code": pairing["code"], "device_name": "جهاز-ب"}).encode("utf-8")
    request = urllib.request.Request(f"http://127.0.0.1:{mgr._server.server_port}/v1/pair",
                                     data=body, method="POST")
    request.add_header("Content-Type", "application/json; charset=utf-8")
    with urllib.request.urlopen(request, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["token"], mgr


def test_pull_then_push_roundtrip_between_two_real_devices(link_server, tmp_path):
    mgr_a, suite_a = link_server
    token, _ = _paired_token(mgr_a)
    mgr_a.set_device_scope("جهاز-ب", "study:sync", True)
    port = mgr_a._server.server_port

    suite_b = StudySuite(tmp_path / "client_suite", llm=None)

    pulled = study_sync_link.pull_sync("127.0.0.1", port, token, suite_b)
    assert pulled["direction"] == "pull" and pulled["applied"] is True
    assert len(suite_b._rows("flashcards")) == len(suite_a._rows("flashcards")) == 4
    assert len(suite_b._rows("plans")) == len(suite_a._rows("plans")) == 1
    assert len(suite_b._rows("sessions")) == len(suite_a._rows("sessions")) == 1

    second = study_sync_link.pull_sync("127.0.0.1", port, token, suite_b)
    stats = second["entities"]["flashcards"]["stats"]
    assert stats.get("added", 0) == 0 and stats.get("took_remote", 0) == 0, \
        "سحب ثانٍ متطابق بلا ازدواج"
    assert stats.get("identical", 0) == 4
    assert len(suite_b._rows("flashcards")) == 4

    suite_b.review_flashcard(suite_b._rows("flashcards")[0]["id"], 3)
    pushed = study_sync_link.push_sync("127.0.0.1", port, token, suite_b)
    assert pushed["direction"] == "push" and pushed["applied"] is True
    local_by_id = {c["id"]: c for c in suite_a._rows("flashcards")}
    remote_card = next(c for c in suite_b._rows("flashcards") if c["id"] in local_by_id)
    assert local_by_id[remote_card["id"]]["last_reviewed_at"] == remote_card["last_reviewed_at"], \
        "الدفع أخذ الأحدث من راجع آخرًا على الخادم"
    assert suite_a._rows("flashcards")[0].get("backups") is None


def test_sync_endpoints_fail_closed_without_scope_or_auth(link_server):
    mgr_a, _ = link_server
    port = mgr_a._server.server_port
    base = f"http://127.0.0.1:{port}/v1/study/sync"

    with pytest.raises(study_sync_link.SyncLinkError, match="401"):
        study_sync_link._request("GET", base, "")

    token, _ = _paired_token(mgr_a)
    with pytest.raises(study_sync_link.SyncLinkError, match="403"):
        study_sync_link._request("GET", base, token)

    mgr_a.set_device_scope("جهاز-ب", "study:sync", True)
    assert study_sync_link._request("GET", base, token)["payload"]["sync"] == "veio_study_sync"


def test_post_invalid_payload_is_refused_honestly(link_server):
    mgr_a, suite_a = link_server
    token, _ = _paired_token(mgr_a)
    mgr_a.set_device_scope("جهاز-ب", "study:sync", True)
    before = [dict(r) for r in suite_a._rows("flashcards")]

    with pytest.raises(study_sync_link.SyncLinkError, match="400"):
        study_sync_link._request("POST",
                                 f"http://127.0.0.1:{mgr_a._server.server_port}/v1/study/sync", token,
                                 {"payload": {"sync": "veio_study_sync", "version": 99, "entities": {}}})

    assert suite_a._rows("flashcards") == before, "رفض فاسد لم يلمس البيانات"


def test_endpoints_unavailable_without_study_handlers(tmp_path):
    mgr = L.LinkManager(tmp_path, {"chat": lambda *a, **k: "ok"}, port=0, host="127.0.0.1")
    mgr.start()
    try:
        pairing = mgr.new_pairing()
        body = json.dumps({"code": pairing["code"], "device_name": "جهاز-ج"}).encode("utf-8")
        request = urllib.request.Request(f"http://127.0.0.1:{mgr._server.server_port}/v1/pair",
                                         data=body, method="POST")
        with urllib.request.urlopen(request, timeout=10) as response:
            token = json.loads(response.read().decode("utf-8"))["token"]
        mgr.set_device_scope("جهاز-ج", "study:sync", True)
        with pytest.raises(study_sync_link.SyncLinkError, match="503"):
            study_sync_link._request("GET",
                                     f"http://127.0.0.1:{mgr._server.server_port}/v1/study/sync", token)
    finally:
        mgr.stop()


def test_unreachable_host_fails_honestly(tmp_path):
    suite = StudySuite(tmp_path / "lonely", llm=None)
    with pytest.raises(study_sync_link.SyncLinkError):
        study_sync_link.pull_sync("127.0.0.1", 59999, "token-not-real", suite)
