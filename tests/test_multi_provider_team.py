from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))
sys.path.insert(0, str(ROOT / "modules" / "core" / "agents"))

from luna_multi_provider_team import (  # noqa: E402
    DEFAULT_ROLES,
    MultiProviderTeam,
    MultiProviderTeamError,
    providers_with_credentials,
    purpose_provider,
    task_provider_map,
)


class FakeRouter:
    """موجّه مزيف بعقد complete/is_ready الحقيقي — بلا شبكة ولا مفاتيح."""

    provider = "gemini"
    fallbacks = []
    KEY_ENVS = {"groq": "GROQ_API_KEY", "deepseek": "DEEPSEEK_API_KEY"}

    def __init__(self, fail_purposes=(), replies=None):
        self.fail_purposes = set(fail_purposes)
        self.replies = dict(replies or {})
        self.calls = []

    def api_key(self, provider=None):
        return "test-key"

    def is_ready(self, purpose=None, *, allow_cloud=True):
        if not allow_cloud:
            return False
        return purpose not in self.fail_purposes

    def complete(self, messages, *, temperature=0.7, max_tokens=2048,
                 purpose="chat", allow_cloud=True):
        self.calls.append(purpose)
        if purpose in self.fail_purposes:
            raise RuntimeError("provider down")
        return self.replies.get(purpose, "مسودة " + str(purpose))


def test_task_provider_map_reads_env(monkeypatch):
    monkeypatch.delenv("LOKY_TASK_PROVIDER_MAP", raising=False)
    assert task_provider_map() == {}
    monkeypatch.setenv("LOKY_TASK_PROVIDER_MAP", json.dumps(
        {"team_researcher": "gemini", "team_analyst": "groq"}))
    assert task_provider_map()["team_analyst"] == "groq"
    assert purpose_provider("team_analyst", FakeRouter()) == "groq"
    assert purpose_provider("team_web", FakeRouter()) == "gemini"  # fallback للمسار الأساسي


def test_providers_with_credentials_uses_env_only(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    router = FakeRouter()
    assert "gemini" in providers_with_credentials(router)
    monkeypatch.setenv("GROQ_API_KEY", "k")
    assert "groq" in providers_with_credentials(router)


def test_no_ready_provider_reports_unavailable_honestly():
    router = FakeRouter(fail_purposes={"team_researcher", "team_analyst"})
    team = MultiProviderTeam(router)
    report = team.run_roundtable("مهمة")
    assert report["status"] == "unavailable"
    assert report["drafts"] == [] and report["synthesis"] == ""


def test_privacy_mode_blocks_all_cloud_paths():
    router = FakeRouter()
    team = MultiProviderTeam(router, allow_cloud_fn=lambda: False)
    report = team.run_roundtable("مهمة")
    assert report["status"] == "unavailable"
    assert report["providers_used"] == []


def test_single_path_honest_note_without_provider_map(monkeypatch):
    monkeypatch.delenv("LOKY_TASK_PROVIDER_MAP", raising=False)
    router = FakeRouter(replies={"team_researcher": "مسودة بحث",
                                 "team_analyst": "مسودة تحليل",
                                 "team_synthesis": "الإجابة النهائية"})
    report = MultiProviderTeam(router).run_roundtable("مهمة موحدة")
    assert report["status"] == "single_path"
    assert "LOKY_TASK_PROVIDER_MAP" in report["note"]
    assert report["synthesis"] == "الإجابة النهائية"
    assert report["providers_used"] == ["gemini"]


def test_multi_provider_distribution_and_conflict_detection(monkeypatch):
    monkeypatch.setenv("LOKY_TASK_PROVIDER_MAP", json.dumps({
        "team_researcher": "gemini", "team_analyst": "groq",
        "team_synthesis": "gemini"}))
    router = FakeRouter(replies={
        "team_researcher": "سعر السهم المتوقع 100 دولار في الربع القادم",
        "team_analyst": "سعر السهم المتوقع 200 دولار في الربع القادم",
        "team_synthesis": "تعارض في السعر: 100 مقابل 200"})
    report = MultiProviderTeam(router).run_roundtable("قيمة السهم")
    assert report["status"] == "multi_provider"
    assert set(report["providers_used"]) == {"gemini", "groq"}
    assert len(report["conflicts"]) >= 1
    assert report["synthesis"].startswith("تعارض")


def test_failed_role_does_not_abort_the_rest(monkeypatch):
    monkeypatch.setenv("LOKY_TASK_PROVIDER_MAP", json.dumps({
        "team_researcher": "gemini", "team_analyst": "groq",
        "team_synthesis": "gemini"}))
    router = FakeRouter(fail_purposes={"team_analyst"}, replies={
        "team_researcher": "مسودة سليمة", "team_synthesis": "نتيجة نهائية"})
    report = MultiProviderTeam(router).run_roundtable("مهمة فيها فشل")
    by_role = {d["role"]: d for d in report["drafts"]}
    assert by_role["analyst"]["status"] == "error"
    assert by_role["analyst"]["error"] == "RuntimeError"
    assert by_role["researcher"]["status"] == "ok"
    assert report["synthesis"] == "نتيجة نهائية"


def test_invalid_role_rejected_before_any_call():
    router = FakeRouter()
    team = MultiProviderTeam(router)
    with pytest.raises(MultiProviderTeamError):
        team.run_roundtable("مهمة", roles=("hacker",))


def test_availability_reports_each_role_provider(monkeypatch):
    monkeypatch.delenv("LOKY_TASK_PROVIDER_MAP", raising=False)
    report = MultiProviderTeam(FakeRouter()).availability()
    assert len(report["roles"]) == 5
    assert all(r["provider"] == "gemini" for r in report["roles"])
    assert report["credentialled_providers"] == ["gemini"]
