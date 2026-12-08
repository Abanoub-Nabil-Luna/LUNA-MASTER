from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys

from .db import initialize
from .services import (
    add_project, add_task, audit_events, dashboard, list_projects, list_providers,
    list_tasks, prepare_handoff, record_response, set_provider_state,
    set_task_status, add_review, list_reviews, list_handoffs,
    list_usage, record_usage, record_approval,
)


def _print(value) -> None:
    if isinstance(value, (dict, list)):
        print(json.dumps(value, ensure_ascii=False, indent=2))
    else:
        print(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="luna-ct", description="LUNA Control Tower core")
    parser.add_argument("--db", default=os.environ.get("LUNA_CT_DB", "data/luna_control_tower.sqlite3"),
                        help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize local database")
    sub.add_parser("dashboard", help="Show project and task summary")

    project = sub.add_parser("project", help="Project operations")
    project_sub = project.add_subparsers(dest="action", required=True)
    p_add = project_sub.add_parser("add")
    p_add.add_argument("name")
    p_add.add_argument("--description", default="")
    project_sub.add_parser("list")

    task = sub.add_parser("task", help="Task operations")
    task_sub = task.add_subparsers(dest="action", required=True)
    t_add = task_sub.add_parser("add")
    t_add.add_argument("--project", required=True, help="Project UUID")
    t_add.add_argument("--title", required=True)
    t_add.add_argument("--description", default="")
    t_add.add_argument("--priority", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default="MEDIUM")
    t_add.add_argument("--assignee", default="")
    t_list = task_sub.add_parser("list")
    t_list.add_argument("--project")
    t_status = task_sub.add_parser("status")
    t_status.add_argument("task_id")
    t_status.add_argument("status")

    provider = sub.add_parser("provider", help="Provider registry")
    provider_sub = provider.add_subparsers(dest="action", required=True)
    provider_sub.add_parser("list")
    p_set = provider_sub.add_parser("set")
    p_set.add_argument("provider_id", type=int)
    p_set.add_argument("--enabled", choices=["yes", "no"], default="no")
    p_set.add_argument("--eligibility", required=True,
                       choices=["UNVERIFIED", "CONFIRMED", "PARENTAL_CONSENT_CONFIRMED",
                                "AGE_AND_FEATURE_ELIGIBILITY_CONFIRMED", "FREE_PLAN_VERIFIED"])
    p_set.add_argument("--quota", required=True,
                       choices=["UNKNOWN", "AVAILABLE", "LOW", "EXHAUSTED", "COOLDOWN", "NOT_APPLICABLE"])
    p_set.add_argument("--notes", default="")

    handoff = sub.add_parser("handoff", help="Manual external AI handoffs")
    h_sub = handoff.add_subparsers(dest="action", required=True)
    h_prepare = h_sub.add_parser("prepare")
    h_prepare.add_argument("--task", required=True)
    h_prepare.add_argument("--provider", required=True, type=int)
    h_prepare.add_argument("--classification", required=True,
                           choices=["PUBLIC", "INTERNAL", "CONFIDENTIAL", "SECRET"])
    h_prepare.add_argument("--prompt", required=True)
    h_prepare.add_argument("--external-approval", action="store_true",
                           help="Confirm explicit approval to share INTERNAL data")
    h_response = h_sub.add_parser("response")
    h_response.add_argument("--handoff", required=True)
    h_response.add_argument("--text", required=True)
    h_list = h_sub.add_parser("list")
    h_list.add_argument("--task")

    review = sub.add_parser("review", help="Review records")
    review_sub = review.add_subparsers(dest="action", required=True)
    r_add = review_sub.add_parser("add")
    r_add.add_argument("--task", required=True)
    r_add.add_argument("--reviewer", required=True)
    r_add.add_argument("--decision", required=True,
                       choices=["PENDING", "APPROVED", "CHANGES_REQUESTED", "REJECTED"])
    r_add.add_argument("--notes", default="")
    r_add.add_argument("--artifact")
    r_list = review_sub.add_parser("list")
    r_list.add_argument("--task")

    usage = sub.add_parser("usage", help="Manual provider usage ledger")
    usage_sub = usage.add_subparsers(dest="action", required=True)
    u_add = usage_sub.add_parser("record")
    u_add.add_argument("--provider", type=int, required=True)
    u_add.add_argument("--metric", required=True)
    u_add.add_argument("--quantity", type=float, required=True)
    u_add.add_argument("--unit", required=True)
    u_add.add_argument("--period", default="")
    u_add.add_argument("--actor", default="FOUNDER")
    u_list = usage_sub.add_parser("list")
    u_list.add_argument("--provider", type=int)

    approval = sub.add_parser("approval", help="Approval ledger")
    a_record = approval.add_subparsers(dest="action", required=True)
    a_add = a_record.add_parser("record")
    a_add.add_argument("--subject-type", required=True)
    a_add.add_argument("--subject-id", required=True)
    a_add.add_argument("--action", required=True)
    a_add.add_argument("--actor", required=True)
    a_add.add_argument("--decision", required=True, choices=["APPROVED", "REJECTED"])
    a_add.add_argument("--reason", default="")

    audit = sub.add_parser("audit", help="Show recent audit events")
    audit.add_argument("--limit", type=int, default=30)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            initialize(args.db)
            print(f"Database ready: {args.db}")
            return 0

        initialize(args.db)
        if args.command == "dashboard":
            _print(dashboard(args.db))
        elif args.command == "project":
            if args.action == "add":
                _print({"project_id": add_project(args.db, args.name, args.description)})
            else:
                _print(list_projects(args.db))
        elif args.command == "task":
            if args.action == "add":
                _print({"task_id": add_task(args.db, args.project, args.title,
                                            args.description, args.priority, args.assignee)})
            elif args.action == "list":
                _print(list_tasks(args.db, args.project))
            else:
                set_task_status(args.db, args.task_id, args.status)
                print("Task status updated.")
        elif args.command == "provider":
            if args.action == "list":
                _print(list_providers(args.db))
            else:
                set_provider_state(args.db, args.provider_id, enabled=args.enabled == "yes",
                                   eligibility_state=args.eligibility, quota_state=args.quota,
                                   notes=args.notes)
                print("Provider state updated.")
        elif args.command == "handoff":
            if args.action == "prepare":
                handoff_id, prompt_hash = prepare_handoff(
                    args.db, args.task, args.provider, args.classification, args.prompt,
                    external_approval=args.external_approval,
                )
                _print({"handoff_id": handoff_id, "prompt_sha256": prompt_hash,
                        "next_step": "Open the provider website and send the prompt manually."})
            elif args.action == "response":
                artifact_id = record_response(args.db, args.handoff, args.text)
                _print({"artifact_id": artifact_id})
            else:
                _print(list_handoffs(args.db, args.task))
        elif args.command == "review":
            if args.action == "add":
                review_id = add_review(args.db, args.task, args.reviewer,
                                       args.decision, args.notes, args.artifact)
                _print({"review_id": review_id})
            else:
                _print(list_reviews(args.db, args.task))
        elif args.command == "usage":
            if args.action == "record":
                entry_id = record_usage(args.db, args.provider, args.metric,
                                        args.quantity, args.unit, args.actor, args.period)
                _print({"usage_entry_id": entry_id})
            else:
                _print(list_usage(args.db, args.provider))
        elif args.command == "approval":
            approval_id = record_approval(args.db, args.subject_type, args.subject_id,
                                          args.action, args.actor, args.decision, args.reason)
            _print({"approval_id": approval_id})
        elif args.command == "audit":
            _print(audit_events(args.db, args.limit))
        return 0
    except (ValueError, PermissionError, RuntimeError, sqlite3.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
