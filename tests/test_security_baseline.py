# -*- coding: utf-8 -*-
"""اختبارات خط الأساس الأمني + استرجاع الأدلة السابقة في البحث العميق."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "modules" / "core"))
sys.path.insert(0, str(REPO / "tools"))

from security_baseline import check, scan  # noqa: E402


class _FakeWeb:
    def _log(self, *a, **k):
        pass


# ---------------------------------------------------------- خط الأساس الأمني
def test_scan_detects_planted_secret_in_temp_repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "cfg.py").write_text(
        'API_KEY = "sk-abcdefghijklmnopqrstuvwxyz123456"\n', encoding="utf-8")
    git_init = subprocess.run(["git", "init", "-q", str(tmp_path)], capture_output=True)
    if git_init.returncode != 0:
        pytest.skip("git غير متاح في البيئة")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], capture_output=True, check=True)
    findings = scan(tmp_path)
    assert any(f["file"].endswith("cfg.py") and f["pattern"] == "openai_like_key"
               for f in findings)
    for f in findings:
        assert "sk-abc" not in f["context"]


def test_check_fails_only_on_new_findings(tmp_path):
    (tmp_path / "a.py").write_text(
        'token = "ghp_abcdefghijklmnopqrstuvwxyz1234567890"\n', encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(tmp_path)], capture_output=True)
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], capture_output=True, check=True)
    baseline = tmp_path / "baseline.json"
    first = check(baseline, repo=tmp_path)
    assert first["status"] == "fail" and first["new_findings"]
    baseline.write_text(json.dumps(
        {"version": 1, "findings": first["new_findings"]}, ensure_ascii=False), encoding="utf-8")
    second = check(baseline, repo=tmp_path)
    assert second["status"] == "ok" and second["new_findings"] == []

    (tmp_path / "b.py").write_text('AWS = "AKIAIOSFODNN7EXAMPLEKEY"\n', encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], capture_output=True, check=True)
    third = check(baseline, repo=tmp_path)
    assert third["status"] == "fail" and third["new_findings"]


def test_repo_has_no_new_secrets_against_committed_baseline():
    from security_baseline import REPO as TOOL_REPO
    baseline = TOOL_REPO / "data" / "catalogs" / "LOKY_SECURITY_BASELINE.json"
    assert baseline.is_file(), "خط الأساس الملتزم مفقود — شغّل tools/security_baseline.py --write-baseline"
    result = check(baseline, repo=TOOL_REPO)
    assert result["status"] == "ok", (
        "أسرار جديدة مكتشفة: "
        + str([(f["file"], f["pattern"]) for f in result["new_findings"][:5]]))


# --------------------------------------- استرجاع الأدلة السابقة في التقرير
def _evidence(url, title):
    return {"url": url, "title": title, "domain": "example.org",
            "published_at": "2026-01-15", "fetched": True, "providers": ["gemini"]}


def test_run_reports_previous_session_evidence_when_no_fresh_results(tmp_path, monkeypatch):
    from loky_deep_research import DeepResearchEngine
    path = tmp_path / "evidence_index.json"
    engine = DeepResearchEngine(_FakeWeb(), index_path=path)
    engine.persist_evidence_index("أخبار أسعار القهوة اليوم", [_evidence("https://example.org/a", "تقرير القهوة")])

    class NoResultsWeb(_FakeWeb):
        def search(self, *a, **k):
            return [], {"x": "no results"}

    engine.web = NoResultsWeb()
    monkeypatch.setattr(DeepResearchEngine, "plan_queries", lambda self, q: [q])
    monkeypatch.setattr(DeepResearchEngine, "collect_search_results", lambda self, q: ([], {}))
    out = engine.run("أخبار أسعار القهوة اليوم")
    assert "أدلة من جلسات سابقة" in out
    assert "https://example.org/a" in out
    assert "لم تُجلب من جديد" in out


def test_run_without_index_keeps_old_shape(tmp_path, monkeypatch):
    from loky_deep_research import DeepResearchEngine
    engine = DeepResearchEngine(_FakeWeb())
    monkeypatch.setattr(DeepResearchEngine, "plan_queries", lambda self, q: [q])
    monkeypatch.setattr(DeepResearchEngine, "collect_search_results", lambda self, q: ([], {}))
    out = engine.run("سؤال بحث")
    assert out.startswith("لم أعثر على نتائج كافية للبحث.")
    assert "أدلة من جلسات سابقة" not in out
