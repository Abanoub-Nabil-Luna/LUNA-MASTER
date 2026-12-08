from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from .db import connect
from .policy import validate_handoff

TASK_TRANSITIONS = {
    "BACKLOG": {"READY", "CANCELLED"},
    "READY": {"IN_PROGRESS", "BLOCKED", "CANCELLED"},
    "IN_PROGRESS": {"IN_REVIEW", "BLOCKED", "CANCELLED"},
    "IN_REVIEW": {"IN_PROGRESS", "DONE", "BLOCKED"},
    "BLOCKED": {"READY", "IN_PROGRESS", "CANCELLED"},
    "DONE": set(),
    "CANCELLED": set(),
}

DEFAULT_PROVIDERS = [
    ("ChatGPT", "Technical Director / Coordinator"),
    ("Claude", "UI/UX & Product Analyst"),
    ("Gemini", "Multimodal / Visual Reviewer"),
    ("GitHub Copilot Free", "In-IDE Coding Assistant"),
    ("DeepSeek", "Algorithm & Code Reviewer"),
    ("Grok", "Research & Market Intelligence"),
    ("Mistral", "Alternate Reviewer"),
    ("Codex", "Optional Coding Agent"),
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id() -> str:
    return str(uuid.uuid4())


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def audit(
    db: sqlite3.Connection,
    action: str,
    entity_type: str,
    entity_id: str,
    *,
    actor: str = "FOUNDER",
    details: dict[str, Any] | None = None,
) -> None:
    db.execute(
        """INSERT INTO audit_log(actor, action, entity_type, entity_id, details_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (actor, action, entity_type, entity_id,
         json.dumps(details or {}, ensure_ascii=False, sort_keys=True), now()),
    )


def seed_providers(db: sqlite3.Connection) -> None:
    stamp = now()
    for name, role in DEFAULT_PROVIDERS:
        db.execute(
            """INSERT OR IGNORE INTO providers(name, role, enabled, eligibility_state,
               quota_state, notes, created_at, updated_at)
               VALUES (?, ?, 0, 'UNVERIFIED', 'UNKNOWN', '', ?, ?)""",
            (name, role, stamp, stamp),
        )


def add_project(db_path: str, name: str, description: str = "") -> str:
    project_id = new_id()
    stamp = now()
    with connect(db_path) as db:
        db.execute(
            "INSERT INTO projects(id, name, description, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (project_id, name.strip(), description.strip(), stamp, stamp),
        )
        audit(db, "PROJECT_CREATED", "project", project_id, details={"name": name.strip()})
    return project_id


def list_projects(db_path: str) -> list[dict]:
    with connect(db_path) as db:
        return [dict(row) for row in db.execute("SELECT * FROM projects ORDER BY created_at")]


def add_task(
    db_path: str, project_id: str, title: str, description: str = "",
    priority: str = "MEDIUM", assignee: str = "",
) -> str:
    task_id = new_id()
    stamp = now()
    priority = priority.upper()
    if priority not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
        raise ValueError("Invalid priority.")
    with connect(db_path) as db:
        project = db.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not project:
            raise ValueError("Project not found.")
        db.execute(
            """INSERT INTO tasks(id, project_id, title, description, priority, assignee,
               created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (task_id, project_id, title.strip(), description.strip(), priority,
             assignee.strip(), stamp, stamp),
        )
        audit(db, "TASK_CREATED", "task", task_id, details={"title": title.strip()})
    return task_id


def list_tasks(db_path: str, project_id: str | None = None) -> list[dict]:
    query = """SELECT t.*, p.name AS project_name FROM tasks t
               JOIN projects p ON p.id = t.project_id"""
    params: tuple = ()
    if project_id:
        query += " WHERE t.project_id = ?"
        params = (project_id,)
    query += " ORDER BY CASE t.priority WHEN 'CRITICAL' THEN 0 WHEN 'HIGH' THEN 1 "
    query += "WHEN 'MEDIUM' THEN 2 ELSE 3 END, t.created_at"
    with connect(db_path) as db:
        return [dict(row) for row in db.execute(query, params)]


def set_task_status(db_path: str, task_id: str, new_status: str) -> None:
    target = new_status.upper()
    with connect(db_path) as db:
        row = db.execute("SELECT status FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not row:
            raise ValueError("Task not found.")
        current = row["status"]
        if target not in TASK_TRANSITIONS[current]:
            raise ValueError(f"Transition {current} -> {target} is not allowed.")
        db.execute("UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                   (target, now(), task_id))
        audit(db, "TASK_STATUS_CHANGED", "task", task_id,
              details={"from": current, "to": target})


def list_providers(db_path: str) -> list[dict]:
    with connect(db_path) as db:
        return [dict(row) for row in db.execute("SELECT * FROM providers ORDER BY id")]


def set_provider_state(
    db_path: str, provider_id: int, *, enabled: bool,
    eligibility_state: str, quota_state: str, notes: str = "",
) -> None:
    eligibility = eligibility_state.upper()
    quota = quota_state.upper()
    allowed_eligibility = {
        "UNVERIFIED", "CONFIRMED", "PARENTAL_CONSENT_CONFIRMED",
        "AGE_AND_FEATURE_ELIGIBILITY_CONFIRMED", "FREE_PLAN_VERIFIED",
    }
    allowed_quota = {"UNKNOWN", "AVAILABLE", "LOW", "EXHAUSTED", "COOLDOWN", "NOT_APPLICABLE"}
    confirmed_states = {
        "CONFIRMED", "PARENTAL_CONSENT_CONFIRMED",
        "AGE_AND_FEATURE_ELIGIBILITY_CONFIRMED", "FREE_PLAN_VERIFIED",
    }
    if eligibility not in allowed_eligibility or quota not in allowed_quota:
        raise ValueError("Invalid eligibility or quota state.")
    if enabled and (eligibility not in confirmed_states or quota not in {"AVAILABLE", "LOW", "NOT_APPLICABLE"}):
        raise ValueError("A provider can only be enabled after eligibility is verified and quota is usable.")
    with connect(db_path) as db:
        exists = db.execute("SELECT id FROM providers WHERE id = ?", (provider_id,)).fetchone()
        if not exists:
            raise ValueError("Provider not found.")
        db.execute(
            """UPDATE providers SET enabled = ?, eligibility_state = ?, quota_state = ?,
               notes = ?, updated_at = ? WHERE id = ?""",
            (int(enabled), eligibility, quota, notes.strip(), now(), provider_id),
        )
        audit(db, "PROVIDER_STATE_CHANGED", "provider", str(provider_id),
              details={"enabled": enabled, "eligibility": eligibility, "quota": quota})


def prepare_handoff(
    db_path: str, task_id: str, provider_id: int, classification: str,
    prompt: str, *, external_approval: bool = False,
) -> tuple[str, str]:
    handoff_id = new_id()
    stamp = now()
    with connect(db_path) as db:
        task = db.execute("SELECT id FROM tasks WHERE id = ?", (task_id,)).fetchone()
        provider_row = db.execute("SELECT * FROM providers WHERE id = ?", (provider_id,)).fetchone()
        if not task:
            raise ValueError("Task not found.")
        if not provider_row:
            raise ValueError("Provider not found.")
        decision = validate_handoff(
            provider=dict(provider_row), classification=classification,
            prompt=prompt, external_approval=external_approval,
        )
        if not decision.allowed:
            audit(db, "HANDOFF_BLOCKED", "task", task_id,
                  details={"provider_id": provider_id, "reason": decision.reason})
            db.commit()  # Preserve the denied-attempt audit entry before raising.
            raise PermissionError(decision.reason)
        prompt_hash = digest(prompt)
        db.execute(
            """INSERT INTO handoffs(id, task_id, provider_id, classification, prompt_text,
               prompt_sha256, external_approval, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (handoff_id, task_id, provider_id, classification.upper(), prompt,
             prompt_hash, int(external_approval), stamp, stamp),
        )
        if classification.upper() == "INTERNAL" and external_approval:
            approval_id = new_id()
            db.execute(
                """INSERT INTO approvals(id, subject_type, subject_id, action, actor,
                   decision, reason, created_at)
                   VALUES (?, 'TASK', ?, 'SHARE_INTERNAL_HANDOFF', 'FOUNDER',
                           'APPROVED', 'Explicit approval supplied during handoff preparation.', ?)""",
                (approval_id, task_id, stamp),
            )
        audit(db, "HANDOFF_PREPARED", "handoff", handoff_id,
              details={"task_id": task_id, "provider_id": provider_id,
                       "classification": classification.upper(), "prompt_sha256": prompt_hash})
    return handoff_id, prompt_hash


def record_response(db_path: str, handoff_id: str, response: str, title: str = "Provider response") -> str:
    if not response.strip():
        raise ValueError("Response cannot be empty.")
    artifact_id = new_id()
    stamp = now()
    with connect(db_path) as db:
        handoff = db.execute("SELECT task_id, status FROM handoffs WHERE id = ?", (handoff_id,)).fetchone()
        if not handoff:
            raise ValueError("Handoff not found.")
        if handoff["status"] != "PREPARED":
            raise ValueError("Handoff is not awaiting a response.")
        db.execute(
            """INSERT INTO artifacts(id, task_id, handoff_id, kind, title, content,
               content_sha256, created_at) VALUES (?, ?, ?, 'RESPONSE', ?, ?, ?, ?)""",
            (artifact_id, handoff["task_id"], handoff_id, title.strip(), response, digest(response), stamp),
        )
        db.execute("UPDATE handoffs SET status = 'RESPONSE_RECORDED', updated_at = ? WHERE id = ?",
                   (stamp, handoff_id))
        audit(db, "HANDOFF_RESPONSE_RECORDED", "handoff", handoff_id,
              details={"artifact_id": artifact_id, "response_sha256": digest(response)})
    return artifact_id


def add_review(
    db_path: str, task_id: str, reviewer: str, decision: str, notes: str = "",
    artifact_id: str | None = None,
) -> str:
    review_id = new_id()
    target = decision.upper()
    if target not in {"PENDING", "APPROVED", "CHANGES_REQUESTED", "REJECTED"}:
        raise ValueError("Invalid review decision.")
    stamp = now()
    with connect(db_path) as db:
        if not db.execute("SELECT id FROM tasks WHERE id = ?", (task_id,)).fetchone():
            raise ValueError("Task not found.")
        if artifact_id and not db.execute(
            "SELECT id FROM artifacts WHERE id = ? AND task_id = ?", (artifact_id, task_id)
        ).fetchone():
            raise ValueError("Artifact does not belong to the task.")
        db.execute(
            """INSERT INTO reviews(id, task_id, artifact_id, reviewer, decision, notes,
               created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (review_id, task_id, artifact_id, reviewer.strip(), target, notes.strip(), stamp, stamp),
        )
        audit(db, "REVIEW_RECORDED", "review", review_id,
              details={"task_id": task_id, "decision": target})
    return review_id


def record_approval(
    db_path: str, subject_type: str, subject_id: str, action: str,
    actor: str, decision: str, reason: str = "",
) -> str:
    approval_id = new_id()
    decision = decision.upper()
    if decision not in {"APPROVED", "REJECTED"}:
        raise ValueError("Decision must be APPROVED or REJECTED.")
    stamp = now()
    with connect(db_path) as db:
        db.execute(
            """INSERT INTO approvals(id, subject_type, subject_id, action, actor,
               decision, reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (approval_id, subject_type, subject_id, action, actor, decision, reason.strip(), stamp),
        )
        audit(db, "APPROVAL_RECORDED", subject_type, subject_id,
              actor=actor, details={"action": action, "decision": decision, "reason": reason})
    return approval_id


def dashboard(db_path: str) -> dict[str, int]:
    with connect(db_path) as db:
        return {
            "projects": db.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
            "open_tasks": db.execute(
                "SELECT COUNT(*) FROM tasks WHERE status NOT IN ('DONE', 'CANCELLED')"
            ).fetchone()[0],
            "tasks_in_review": db.execute(
                "SELECT COUNT(*) FROM tasks WHERE status = 'IN_REVIEW'"
            ).fetchone()[0],
            "pending_handoffs": db.execute(
                "SELECT COUNT(*) FROM handoffs WHERE status = 'PREPARED'"
            ).fetchone()[0],
            "providers_enabled": db.execute(
                "SELECT COUNT(*) FROM providers WHERE enabled = 1"
            ).fetchone()[0],
            "audit_events": db.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0],
        }


def audit_events(db_path: str, limit: int = 30) -> list[dict]:
    if limit < 1 or limit > 500:
        raise ValueError("Audit limit must be between 1 and 500.")
    with connect(db_path) as db:
        rows = db.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        )
        return [dict(row) for row in rows]



def record_usage(
    db_path: str, provider_id: int, metric: str, quantity: float,
    unit: str, recorded_by: str = "FOUNDER", period_label: str = "",
) -> str:
    if quantity < 0:
        raise ValueError("Usage quantity cannot be negative.")
    if not metric.strip() or not unit.strip():
        raise ValueError("Metric and unit are required.")
    entry_id = new_id()
    stamp = now()
    with connect(db_path) as db:
        if not db.execute("SELECT id FROM providers WHERE id = ?", (provider_id,)).fetchone():
            raise ValueError("Provider not found.")
        db.execute(
            """INSERT INTO usage_entries(id, provider_id, metric, quantity, unit,
               period_label, recorded_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (entry_id, provider_id, metric.strip(), quantity, unit.strip(),
             period_label.strip(), recorded_by.strip(), stamp),
        )
        audit(db, "USAGE_RECORDED", "usage_entry", entry_id,
              actor=recorded_by, details={"provider_id": provider_id,
                                          "metric": metric, "quantity": quantity, "unit": unit})
    return entry_id


def list_handoffs(db_path: str, task_id: str | None = None) -> list[dict]:
    query = """SELECT h.id, h.task_id, t.title AS task_title, p.name AS provider_name,
                      h.classification, h.prompt_sha256, h.status, h.created_at
               FROM handoffs h
               JOIN tasks t ON t.id = h.task_id
               JOIN providers p ON p.id = h.provider_id"""
    params: tuple = ()
    if task_id:
        query += " WHERE h.task_id = ?"
        params = (task_id,)
    query += " ORDER BY h.created_at DESC"
    with connect(db_path) as db:
        return [dict(row) for row in db.execute(query, params)]


def list_reviews(db_path: str, task_id: str | None = None) -> list[dict]:
    query = """SELECT r.*, t.title AS task_title FROM reviews r
               JOIN tasks t ON t.id = r.task_id"""
    params: tuple = ()
    if task_id:
        query += " WHERE r.task_id = ?"
        params = (task_id,)
    query += " ORDER BY r.created_at DESC"
    with connect(db_path) as db:
        return [dict(row) for row in db.execute(query, params)]


def list_usage(db_path: str, provider_id: int | None = None) -> list[dict]:
    query = """SELECT u.*, p.name AS provider_name FROM usage_entries u
               JOIN providers p ON p.id = u.provider_id"""
    params: tuple = ()
    if provider_id is not None:
        query += " WHERE u.provider_id = ?"
        params = (provider_id,)
    query += " ORDER BY u.created_at DESC"
    with connect(db_path) as db:
        return [dict(row) for row in db.execute(query, params)]
