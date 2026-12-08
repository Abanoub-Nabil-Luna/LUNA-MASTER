from __future__ import annotations

import pytest

from luna_control_tower.db import connect, initialize
from luna_control_tower.policy import validate_handoff
from luna_control_tower.services import (
    add_project, add_task, dashboard, list_providers, prepare_handoff,
    record_response, set_provider_state, set_task_status,
)


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "test.sqlite3"
    initialize(path)
    return str(path)


def test_database_initializes_and_seeds_disabled_providers(database):
    providers = list_providers(database)
    assert len(providers) >= 5
    assert all(p["enabled"] == 0 for p in providers)
    with connect(database) as db:
        assert db.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_project_task_workflow_and_state_machine(database):
    project_id = add_project(database, "LUNA Control Tower")
    task_id = add_task(database, project_id, "Build core")
    set_task_status(database, task_id, "READY")
    set_task_status(database, task_id, "IN_PROGRESS")
    assert dashboard(database)["open_tasks"] == 1
    with pytest.raises(ValueError):
        set_task_status(database, task_id, "DONE")


def test_provider_cannot_be_enabled_until_eligibility_and_quota_confirmed(database):
    provider_id = list_providers(database)[0]["id"]
    with pytest.raises(ValueError):
        set_provider_state(database, provider_id, enabled=True,
                           eligibility_state="UNVERIFIED", quota_state="AVAILABLE")
    set_provider_state(database, provider_id, enabled=True,
                       eligibility_state="CONFIRMED", quota_state="AVAILABLE")
    assert next(p for p in list_providers(database) if p["id"] == provider_id)["enabled"] == 1


def test_handoff_blocks_sensitive_data(database):
    provider = {"enabled": 1, "eligibility_state": "CONFIRMED", "quota_state": "AVAILABLE"}
    for classification in ("CONFIDENTIAL", "SECRET"):
        result = validate_handoff(provider=provider, classification=classification, prompt="hello")
        assert result.allowed is False


def test_handoff_blocks_secrets_and_internal_without_approval(database):
    provider = {"enabled": 1, "eligibility_state": "CONFIRMED", "quota_state": "AVAILABLE"}
    assert not validate_handoff(provider=provider, classification="PUBLIC",
                                prompt="api_key=abcdefgh123456").allowed
    assert not validate_handoff(provider=provider, classification="INTERNAL",
                                prompt="internal plan").allowed
    assert validate_handoff(provider=provider, classification="INTERNAL",
                             prompt="internal plan", external_approval=True).allowed


def test_handoff_requires_provider_enabled_and_eligible(database):
    project_id = add_project(database, "Project")
    task_id = add_task(database, project_id, "Task")
    provider_id = list_providers(database)[0]["id"]
    with pytest.raises(PermissionError):
        prepare_handoff(database, task_id, provider_id, "PUBLIC", "Review this public prompt")
    set_provider_state(database, provider_id, enabled=True,
                       eligibility_state="CONFIRMED", quota_state="LOW")
    handoff_id, prompt_hash = prepare_handoff(
        database, task_id, provider_id, "PUBLIC", "Review this public prompt"
    )
    assert len(prompt_hash) == 64
    artifact_id = record_response(database, handoff_id, "Review complete")
    assert artifact_id
    assert dashboard(database)["pending_handoffs"] == 0


def test_handoff_rejects_unknown_task(database):
    provider_id = list_providers(database)[0]["id"]
    with pytest.raises(ValueError):
        prepare_handoff(database, "missing-task", provider_id, "PUBLIC", "Prompt")



def test_verified_guardian_consent_state_can_be_used(database):
    provider_id = list_providers(database)[0]["id"]
    set_provider_state(database, provider_id, enabled=True,
                       eligibility_state="PARENTAL_CONSENT_CONFIRMED",
                       quota_state="AVAILABLE")
    provider = next(p for p in list_providers(database) if p["id"] == provider_id)
    decision = validate_handoff(provider=provider, classification="PUBLIC", prompt="Public request")
    assert decision.allowed


def test_blocked_handoff_is_kept_in_audit_log(database):
    from luna_control_tower.services import audit_events
    project_id = add_project(database, "Audit project")
    task_id = add_task(database, project_id, "Blocked handoff task")
    provider_id = list_providers(database)[0]["id"]
    with pytest.raises(PermissionError):
        prepare_handoff(database, task_id, provider_id, "PUBLIC", "Public request")
    events = audit_events(database)
    assert any(event["action"] == "HANDOFF_BLOCKED" for event in events)


def test_review_and_usage_ledger(database):
    from luna_control_tower.services import add_review, list_reviews, list_usage, record_usage
    project_id = add_project(database, "Review project")
    task_id = add_task(database, project_id, "Review task")
    provider_id = list_providers(database)[0]["id"]
    review_id = add_review(database, task_id, "Independent reviewer", "APPROVED", "Looks good")
    usage_id = record_usage(database, provider_id, "requests", 2, "calls", period_label="2026-11")
    assert any(row["id"] == review_id for row in list_reviews(database))
    assert any(row["id"] == usage_id for row in list_usage(database))
