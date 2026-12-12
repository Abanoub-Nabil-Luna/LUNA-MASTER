"""Local-first services for LOKY group 7 (features 54, 63, 64, 72, 75, 76, 77, 79, 82, 97, 100, 109, 113, 121, 132, 140).

Same contract as groups 1-6: explicit feature gates, JSON persistence inside the
project directory, deterministic logic, no hidden network calls and no execution
of arbitrary content.

Catalog feature: LOKY-054.
Catalog feature: LOKY-063.
Catalog feature: LOKY-064.
Catalog feature: LOKY-072.
Catalog feature: LOKY-075.
Catalog feature: LOKY-076.
Catalog feature: LOKY-077.
Catalog feature: LOKY-079.
Catalog feature: LOKY-082.
Catalog feature: LOKY-097.
Catalog feature: LOKY-100.
Catalog feature: LOKY-109.
Catalog feature: LOKY-113.
Catalog feature: LOKY-121.
Catalog feature: LOKY-132.
Catalog feature: LOKY-140.

GitHub reference designs adopted (docs/research/FEATURE_115_GITHUB_SOURCES_2026-12-10_AR.md):
  054 smart backups: borgbackup GFS retention and rotation policy planning.
  063 notification center: ntfy-style priority queue with quiet hours and digest.
  064 self-healing: restic/systemd verify and restart policy runbooks.
  072 confidence meter: promptfoo evidence-weighted scoring with confirmation gate.
  075 experiment branches: git worktrees style branch registry with metric compare.
  076 task proof: OpenHands/promptfoo evidence ledger (code + tests + artifacts).
  077 smart updates: winget style version index and staged rollout plan.
  079 user experiment log: graphiti temporal event log with summaries.
  082 composite commands: browser-use sentence to step plan with safe verbs.
  097 experience inference: graphiti case-based reasoning over stored cases.
  100 independent discovery: consent-gated exploration plan over whitelisted sources.
  109 persona continuity: letta persistent persona state digest and restore.
  113 fact checking: simple-evals source-required verdict rules with hedging scan.
  121 situational dialogue: pipecat turn-taking policy state machine.
  132 disaster continuity: borgbackup/restic recovery checklist and checkpoints.
  140 release manager: release-please semver bump and changelog grouping.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

FEATURES = [
    (54, 'مدير النسخ الاحتياطي الذكي', 'smart_backup_manager'),
    (63, 'مركز الإشعارات الذكي', 'smart_notification_center'),
    (64, 'التعافي الذاتي', 'self_healing'),
    (72, 'مقياس الثقة والشك', 'confidence_meter'),
    (75, 'إدارة فروع التجارب', 'experiment_branches'),
    (76, 'إثبات إنجاز المهام بالأدلة', 'task_proof_ledger'),
    (77, 'مدير التحديثات الذكي', 'smart_update_manager'),
    (79, 'سجل تجارب المستخدم', 'user_experiment_log'),
    (82, 'الأوامر المركبة الطبيعية', 'composite_commands'),
    (97, 'الاستنتاج عبر الخبرات', 'experience_inference'),
    (100, 'محرك الاكتشاف المستقل', 'independent_discovery'),
    (109, 'الاستمرارية الشخصية', 'persona_continuity'),
    (113, 'محرك التحقق من الحقيقة', 'fact_check_engine'),
    (121, 'إدارة الحوار حسب الموقف', 'situational_dialogue'),
    (132, 'استمرارية العمل بعد الكوارث', 'disaster_continuity'),
    (140, 'مدير الإصدارات الاحترافي', 'release_manager'),
]

_NOTIFICATION_PRIORITIES = {'low': 1, 'normal': 2, 'high': 3, 'urgent': 4}
_DESTRUCTIVE_VERBS = re.compile(r'\b(احذف|امسح|فرمت|اعمل فورمات|نظّف|نظف)\b')
_DIALOGUE_MODES = {
    'focused': {'barge_in': False, 'max_turns': 12, 'verbosity': 'compact'},
    'casual': {'barge_in': True, 'max_turns': 30, 'verbosity': 'friendly'},
    'emergency': {'barge_in': True, 'max_turns': 4, 'verbosity': 'terse'},
}
_HEDGES = ('ربما', 'قد', 'يُقال', 'يقال', 'من المرجح', 'شائع أن', 'possibly', 'maybe')
_UPDATE_STAGING = (('major', 'hold_for_review'), ('minor', 'staged'), ('patch', 'auto'))
_COMMIT_PREFIXES = (('feat', 'ميزات'), ('fix', 'إصلاحات'), ('docs', 'توثيق'), ('refactor', 'إعادة هيكلة'),
                    ('perf', 'أداء'), ('test', 'اختبارات'), ('chore', 'صيانة'))
_QUIET_DEFAULT = (23, 7)


class GroupSevenServices:
    GROUP_KEY = 'group7'

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'group7'
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data = {}
        self._load_defaults()
        self._save()

    # ---------------------------------------------------------------- gates
    def _load_defaults(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
        except Exception:
            data = {}
        if not isinstance(data, dict):
            data = {}
        data.setdefault('groups', {})
        data['groups'].setdefault(self.GROUP_KEY, True)
        data.setdefault('features', {})
        for _, _, key in FEATURES:
            data['features'].setdefault(key, True)
        self.data = data

    def _refresh(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(data, dict):
                self.data = data
        except Exception:
            pass

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding='utf-8')
        os.replace(tmp, self.path)

    def enabled(self, key: str) -> bool:
        return bool(self.data.get('groups', {}).get(self.GROUP_KEY, True)
                    and self.data.get('features', {}).get(key, True))

    def set_enabled(self, key: str, value: bool) -> bool:
        if key not in {item[2] for item in FEATURES}:
            raise KeyError(key)
        self._refresh()
        self.data.setdefault('features', {})[key] = bool(value)
        self._save()
        return bool(value)

    def set_group_enabled(self, value: bool) -> bool:
        self._refresh()
        self.data.setdefault('groups', {})[self.GROUP_KEY] = bool(value)
        self._save()
        return bool(value)

    def rows(self) -> list[dict[str, Any]]:
        return [{'number': n, 'name': name, 'key': key, 'enabled': self.enabled(key)}
                for n, name, key in FEATURES]

    def _require(self, key: str) -> None:
        if not self.enabled(key):
            raise RuntimeError('الميزة أو المجموعة السابعة متوقفة. فعّلها من مركز المهارات.')

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    # --------------------------------------------- 54 smart backup manager
    def plan_backup_schedule(self, sources: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('smart_backup_manager')
        plans = []
        for source in sources or []:
            name = str(source.get('path') or '').strip()
            if not name:
                continue
            priority = str(source.get('priority') or 'normal').strip().lower()
            size_mb = float(source.get('size_mb') or 0)
            if priority == 'critical':
                tier, cadence = 'tier1', 'كل ساعة'
            elif priority == 'high' or size_mb <= 500:
                tier, cadence = 'tier2', 'كل 6 ساعات'
            else:
                tier, cadence = 'tier3', 'يوميًا'
            plans.append({'path': name, 'priority': priority, 'tier': tier, 'cadence_ar': cadence})
        if not plans:
            raise ValueError('لا توجد مصادر صالحة لجدولة النسخ.')
        return {'plans': plans, 'note_ar': 'جدولة خطة فقط — لا يوجد تنفيذ نسخ في هذه البيئة.'}

    def retention_plan(self, snapshots: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('smart_backup_manager')
        ordered = sorted(
            (s for s in (snapshots or [])
             if isinstance(s, dict) and s.get('created_at')),
            key=lambda s: str(s['created_at']), reverse=True,
        )
        keep, delete = [], []
        seen_daily, seen_weekly = set(), set()
        for index, snap in enumerate(ordered):
            stamp = str(snap['created_at'])
            if index < 7:
                keep.append({'snapshot': snap.get('name'), 'reason': 'أحدث 7 نسخ', 'created_at': stamp})
                continue
            day, week = stamp[:10], stamp[:7]
            if day not in seen_daily and len(seen_daily) < 7:
                seen_daily.add(day)
                keep.append({'snapshot': snap.get('name'), 'reason': 'نسخة يومية أسبوعية', 'created_at': stamp})
                continue
            if week not in seen_weekly and len(seen_weekly) < 4:
                seen_weekly.add(week)
                keep.append({'snapshot': snap.get('name'), 'reason': 'نسخة أسبوعية شهرية', 'created_at': stamp})
                continue
            delete.append({'snapshot': snap.get('name'), 'created_at': stamp})
        return {'keep': keep, 'delete': delete, 'policy': 'GFS: 7 فورية + 7 يومية + 4 أسبوعية'}

    # --------------------------------------- 63 smart notification center
    def push_notification(self, title: str, body: str = '', priority: str = 'normal') -> dict[str, Any]:
        self._require('smart_notification_center')
        title = str(title or '').strip()
        if not title:
            raise ValueError('عنوان الإشعار مطلوب.')
        priority = str(priority or 'normal').strip().lower()
        if priority not in _NOTIFICATION_PRIORITIES:
            raise ValueError('الأولوية يجب أن تكون: ' + ', '.join(_NOTIFICATION_PRIORITIES))
        items = self.data.get('notifications')
        items = items if isinstance(items, list) else []
        recent_same = any(
            n['title'] == title and n.get('priority') == priority
            for n in items[-20:]
        )
        entry = {'id': len(items) + 1, 'title': title, 'body': str(body or ''),
                 'priority': priority, 'level': _NOTIFICATION_PRIORITIES[priority],
                 'deduped': recent_same, 'at': self._now()}
        items.append(entry)
        self.data['notifications'] = items
        self._save()
        return dict(entry)

    def set_quiet_hours(self, start_hour: int, end_hour: int) -> dict[str, Any]:
        self._require('smart_notification_center')
        for value in (start_hour, end_hour):
            if not 0 <= int(value) <= 23:
                raise ValueError('ساعة الهدوء يجب أن تكون بين 0 و 23.')
        self.data['quiet_hours'] = [int(start_hour), int(end_hour)]
        self._save()
        return {'quiet_hours': [int(start_hour), int(end_hour)]}

    def pending_notifications(self, current_hour: int | None = None) -> dict[str, Any]:
        self._require('smart_notification_center')
        items = self.data.get('notifications')
        items = items if isinstance(items, list) else []
        quiet = self.data.get('quiet_hours')
        quiet = quiet if isinstance(quiet, list) and len(quiet) == 2 else list(_QUIET_DEFAULT)
        hour = datetime.now(timezone.utc).hour if current_hour is None else int(current_hour)
        start, end = int(quiet[0]), int(quiet[1])
        in_quiet = (start <= hour < end) if start <= end else (hour >= start or hour < end)
        threshold = 3 if in_quiet else 1
        visible = [n for n in items if n.get('level', 2) >= threshold and not n.get('deduped')]
        visible.sort(key=lambda n: (-n.get('level', 2), n['id']))
        return {'in_quiet_hours': in_quiet, 'threshold': threshold, 'pending': visible}

    def notification_digest(self) -> dict[str, Any]:
        self._require('smart_notification_center')
        items = self.data.get('notifications')
        items = items if isinstance(items, list) else []
        groups: dict[str, int] = {}
        for n in items:
            groups[n['priority']] = groups.get(n['priority'], 0) + 1
        return {'total': len(items), 'by_priority': groups,
                'deduped_count': sum(1 for n in items if n.get('deduped'))}

    # ------------------------------------------------ 64 self-healing
    def register_component(self, name: str, healthy_value: float, tolerance: float = 0.1) -> dict[str, Any]:
        self._require('self_healing')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم المكوّن مطلوب.')
        components = self.data.get('components')
        components = components if isinstance(components, list) else []
        entry = next((c for c in components if c['name'] == name), None)
        if entry is None:
            entry = {'name': name, 'healthy_value': float(healthy_value),
                     'tolerance': max(0.01, float(tolerance)), 'incidents': 0}
            components.append(entry)
        else:
            entry['healthy_value'] = float(healthy_value)
            entry['tolerance'] = max(0.01, float(tolerance))
        self.data['components'] = components
        self._save()
        return dict(entry)

    def health_check(self, samples: dict[str, float]) -> dict[str, Any]:
        self._require('self_healing')
        components = self.data.get('components')
        components = components if isinstance(components, list) else []
        if not components:
            raise ValueError('لا توجد مكوّنات مسجّلة.')
        report = []
        for component in components:
            value = samples.get(component['name'])
            if value is None:
                status, action = 'unknown', 'scaffold_check'
            else:
                drift = abs(float(value) - component['healthy_value'])
                if drift <= component['tolerance']:
                    status, action = 'healthy', 'none'
                elif drift <= component['tolerance'] * 3:
                    status, action = 'degraded', 'restart_policy'
                else:
                    status, action = 'critical', 'restart_policy+fallback'
            if status in ('degraded', 'critical'):
                component['incidents'] = int(component.get('incidents', 0)) + 1
            report.append({'component': component['name'], 'value': value, 'status': status,
                           'action': action, 'incidents': component['incidents']})
        self.data['components'] = components
        self._save()
        return {'checked': len(report), 'report': report,
                'note_ar': 'سياسة إجراءات فقط — لا إعادة تشغيل فعلية في هذه البيئة.'}

    # --------------------------------------------- 72 confidence meter
    def score_claim(self, claim: str, evidence: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('confidence_meter')
        claim = str(claim or '').strip()
        if not claim:
            raise ValueError('الادّعاء مطلوب.')
        weights = {'direct_test': 0.35, 'code_read': 0.25, 'doc': 0.15, 'memory': 0.1, 'guess': 0.05}
        total, supporting = 0.0, 0.0
        for item in evidence or []:
            kind = str(item.get('kind') or 'guess').strip().lower()
            weight = weights.get(kind, 0.05)
            total += weight
            if item.get('supports', True):
                supporting += weight
        confidence = round((supporting / total) * min(1.0, total / 0.6), 3) if total else 0.0
        needs_confirmation = confidence < 0.7
        return {'claim': claim, 'confidence': confidence, 'evidence_count': len(evidence or []),
                'verdict': 'solid' if confidence >= 0.85 else ('ok' if not needs_confirmation else 'uncertain'),
                'needs_confirmation': needs_confirmation,
                'advice_ar': 'اطلب تأكيد المستخدم قبل التصرف.' if needs_confirmation
                else 'ثقة كافية للمتابعة مع تسجيل الأدلة.'}

    # --------------------------------------- 75 experiment branches
    def create_branch(self, name: str, variant: str, baseline: bool = False) -> dict[str, Any]:
        self._require('experiment_branches')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم الفرع مطلوب.')
        branches = self.data.get('experiment_branches')
        branches = branches if isinstance(branches, list) else []
        if any(b['name'] == name for b in branches):
            raise ValueError('الفرع موجود بالفعل.')
        entry = {'name': name, 'variant': str(variant or ''), 'baseline': bool(baseline),
                 'metrics': {}, 'created_at': self._now()}
        branches.append(entry)
        self.data['experiment_branches'] = branches
        self._save()
        return dict(entry)

    def record_branch_result(self, name: str, metrics: dict[str, float]) -> dict[str, Any]:
        self._require('experiment_branches')
        branch = next((b for b in self.data.get('experiment_branches', [])
                       if isinstance(b, dict) and b['name'] == str(name or '').strip()), None)
        if branch is None:
            raise KeyError(name)
        clean = {k: float(v) for k, v in dict(metrics or {}).items()}
        if not clean:
            raise ValueError('لا توجد مقاييس صالحة.')
        branch['metrics'] = clean
        branch['recorded_at'] = self._now()
        self.data['experiment_branches'] = self.data.get('experiment_branches', [])
        self._save()
        return dict(branch)

    def compare_branches(self, name_a: str, name_b: str, metric: str) -> dict[str, Any]:
        self._require('experiment_branches')
        branches = self.data.get('experiment_branches')
        branches = branches if isinstance(branches, list) else []
        a = next((b for b in branches if b['name'] == name_a), None)
        b = next((x for x in branches if x['name'] == name_b), None)
        if a is None or b is None:
            raise KeyError(name_a if a is None else name_b)
        value_a, value_b = a['metrics'].get(metric), b['metrics'].get(metric)
        if value_a is None or value_b is None:
            raise ValueError('المقياس غير مسجّل على أحد الفرعين.')
        delta = round(value_b - value_a, 4)
        winner = name_a if value_a > value_b else (name_b if value_b > value_a else None)
        return {'metric': metric, name_a: value_a, name_b: value_b, 'delta': delta,
                'winner': winner or 'tie',
                'note_ar': 'لا يوجد دفع تلقائي — القرار مسجَّل فقط.'}

    # --------------------------------------- 76 task proof ledger
    def create_task(self, title: str, acceptance: list[str]) -> dict[str, Any]:
        self._require('task_proof_ledger')
        title = str(title or '').strip()
        if not title:
            raise ValueError('عنوان المهمة مطلوب.')
        if not acceptance or not [a for a in acceptance if str(a).strip()]:
            raise ValueError('معايير القبول مطلوبة.')
        tasks = self.data.get('tasks')
        tasks = tasks if isinstance(tasks, list) else []
        entry = {'id': len(tasks) + 1, 'title': title, 'acceptance': [str(a) for a in acceptance],
                 'evidence': [], 'status': 'open', 'created_at': self._now()}
        tasks.append(entry)
        self.data['tasks'] = tasks
        self._save()
        return dict(entry)

    def attach_evidence(self, task_id: int, kind: str, description: str) -> dict[str, Any]:
        self._require('task_proof_ledger')
        task = next((t for t in self.data.get('tasks', []) if t['id'] == int(task_id)), None)
        if task is None:
            raise KeyError(task_id)
        kind = str(kind or '').strip().lower()
        if kind not in ('code', 'test', 'artifact', 'log'):
            raise ValueError('نوع الدليل يجب أن يكون: code, test, artifact, log')
        item = {'kind': kind, 'description': str(description or '').strip(), 'at': self._now()}
        if not item['description']:
            raise ValueError('وصف الدليل مطلوب.')
        task['evidence'].append(item)
        self.data['tasks'] = self.data.get('tasks', [])
        self._save()
        return dict(task)

    def verify_task(self, task_id: int) -> dict[str, Any]:
        self._require('task_proof_ledger')
        task = next((t for t in self.data.get('tasks', []) if t['id'] == int(task_id)), None)
        if task is None:
            raise KeyError(task_id)
        kinds = {e['kind'] for e in task['evidence']}
        required = {'code', 'test'}
        missing = sorted(required - kinds)
        task['status'] = 'verified' if not missing else 'partial'
        self.data['tasks'] = self.data.get('tasks', [])
        self._save()
        return {'task': task['title'], 'status': task['status'], 'evidence': len(task['evidence']),
                'missing_required_ar': ('ينقص دليل ' + ', '.join(missing)) if missing else 'مكتمل بالأدلة.'}

    # --------------------------------------- 77 smart update manager
    @staticmethod
    def parse_version(text: str) -> tuple[int, int, int]:
        match = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)', str(text or '').strip())
        if not match:
            raise ValueError('صيغة الإصدار يجب أن تكون X.Y.Z.')
        return tuple(int(part) for part in match.groups())  # type: ignore[return-value]

    def plan_update(self, component: str, current: str, latest: str,
                    channel: str = 'stable') -> dict[str, Any]:
        self._require('smart_update_manager')
        current_v, latest_v = self.parse_version(current), self.parse_version(latest)
        component = str(component or '').strip()
        if not component:
            raise ValueError('اسم المكوّن مطلوب.')
        if latest_v <= current_v:
            return {'component': component, 'current': current, 'latest': latest,
                    'decision': 'up_to_date', 'note_ar': 'لا يوجد تحديث مطلوب.'}
        if latest_v[0] > current_v[0]:
            decision, note = 'hold_for_review', 'تحديث رئيسي: مراجعة يدوية قبل التثبيت.'
        elif latest_v[1] > current_v[1]:
            decision, note = 'staged', 'تحديث ثانوي: تثبيت مرحلي على قناة فرعية أولًا.'
        else:
            decision, note = 'auto', 'ترقيع أمني: تثبيت تلقائي بعد حفظ نسخة احتياطية.'
        return {'component': component, 'current': current, 'latest': latest, 'channel': channel,
                'decision': decision, 'note_ar': note}

    # --------------------------------------- 79 user experiment log
    def log_event(self, kind: str, detail: str) -> dict[str, Any]:
        self._require('user_experiment_log')
        kind = str(kind or '').strip().lower()
        if not kind:
            raise ValueError('نوع الحدث مطلوب.')
        events = self.data.get('experiment_events')
        events = events if isinstance(events, list) else []
        entry = {'id': len(events) + 1, 'kind': kind, 'detail': str(detail or ''),
                 'at': self._now()}
        events.append(entry)
        self.data['experiment_events'] = events
        self._save()
        return dict(entry)

    def experiment_timeline(self, kind: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        self._require('user_experiment_log')
        events = self.data.get('experiment_events')
        events = events if isinstance(events, list) else []
        if kind:
            events = [e for e in events if e['kind'] == str(kind).strip().lower()]
        return list(reversed(events[-max(1, int(limit)):]))

    def experiment_summary(self) -> dict[str, Any]:
        self._require('user_experiment_log')
        events = self.data.get('experiment_events')
        events = events if isinstance(events, list) else []
        counts: dict[str, int] = {}
        for event in events:
            counts[event['kind']] = counts.get(event['kind'], 0) + 1
        top = sorted(counts.items(), key=lambda item: item[1], reverse=True)
        return {'total': len(events), 'top_kinds': top[:5]}

    # --------------------------------------- 82 composite commands
    def parse_composite_command(self, text: str) -> dict[str, Any]:
        self._require('composite_commands')
        body = str(text or '').strip()
        if not body:
            raise ValueError('الأمر المركب مطلوب.')
        parts = [p.strip() for p in re.split(r'\s+(?:ثم|وبعدها|و بعدين|and then|then)\s+', body) if p.strip()]
        steps = []
        for index, part in enumerate(parts, 1):
            destructive = bool(_DESTRUCTIVE_VERBS.search(part))
            steps.append({'step': index, 'text': part, 'destructive': destructive,
                          'requires_approval': destructive})
        blocked = any(step['destructive'] for step in steps)
        return {'original': body, 'steps': steps, 'count': len(steps),
                'plan_status': 'needs_approval' if blocked else 'ready',
                'note_ar': 'خطة تنفيذ محلية فقط — كل خطوة خطيرة تحتاج موافقة.'}

    # --------------------------------------- 97 experience inference
    def add_case(self, problem: str, solution: str, tags: list[str] | None = None) -> dict[str, Any]:
        self._require('experience_inference')
        problem, solution = str(problem or '').strip(), str(solution or '').strip()
        if not problem or not solution:
            raise ValueError('وصف المشكلة والحل مطلوبان.')
        cases = self.data.get('cases')
        cases = cases if isinstance(cases, list) else []
        entry = {'id': len(cases) + 1, 'problem': problem, 'solution': solution,
                 'tags': [str(t).strip() for t in (tags or []) if str(t).strip()],
                 'used_count': 0, 'created_at': self._now()}
        cases.append(entry)
        self.data['cases'] = cases
        self._save()
        return dict(entry)

    def suggest_solution(self, problem: str, min_similarity: float = 0.4) -> dict[str, Any]:
        self._require('experience_inference')
        query = str(problem or '').strip().lower()
        if not query:
            raise ValueError('وصف المشكلة مطلوب.')
        best, best_score = None, 0.0
        for case in self.data.get('cases', []) or []:
            text_score = SequenceMatcher(None, query, str(case['problem']).lower()).ratio()
            q_words, p_words = set(query.split()), set(str(case['problem']).lower().split())
            word_score = len(q_words & p_words) / max(1, len(q_words | p_words))
            tag_bonus = 0.1 * len(set(t.lower() for t in case.get('tags', [])) & set(query.split()))
            score = min(1.0, 0.6 * text_score + 0.4 * word_score + tag_bonus)
            if score > best_score:
                best, best_score = case, score
        if best is None or best_score < min_similarity:
            return {'matched': False, 'confidence': round(best_score, 3),
                    'advice_ar': 'لا توجد خبرة مشابهة بما يكفي — لا استنتاج بلا دليل.'}
        best['used_count'] = int(best.get('used_count', 0)) + 1
        self.data['cases'] = self.data.get('cases', [])
        self._save()
        return {'matched': True, 'case_id': best['id'], 'confidence': round(best_score, 3),
                'solution': best['solution'], 'used_count': best['used_count']}

    # --------------------------------------- 100 independent discovery
    _SAFE_SOURCES = ('local_files', 'project_repo', 'local_knowledge_base', 'documentation_cache')

    def plan_discovery(self, goal: str, scope: list[str] | None = None) -> dict[str, Any]:
        self._require('independent_discovery')
        goal = str(goal or '').strip()
        if not goal:
            raise ValueError('هدف الاكتشاف مطلوب.')
        scope = [s for s in (scope or self._SAFE_SOURCES)]
        invalid = [s for s in scope if s not in self._SAFE_SOURCES]
        if invalid:
            raise ValueError('مصادر غير مسموحة: ' + ', '.join(invalid) + ' — المسموح: ' + ', '.join(self._SAFE_SOURCES))
        steps = []
        for index, source in enumerate(scope, 1):
            steps.append({'step': index, 'source': source, 'requires_consent': True,
                          'gate_ar': 'اطلب موافقة صريحة قبل فحص هذا المصدر.'})
        return {'goal': goal, 'steps': steps, 'safe_sources': self._SAFE_SOURCES,
                'note_ar': 'بوابات موافقة لكل مصدر — لا وصول شبكة أو تنفيذ.'}

    # --------------------------------------- 109 persona continuity
    def save_persona_state(self, values: dict[str, Any], traits: list[str]) -> dict[str, Any]:
        self._require('persona_continuity')
        clean_values = {k: v for k, v in dict(values or {}).items() if isinstance(k, str)}
        traits_clean = [str(t).strip() for t in (traits or []) if str(t).strip()]
        digest = json.dumps({'values': clean_values, 'traits': traits_clean},
                            ensure_ascii=False, sort_keys=True)
        snapshot = {'version': int(self.data.get('persona_snapshots', 0) or 0) + 1,
                    'values': clean_values, 'traits': traits_clean,
                    'hash': hashlib.sha256(digest.encode('utf-8')).hexdigest()[:16],
                    'saved_at': self._now()}
        self.data['persona_state'] = snapshot
        self.data['persona_snapshots'] = snapshot['version']
        self._save()
        return dict(snapshot)

    def restore_persona_state(self) -> dict[str, Any]:
        self._require('persona_continuity')
        state = self.data.get('persona_state')
        if not isinstance(state, dict) or not state.get('values'):
            raise ValueError('لا توجد حالة شخصية محفوظة.')
        digest = json.dumps({'values': state['values'], 'traits': state['traits']},
                            ensure_ascii=False, sort_keys=True)
        if hashlib.sha256(digest.encode('utf-8')).hexdigest()[:16] != state['hash']:
            raise ValueError('حالة الشخصية محفوظة بتلف (hash mismatch).')
        return dict(state)

    def persona_diff(self) -> dict[str, Any]:
        self._require('persona_continuity')
        state = self.data.get('persona_state')
        if not isinstance(state, dict):
            raise ValueError('لا توجد حالة شخصية محفوظة.')
        return {'traits': state['traits'], 'values': state['values'],
                'version': state['version'], 'saved_at': state['saved_at']}

    # --------------------------------------- 113 fact check engine
    def check_claim(self, claim: str, sources: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        self._require('fact_check_engine')
        claim = str(claim or '').strip()
        if not claim:
            raise ValueError('الادّعاء مطلوب.')
        clean_sources = [s for s in (sources or []) if str(s.get('reference') or '').strip()]
        hedged = [h for h in _HEDGES if h in claim.lower()]
        issues = []
        if not clean_sources:
            issues.append('no_source')
        if hedged:
            issues.append('hedged_language')
        numbers = re.findall(r'\b\d+(?:\.\d+)?\b', claim)
        if numbers and not clean_sources:
            issues.append('unverified_numbers')
        verdict = 'rejected' if not clean_sources else ('needs_review' if hedged else 'supported')
        return {'claim': claim, 'sources': [str(s['reference']) for s in clean_sources],
                'issues': issues, 'verdict': verdict,
                'note_ar': 'لا عرض لادّعاء بدون مصدر — حكم محلي حتمي.'}

    # --------------------------------------- 121 situational dialogue
    def set_dialogue_mode(self, mode: str) -> dict[str, Any]:
        self._require('situational_dialogue')
        mode = str(mode or '').strip().lower()
        if mode not in _DIALOGUE_MODES:
            raise ValueError('الأنماط المتاحة: ' + ', '.join(_DIALOGUE_MODES))
        self.data['dialogue_mode'] = mode
        self._save()
        return {'mode': mode, 'policy': dict(_DIALOGUE_MODES[mode])}

    def should_interrupt(self, incoming_priority: str = 'normal') -> dict[str, Any]:
        self._require('situational_dialogue')
        mode = str(self.data.get('dialogue_mode') or 'casual')
        policy = _DIALOGUE_MODES.get(mode, _DIALOGUE_MODES['casual'])
        level = _NOTIFICATION_PRIORITIES.get(str(incoming_priority or 'normal').strip().lower(), 2)
        allowed = policy['barge_in'] and (level >= 3 or mode == 'casual')
        return {'mode': mode, 'incoming_priority': level, 'interrupt_allowed': allowed,
                'reason_ar': 'مسموع في النمط الحالي.' if allowed else 'المقاطعة ممنوعة في هذا النمط.'}

    def dialogue_policy(self) -> dict[str, Any]:
        self._require('situational_dialogue')
        mode = str(self.data.get('dialogue_mode') or 'casual')
        return {'mode': mode, 'policy': dict(_DIALOGUE_MODES[mode])}

    # --------------------------------------- 132 disaster continuity
    def create_checkpoint(self, state: dict[str, Any]) -> dict[str, Any]:
        self._require('disaster_continuity')
        digest = json.dumps(state or {}, ensure_ascii=False, sort_keys=True, default=str)
        checkpoint = {'id': int(self.data.get('checkpoint_seq', 0) or 0) + 1,
                      'hash': hashlib.sha256(digest.encode('utf-8')).hexdigest()[:16],
                      'keys': sorted((state or {}).keys()), 'created_at': self._now()}
        self.data['last_checkpoint'] = checkpoint
        self.data['checkpoint_seq'] = checkpoint['id']
        self._save()
        return dict(checkpoint)

    def recovery_plan(self, incident: str) -> dict[str, Any]:
        self._require('disaster_continuity')
        incident = str(incident or '').strip()
        if not incident:
            raise ValueError('وصف الحادثة مطلوب.')
        checkpoint = self.data.get('last_checkpoint')
        steps = [
            {'step': 1, 'action_ar': 'أوقف الكتابة الجديدة واحفظ نسخة من lok_data.'},
            {'step': 2, 'action_ar': 'تحقّق من سلامة آخر checkpoint: ' + (checkpoint['hash'] if checkpoint else 'لا يوجد')},
            {'step': 3, 'action_ar': 'استعد الحالة من snapshot مؤكَّد ثم أعد تشغيل المهام.'},
            {'step': 4, 'action_ar': 'شغّل فحص سلامة دوري وسجّل الحادثة في السجل.'},
        ]
        return {'incident': incident, 'checkpoint_available': bool(checkpoint),
                'checkpoint': checkpoint, 'steps': steps,
                'note_ar': 'دليل استرجاع فقط — لا تنفيذ تلقائي في هذه البيئة.'}

    # --------------------------------------- 140 release manager
    def bump_version(self, version: str, kind: str) -> dict[str, Any]:
        self._require('release_manager')
        major, minor, patch = self.parse_version(version)
        kind = str(kind or '').strip().lower()
        if kind == 'major':
            major, minor, patch = major + 1, 0, 0
        elif kind == 'minor':
            minor, patch = minor + 1, 0
        elif kind == 'patch':
            patch += 1
        else:
            raise ValueError('نوع الترقية يجب أن يكون: major, minor, patch')
        return {'previous': version, 'kind': kind, 'next': f'{major}.{minor}.{patch}'}

    def generate_changelog(self, messages: list[str]) -> dict[str, Any]:
        self._require('release_manager')
        groups: dict[str, list[str]] = {}
        for raw in messages or []:
            message = str(raw).strip()
            if not message:
                continue
            prefix = message.split(':', 1)[0].strip().lower()
            bucket = prefix if any(name == prefix for name, _ in _COMMIT_PREFIXES) else 'other'
            groups.setdefault(bucket, []).append(message)
        lines = ['# سجل التغييرات', '']
        for name, label in _COMMIT_PREFIXES:
            if groups.get(name):
                lines.append(f'## {name} ({label})')
                lines.extend(f'- {m}' for m in groups[name])
                lines.append('')
        if groups.get('other'):
            lines.append('## other (أخرى)')
            lines.extend(f'- {m}' for m in groups['other'])
            lines.append('')
        return {'groups': {k: len(v) for k, v in groups.items()},
                'markdown': '\n'.join(lines).rstrip() + '\n'}

    def record_release(self, version: str, notes: str) -> dict[str, Any]:
        self._require('release_manager')
        parsed = self.parse_version(version)
        releases = self.data.get('releases')
        releases = releases if isinstance(releases, list) else []
        entry = {'version': f'{parsed[0]}.{parsed[1]}.{parsed[2]}', 'notes': str(notes or ''),
                 'released_at': self._now()}
        if any(r['version'] == entry['version'] for r in releases):
            raise ValueError('الإصدار مسجّل بالفعل.')
        releases.append(entry)
        releases.sort(key=lambda r: [int(x) for x in r['version'].split('.')], reverse=True)
        self.data['releases'] = releases
        self._save()
        return dict(entry)

    def list_releases(self) -> list[dict[str, Any]]:
        self._require('release_manager')
        releases = self.data.get('releases')
        return [dict(r) for r in releases] if isinstance(releases, list) else []
