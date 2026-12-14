# -*- coding: utf-8 -*-
"""اختبارات التحكم في صلاحيات مزامنة الدراسة عبر المسار الحقيقي (وضع المعلم/المالك).

أوامر عربية → موجّه الأوامر الحقيقي (study_harness) → عامل خلفي → LinkManager
حقيقي بملف أجهزة فعلي — بلا Mock. الصلاحية study:sync ليست من الافتراضيات
ويمنحها المالك لجهازه الآخر فقط (المواصفة 10.10).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "core" / "integrations"))

import loky_link as L  # noqa: E402
import study_harness as h  # noqa: E402


@pytest.fixture()
def app_with_link(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    link = L.LinkManager(tmp_path, {"chat": lambda *a, **k: "ok"}, port=0, host="127.0.0.1")
    ns["LINK"] = link
    pairing = link.new_pairing()
    token, device = link._pair_with(pairing["code"], "تابلت")
    return ns, log, link, device["name"]


def _run(ns, log, command):
    for key in ("launched", "results", "errors", "chat"):
        log[key].clear()
    return ns["handle_media_study_command"](command)


def test_devices_list_shows_paired_device_without_sync_scope(app_with_link):
    ns, log, link, name = app_with_link
    assert _run(ns, log, "أجهزة الرابط")
    assert log["launched"][-1][0] == "sync_devices_list" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "تابلت" in text and "غير مفعّلة" in text and "بنداء صريح" in text


def test_grant_then_revoke_sync_scope_via_commands(app_with_link):
    ns, log, link, name = app_with_link
    assert _run(ns, log, f"اسمح لجهاز {name} بالمزامنة")
    assert log["launched"][-1][0] == "sync_scope_grant" and not log["errors"]
    assert "study:sync" in str(log["results"][-1][1])
    assert "study:sync" in next(d for d in link.devices() if d["name"] == name)["scopes"]

    assert _run(ns, log, f"أوقف مزامنة جهاز {name}")
    assert log["launched"][-1][0] == "sync_scope_revoke" and not log["errors"]
    assert "study:sync" not in next(d for d in link.devices() if d["name"] == name)["scopes"]
    assert len(link.devices()) == 1, "سحب الصلاحية ليس إلغاء اقتران"


def test_alternate_command_forms_route_the_same(app_with_link):
    ns, log, link, name = app_with_link
    assert _run(ns, log, f"فعّل مزامنة جهاز {name}")
    assert log["launched"][-1][0] == "sync_scope_grant"
    assert _run(ns, log, f"اسحب صلاحية المزامنة من جهاز {name}")
    assert log["launched"][-1][0] == "sync_scope_revoke"
    assert not log["errors"]


def test_unknown_device_fails_honestly(app_with_link):
    ns, log, link, name = app_with_link
    assert _run(ns, log, "اسمح لجهاز غير-موجود بالمزامنة")
    assert log["errors"], "جهاز غير مربوط يُرفض بصدق"
    assert "لم أجد الجهاز" in str(log["errors"][-1][1])


def test_devices_list_empty_state_guides_to_pairing(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns["LINK"] = L.LinkManager(tmp_path, {"chat": lambda *a, **k: "ok"}, port=0, host="127.0.0.1")
    assert _run(ns, log, "أجهزة الرابط")
    assert not log["errors"]
    assert "مفيش أجهزة مربوطة" in str(log["results"][-1][1])
