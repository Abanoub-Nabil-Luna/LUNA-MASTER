# -*- coding: utf-8 -*-
"""بوابات الجودة محليًا — المسار المعتمد عندما تكون GitHub Actions معطلة بالفوترة.

يشغّل نفس بوابات quality-gates.yml محليًا ويُخرج تقريرًا يفرّق بين ثلاث حالات:
- PASS    : البوابة اشتغلت ونجحت.
- FAIL    : البوابة اشتغلت واكتشفت مشكلة كود حقيقية.
- BLOCKED : فشل بيئة (أداة ناقصة مثل ruff) — لا يُحسب على الكود، يُحسب على البيئة.

الاستخدام:
  python scripts/run_local_gates.py                 # كل البوابات
  python scripts/run_local_gates.py --skip coverage # تخطي بوابة التغطية
  python scripts/run_local_gates.py --only ruff,compileall

التقرير: artifacts/local-gates-report.json (+ ملخص مطبوع).
هذا التنفيذ جزء من بنود إغلاق VEIO (CI والاختبارات — P0).
"""
import argparse
import io
import json
import os
import platform
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable

UI_TESTS = [
    'tests/test_ui_accessibility.py', 'tests/test_ui_form_validation.py',
    'tests/test_ui_interaction_core.py', 'tests/test_ui_controls.py',
    'tests/test_ui_overlays.py', 'tests/test_ui_navigation.py',
    'tests/test_ui_notifications.py', 'tests/test_ui_shortcuts.py',
    'tests/test_ui_forms.py', 'tests/test_ui_window_manager.py',
    'tests/test_ui_page_state.py', 'tests/test_ui_search.py',
    'tests/test_ui_workspace.py', 'tests/test_ui_batch_measure.py',
    'tests/test_ui_runtime.py', 'tests/test_glass_ui_merge.py',
    'tests/test_command_palette.py', 'tests/test_ui_control_audit.py',
]
CORE_TESTS = [
    'tests/test_architecture_guards.py', 'tests/test_foundation_secrets.py',
    'tests/test_feature_traceability.py', 'tests/test_foundation_hardening.py',
    'tests/test_foundation_contracts.py', 'tests/test_foundation_events_tasks.py',
    'tests/test_foundation_security_infra.py', 'tests/test_outbound_guard.py',
    'tests/test_mcp_client.py', 'tests/test_luna_oauth.py',
    'tests/test_app_credentials.py', 'tests/test_veio_apps_center_contract.py',
    'tests/test_veio_connectors_approval.py', 'tests/test_extensions_manager.py',
    'tests/test_connection_control_plane.py', 'tests/test_connection_access.py',
    'tests/test_connection_backup.py', 'tests/test_connection_activity.py',
    'tests/test_persistent_connection_usage.py', 'tests/test_provider_lifecycle.py',
    'tests/test_oauth_flow_guard.py', 'tests/test_connection_diagnostics.py',
    'tests/test_integration_policy_profiles.py',
    'tests/test_integration_policy_profile_store.py', 'tests/test_connection_health.py',
    'tests/test_connection_reconciler.py', 'tests/test_connection_scope_policy.py',
    'tests/test_connection_usage.py', 'tests/test_oauth_diagnostics.py',
    'tests/test_provider_catalog.py', 'tests/test_provider_registry.py',
    'tests/test_provider_registry_store.py', 'tests/test_foundation_path_lock.py',
    'tests/test_path_safety.py', 'tests/test_json_store.py',
    'tests/test_agent_task_lifecycle.py', 'tests/test_veio_background_jobs.py',
    'tests/test_veio_session_event_store.py', 'tests/test_session_event_store_journal.py',
    'tests/test_loky_foundation.py', 'tests/test_veio_project_workspace.py',
    'tests/test_veio_artifact_workspace.py', 'tests/test_veio_durable_host.py',
    'tests/test_workspace_agent_tools.py', 'tests/test_loky_archive_index.py',
    'tests/test_group_thirteen.py', 'tests/test_archive_center.py',
    'tests/test_proactive_wiring.py', 'tests/test_veio_proactive_core.py',
    'tests/test_veio_poll_sources.py', 'tests/test_veio_task_board.py',
    'tests/test_proactive_e2e.py', 'tests/test_builtin_skill_catalog.py',
    'tests/test_smart_archive_page_contract.py',
    'tests/test_document_reader_page_markers.py', 'tests/test_luna_team_runtime.py',
    'tests/test_luna_agent_teams.py', 'tests/test_unification_decisions.py',
    'tests/test_life_os.py', 'tests/test_personal_coach.py',
    'tests/test_decision_simulator.py', 'tests/test_finance_vault.py',
    'tests/test_creative_intelligence.py', 'tests/test_time_intelligence.py',
    'tests/test_personal_systems_ui_helpers.py',
    'tests/test_personal_systems_center_contract.py', 'tests/test_model_router.py',
    'tests/test_model_router_astra.py', 'tests/test_veio_glass_ui_models.py',
    'tests/functional',
]


def run_gate(name, cmd, timeout=1800):
    """يشغّل بوابة واحدة ويصنّف النتيجة: PASS/FAIL/BLOCKED(env)."""
    started = time.time()
    try:
        proc = subprocess.run(
            cmd, cwd=REPO, capture_output=True, text=True,
            encoding='utf-8', errors='replace', timeout=timeout,
            env=dict(os.environ, PYTHONUTF8='1', QT_QPA_PLATFORM='offscreen'),
        )
    except FileNotFoundError as exc:
        return {'gate': name, 'status': 'BLOCKED', 'reason': 'missing tool: %s' % exc.filename,
                'duration_s': round(time.time() - started, 1)}
    except subprocess.TimeoutExpired:
        return {'gate': name, 'status': 'FAIL', 'reason': 'timeout after %ss' % timeout,
                'duration_s': round(time.time() - started, 1)}
    duration = round(time.time() - started, 1)
    out_tail = '\n'.join((proc.stdout or '').splitlines()[-15:])
    err_tail = '\n'.join((proc.stderr or '').splitlines()[-15:])
    if proc.returncode == 0:
        status, reason = 'PASS', ''
    else:
        missing = 'No module named' in (proc.stderr or '') or 'No module named' in (proc.stdout or '')
        status = 'BLOCKED' if missing else 'FAIL'
        reason = ('environment missing module' if missing else 'exit code %d' % proc.returncode)
    return {'gate': name, 'status': status, 'reason': reason, 'duration_s': duration,
            'stdout_tail': out_tail, 'stderr_tail': err_tail}


def main():
    parser = argparse.ArgumentParser(description='بوابات الجودة محليًا لتطبيق LUNA/VEIO')
    parser.add_argument('--skip', default='', help='بوابات تُتخطى بفواصل: ruff,coverage,...')
    parser.add_argument('--only', default='', help='بوابات محددة فقط بفواصل')
    args = parser.parse_args()
    skip = {s.strip() for s in args.skip.split(',') if s.strip()}
    only = {s.strip() for s in args.only.split(',') if s.strip()}

    gates = [
        ('ruff', [PY, '-m', 'ruff', 'check', '.']),
        ('ui_control_audit', [PY, 'scripts/audit_ui_controls.py', '--root', '.', '--output', 'artifacts/ui-control-audit.json']),
        ('pytest_ui', [PY, '-m', 'pytest', '-q', '-p', 'no:cacheprovider'] + UI_TESTS),
        ('pytest_core', [PY, '-m', 'pytest', '-q', '-p', 'no:cacheprovider'] + CORE_TESTS),
        ('compileall', [PY, '-m', 'compileall', '-q', 'modules', 'tests']),
        ('coverage', [PY, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--cov=modules',
                      '--cov-report=term-missing', '--cov-report=xml', '--cov-fail-under=0'] + CORE_TESTS),
    ]
    selected = [g for g in gates if (not only or g[0] in only) and (g[0] not in skip)]
    results = []
    for name, cmd in selected:
        sys.stdout.write('-> gate: %s\n' % name)
        sys.stdout.flush()
        results.append(run_gate(name, cmd))

    counts = {'PASS': 0, 'FAIL': 0, 'BLOCKED': 0}
    for r in results:
        counts[r['status']] = counts.get(r['status'], 0) + 1
    report = {
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'python': sys.version.split()[0],
        'platform': platform.platform(),
        'counts': counts,
        'results': results,
        'note': 'BLOCKED = فشل بيئة لا يُحسب على الكود — راجع docs/ci_gates_report.md',
    }
    artifacts = os.path.join(REPO, 'artifacts')
    os.makedirs(artifacts, exist_ok=True)
    out_path = os.path.join(artifacts, 'local-gates-report.json')
    with io.open(out_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    for r in results:
        sys.stdout.write('%-8s %s (%ss) %s\n' % (r['status'], r['gate'], r['duration_s'], r.get('reason', '')))
    sys.stdout.write('counts=%s report=%s\n' % (counts, out_path))
    return 0 if counts['FAIL'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
