"""Local-first services for LOKY group 8 (25 remaining locally-implementable features).

Same contract as groups 1-7: explicit feature gates, JSON persistence inside the
project directory, deterministic logic, no hidden network calls and no execution
of arbitrary content.

Catalog feature: LOKY-053.
Catalog feature: LOKY-055.
Catalog feature: LOKY-056.
Catalog feature: LOKY-057.
Catalog feature: LOKY-058.
Catalog feature: LOKY-060.
Catalog feature: LOKY-062.
Catalog feature: LOKY-065.
Catalog feature: LOKY-071.
Catalog feature: LOKY-073.
Catalog feature: LOKY-074.
Catalog feature: LOKY-081.
Catalog feature: LOKY-092.
Catalog feature: LOKY-095.
Catalog feature: LOKY-099.
Catalog feature: LOKY-107.
Catalog feature: LOKY-108.
Catalog feature: LOKY-112.
Catalog feature: LOKY-125.
Catalog feature: LOKY-127.
Catalog feature: LOKY-135.
Catalog feature: LOKY-139.
Catalog feature: LOKY-141.
Catalog feature: LOKY-142.
Catalog feature: LOKY-143.

GitHub reference designs adopted (docs/research/FEATURE_115_GITHUB_SOURCES_2026-12-10_AR.md):
  053 simulation lab: NASA-style trial/verdict loops with mean and tolerance gates.
  055 adaptive UI: frequency-ranked panel ordering like VS Code command palette.
  056 research lab: OpenHands style decomposed research steps over safe sources.
  057 rights manager: SPDX license registry with usage verdict rules.
  058 evolution map: release-please milestone timeline with capability counts.
  060 resource manager: netdata style component budgets and top consumers.
  062 compatibility lab: packaging specifiers (>=,<,==) evaluation without installs.
  065 smart permissions: deny-by-default RBAC like OAuth scopes.
  071 parallel solutions: multi-armed ranking of approaches by cost/speed/risk.
  073 hidden dependencies: ast-based import classification (stdlib/local/third-party).
  074 sandboxed experiments: manifest allowlist review before any step runs.
  081 temporal flow: moving-average workflow forecast with bottleneck detection.
  092 graduated autonomy: 5-level autonomy ladder with per-action minimums.
  095 digital world model: entity-attribute store with filtered queries.
  099 self development lab: weakest-first practice plan with level caps.
  107 dynamic persona: bounded trait drift from interaction impacts.
  108 expressive comms: tone templates (formal/friendly/urgent) composition.
  112 command center: aggregate subsystem status with escalation list.
  125 game dev studio: mechanics budget and balance check (game design docs).
  127 video director: storyboard timeline planning without rendering.
  135 personal decision log: expected vs actual hit-rate calibration.
  139 setup engineer: topological install order with rollback steps.
  141 isolated plugins: capability manifests with explicit approval for exec.
  142 data control: sensitivity levels with export/delete approval gates.
  143 accessibility system: profile presets and UI property violation checks.
"""
from __future__ import annotations

import ast
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FEATURES = [
    (53, 'مختبر المحاكاة العلمية', 'simulation_lab'),
    (55, 'الواجهة المتكيفة', 'adaptive_ui'),
    (56, 'مختبر البحث والاكتشاف', 'research_lab'),
    (57, 'مدير الحقوق والمصادر', 'rights_manager'),
    (58, 'خريطة تطور LOKY', 'evolution_map'),
    (60, 'مدير استهلاك الموارد', 'resource_manager'),
    (62, 'مختبر توافق البرامج', 'compatibility_lab'),
    (65, 'نظام الصلاحيات الذكي', 'smart_permissions'),
    (71, 'الحلول المتوازية', 'parallel_solutions'),
    (73, 'اكتشاف الاعتماديات الخفية', 'hidden_dependencies'),
    (74, 'بيئة تجارب معزولة', 'sandbox_env'),
    (81, 'الإدراك الزمني والتنبؤ بسير العمل', 'temporal_flow'),
    (92, 'الاستقلال التدريجي', 'graduated_autonomy'),
    (95, 'نموذج العالم الرقمي', 'world_model'),
    (99, 'مختبر تطوير الذات', 'self_dev_lab'),
    (107, 'الشخصية الديناميكية المتطورة', 'dynamic_persona'),
    (108, 'التواصل التعبيري المتكامل', 'expressive_comms'),
    (112, 'مركز القيادة الشامل', 'command_center'),
    (125, 'استوديو تطوير الألعاب', 'game_dev_studio'),
    (127, 'مخرج الفيديو الذكي', 'video_director'),
    (135, 'سجل القرارات والنتائج الشخصية', 'personal_decision_log'),
    (139, 'مهندس التثبيت والتجهيز الذاتي', 'setup_engineer'),
    (141, 'مختبر الإضافات المعزول', 'isolated_plugins'),
    (142, 'مركز التحكم الكامل في البيانات', 'data_control'),
    (143, 'نظام سهولة الوصول والتفاعل', 'accessibility_system'),
]

_RESEARCH_SOURCES = ('local_files', 'project_repo', 'local_knowledge_base', 'documentation_cache', 'experiment_log')
_KNOWN_LICENSES = {
    'mit': 'permissive', 'apache-2.0': 'permissive', 'bsd-3-clause': 'permissive',
    'mpl-2.0': 'weak_copyleft', 'lgpl-3.0': 'weak_copyleft', 'gpl-3.0': 'strong_copyleft',
    'agpl-3.0': 'strong_copyleft', 'proprietary': 'closed', 'unlicense': 'public_domain',
}
_AUTONOMY_LEVELS = {'watch': 0, 'suggest': 1, 'ask': 2, 'limited_act': 3, 'full_act': 4}
_ACTION_MIN = {'read': 0, 'suggest': 1, 'modify_settings': 2, 'run_tool': 3, 'delete_data': 4}
_TONES = {
    'formal': {'open': 'تحية طيبة،', 'close': 'مع التقدير.', 'markers': ['رسمي']},
    'friendly': {'open': 'أهلاً!', 'close': 'لو محتاج أي حاجة قولي.', 'markers': ['ودّي']},
    'urgent': {'open': '⚠️ عاجل:', 'close': 'المطلوب التصرف الآن.', 'markers': ['عاجل', 'عالي الأولوية']},
}
_STATUS_SEVERITY = {'healthy': 0, 'unknown': 1, 'degraded': 2, 'critical': 3}
_DATA_LEVELS = {'public': 0, 'internal': 1, 'sensitive': 2, 'restricted': 3}
_PLUGIN_PERMS = ('read_files', 'write_files', 'network', 'system_exec')
_PLUGIN_ACTIONS = {'read': 'read_files', 'write': 'write_files', 'fetch': 'network', 'execute': 'system_exec'}


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, float(value)))


class GroupEightServices:
    GROUP_KEY = 'group8'

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'group8'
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
            raise RuntimeError('الميزة أو المجموعة الثامنة متوقفة. فعّلها من مركز المهارات.')

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    # --------------------------------------------- 53 simulation lab
    def create_simulation(self, name: str, hypothesis: str, expected: float, tolerance: float = 0.1) -> dict[str, Any]:
        self._require('simulation_lab')
        name, hypothesis = str(name or '').strip(), str(hypothesis or '').strip()
        if not name or not hypothesis:
            raise ValueError('اسم التجربة والفرضية مطلوبان.')
        sims = self.data.setdefault('simulations', [])
        sim = {'id': len(sims) + 1, 'name': name, 'hypothesis': hypothesis,
               'expected': float(expected), 'tolerance': float(tolerance),
               'trials': [], 'created_at': self._now()}
        sims.append(sim)
        self._save()
        return dict(sim)

    def record_trial(self, sim_id: int, value: float) -> dict[str, Any]:
        self._require('simulation_lab')
        for sim in self.data.get('simulations', []):
            if sim['id'] == int(sim_id):
                sim['trials'].append(float(value))
                self._save()
                return {'id': sim['id'], 'trials': len(sim['trials']), 'last': float(value)}
        raise KeyError(f'لا توجد تجربة برقم {sim_id}.')

    def conclude_simulation(self, sim_id: int) -> dict[str, Any]:
        self._require('simulation_lab')
        for sim in self.data.get('simulations', []):
            if sim['id'] == int(sim_id):
                trials = sim['trials']
                if len(trials) < 3:
                    raise RuntimeError('الاستنتاج يحتاج 3 محاولات على الأقل — لا استنتاج بلا دليل.')
                mean = sum(trials) / len(trials)
                variance = sum((x - mean) ** 2 for x in trials) / len(trials)
                tol = sim['tolerance'] * max(1.0, abs(sim['expected']))
                supported = abs(mean - sim['expected']) <= tol
                sim['verdict'] = 'supported' if supported else 'refuted'
                self._save()
                return {'id': sim['id'], 'trials': len(trials), 'mean': round(mean, 4),
                        'std': round(variance ** 0.5, 4), 'expected': sim['expected'],
                        'verdict': sim['verdict'],
                        'note_ar': 'الحكم حتمي بمتوسط المحاولات مقابل نطاق التسامح.'}
        raise KeyError(f'لا توجد تجربة برقم {sim_id}.')

    # --------------------------------------------- 55 adaptive ui
    def record_ui_action(self, action: str) -> dict[str, Any]:
        self._require('adaptive_ui')
        action = str(action or '').strip()
        if not action:
            raise ValueError('اسم الإجراء مطلوب.')
        counts = self.data.setdefault('ui_actions', {})
        counts[action] = int(counts.get(action, 0)) + 1
        self._save()
        return {'action': action, 'count': counts[action]}

    def adaptive_layout(self, min_usage: int = 2) -> dict[str, Any]:
        self._require('adaptive_ui')
        counts = self.data.get('ui_actions', {}) or {}
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        hot = [a for a, c in ranked if c >= int(min_usage)]
        rest = [a for a, c in ranked if c < int(min_usage)]
        return {'recommended_order': hot + rest, 'hot_panels': hot,
                'cold_panels': rest, 'note_ar': 'الترتيب حتمي حسب تكرار الاستخدام.'}

    # --------------------------------------------- 56 research lab
    def plan_research(self, question: str, sources: list[str]) -> dict[str, Any]:
        self._require('research_lab')
        question = str(question or '').strip()
        if not question:
            raise ValueError('سؤال البحث مطلوب.')
        clean = [s for s in (sources or []) if s in _RESEARCH_SOURCES]
        if not clean:
            raise ValueError('المصادر يجب أن تكون من القائمة الآمنة: ' + ', '.join(_RESEARCH_SOURCES))
        steps = ['جمع المصادر', 'استخراج الحقائق', 'تقاطع التحقق', 'توليف التقرير']
        return {'question': question, 'sources': clean, 'steps': steps,
                'consent_required': True,
                'note_ar': 'بحث محلي فقط — لا شبكة ولا تنفيذ تلقائي.'}

    def record_finding(self, question: str, finding: str, confidence: float) -> dict[str, Any]:
        self._require('research_lab')
        question, finding = str(question or '').strip(), str(finding or '').strip()
        if not question or not finding:
            raise ValueError('السؤال والنتيجة مطلوبان.')
        conf = _clamp(float(confidence or 0))
        findings = self.data.setdefault('findings', [])
        entry = {'question': question, 'finding': finding, 'confidence': round(conf, 3),
                 'created_at': self._now()}
        findings.append(entry)
        self._save()
        return dict(entry)

    def research_report(self) -> dict[str, Any]:
        self._require('research_lab')
        findings = self.data.get('findings', []) or []
        grouped: dict[str, list[str]] = {}
        for f in findings:
            grouped.setdefault(f['question'], []).append(f['finding'])
        avg = round(sum(f['confidence'] for f in findings) / len(findings), 3) if findings else 0.0
        return {'findings_count': len(findings), 'by_question': grouped, 'avg_confidence': avg}

    # --------------------------------------------- 57 rights manager
    def register_source(self, name: str, url: str, license_key: str) -> dict[str, Any]:
        self._require('rights_manager')
        name, license_key = str(name or '').strip(), str(license_key or '').strip().lower()
        if not name:
            raise ValueError('اسم المصدر مطلوب.')
        if license_key not in _KNOWN_LICENSES:
            raise ValueError('رخصة غير معروفة. المعروف: ' + ', '.join(sorted(_KNOWN_LICENSES)))
        sources = self.data.setdefault('sources', [])
        entry = {'id': len(sources) + 1, 'name': name, 'url': str(url or '').strip(),
                 'license': license_key, 'kind': _KNOWN_LICENSES[license_key]}
        sources.append(entry)
        self._save()
        return dict(entry)

    def usage_verdict(self, source_name: str, use: str) -> dict[str, Any]:
        self._require('rights_manager')
        use = str(use or '').strip().lower()
        if use not in ('internal', 'redistribute', 'modify'):
            raise ValueError('نوع الاستخدام: internal أو redistribute أو modify.')
        for s in self.data.get('sources', []):
            if s['name'] == str(source_name or '').strip():
                kind, verdict = s['kind'], 'allowed'
                if kind == 'closed' and use != 'internal':
                    verdict = 'forbidden'
                elif kind == 'strong_copyleft' and use in ('redistribute', 'modify'):
                    verdict = 'allowed_with_copyleft'
                elif kind in ('weak_copyleft',) and use == 'redistribute':
                    verdict = 'allowed_with_attribution'
                elif kind in ('permissive', 'public_domain') and use != 'internal':
                    verdict = 'allowed_with_attribution'
                return {'source': s['name'], 'use': use, 'verdict': verdict,
                        'note_ar': 'قواعد حتمية على سجل الرخص الموثوقة.'}
        raise KeyError(f'المصدر غير مسجل: {source_name}')

    def sources_report(self) -> dict[str, Any]:
        self._require('rights_manager')
        sources = self.data.get('sources', []) or []
        kinds: dict[str, int] = {}
        for s in sources:
            kinds[s['kind']] = kinds.get(s['kind'], 0) + 1
        return {'sources': len(sources), 'by_kind': kinds}

    # --------------------------------------------- 58 evolution map
    def record_milestone(self, version: str, description: str, capabilities: int) -> dict[str, Any]:
        self._require('evolution_map')
        version = str(version or '').strip()
        if not version:
            raise ValueError('رقم الإصدار مطلوب.')
        milestones = self.data.setdefault('milestones', [])
        entry = {'version': version, 'description': str(description or '').strip(),
                 'capabilities': max(0, int(capabilities or 0)), 'created_at': self._now()}
        milestones.append(entry)
        self._save()
        return dict(entry)

    def evolution_map(self) -> dict[str, Any]:
        self._require('evolution_map')
        milestones = self.data.get('milestones', []) or []
        total = sum(m['capabilities'] for m in milestones)
        return {'timeline': milestones, 'milestones': len(milestones),
                'capabilities_total': total,
                'note_ar': 'خريطة التطور تُبنى من المحطات المسجلة محليًا.'}

    # --------------------------------------------- 60 resource manager
    def track_usage(self, component: str, cpu_pct: float, ram_mb: float) -> dict[str, Any]:
        self._require('resource_manager')
        component = str(component or '').strip()
        if not component:
            raise ValueError('اسم المكوّن مطلوب.')
        cpu, ram = float(cpu_pct or 0), float(ram_mb or 0)
        if not 0 <= cpu <= 100:
            raise ValueError('نسبة المعالج يجب أن تكون بين 0 و100.')
        if ram < 0:
            raise ValueError('الذاكرة لا يمكن أن تكون سالبة.')
        usage = self.data.setdefault('usage', {})
        usage[component] = {'cpu_pct': cpu, 'ram_mb': ram, 'updated_at': self._now()}
        self._save()
        return dict(usage[component], component=component)

    def budget_report(self, cpu_budget: float = 80.0, ram_budget_mb: float = 1024.0) -> dict[str, Any]:
        self._require('resource_manager')
        usage = self.data.get('usage', {}) or {}
        rows = []
        for name, u in usage.items():
            rows.append({'component': name, 'cpu_pct': u['cpu_pct'], 'ram_mb': u['ram_mb'],
                         'cpu_over': u['cpu_pct'] > float(cpu_budget),
                         'ram_over': u['ram_mb'] > float(ram_budget_mb)})
        top = sorted(rows, key=lambda r: -r['ram_mb'])[:3]
        over = [r['component'] for r in rows if r['cpu_over'] or r['ram_over']]
        return {'rows': rows, 'top_consumers': top, 'over_budget': over,
                'verdict': 'over' if over else 'ok'}

    # --------------------------------------------- 62 compatibility lab
    @staticmethod
    def _clause_ok(version: tuple[int, ...], op: str, target: tuple[int, ...]) -> bool:
        if op == '>=':
            return version >= target
        if op == '>':
            return version > target
        if op == '<=':
            return version <= target
        if op == '<':
            return version < target
        if op == '==':
            return version == target
        if op == '!=':
            return version != target
        raise ValueError('معامل إصدار غير مدعوم: ' + op)

    def check_compatibility(self, package: str, requires_python: str, python_version: str = '3.12') -> dict[str, Any]:
        self._require('compatibility_lab')
        package = str(package or '').strip()
        if not package:
            raise ValueError('اسم الحزمة مطلوب.')
        current = tuple(int(x) for x in str(python_version).split('.'))
        spec = str(requires_python or '').strip()
        if not spec:
            return {'package': package, 'verdict': 'compatible',
                    'note_ar': 'لا قيود إصدار معلنة.'}
        ok = True
        checked = []
        for clause in spec.split(','):
            clause = clause.strip()
            m = []
            for ch in clause:
                if ch in '<>=!' and (not m or m[-1] in '<>=!'):
                    m.append(ch)
            op = ''.join(m)
            num = clause[len(op):].strip()
            try:
                target = tuple(int(x) for x in num.split('.'))
            except ValueError:
                return {'package': package, 'verdict': 'unknown',
                        'note_ar': 'مواصفة إصدار غير مفهومة: ' + clause}
            ok = ok and self._clause_ok(current, op, target)
            checked.append(clause)
        return {'package': package, 'requires_python': spec, 'checked': checked,
                'python': python_version,
                'verdict': 'compatible' if ok else 'incompatible'}

    def compatibility_report(self) -> dict[str, Any]:
        self._require('compatibility_lab')
        checks = self.data.get('compat_checks', []) or []
        counts: dict[str, int] = {}
        for c in checks:
            counts[c['verdict']] = counts.get(c['verdict'], 0) + 1
        return {'checks': len(checks), 'by_verdict': counts}

    # --------------------------------------------- 65 smart permissions
    _ROLES = {'viewer': 0, 'operator': 1, 'admin': 2}

    def grant(self, user: str, capability: str, role: str = 'operator') -> dict[str, Any]:
        self._require('smart_permissions')
        user, capability = str(user or '').strip(), str(capability or '').strip()
        if not user or not capability:
            raise ValueError('المستخدم والقدرة مطلوبان.')
        if role not in self._ROLES:
            raise ValueError('الأدوار المتاحة: ' + ', '.join(self._ROLES))
        grants = self.data.setdefault('grants', {})
        grants.setdefault(user, {})[capability] = role
        self._save()
        return {'user': user, 'capability': capability, 'role': role}

    def check(self, user: str, capability: str, required_role: str = 'operator') -> dict[str, Any]:
        self._require('smart_permissions')
        if required_role not in self._ROLES:
            raise ValueError('دور غير معروف: ' + required_role)
        have = (self.data.get('grants', {}) or {}).get(str(user or ''), {}).get(str(capability or ''))
        allowed = have is not None and self._ROLES[have] >= self._ROLES[required_role]
        return {'user': user, 'capability': capability, 'granted_role': have,
                'required_role': required_role, 'allowed': allowed,
                'note_ar': 'الافتراضي رفض — كل منح مسجل صراحة.'}

    def revoke(self, user: str, capability: str) -> dict[str, Any]:
        self._require('smart_permissions')
        grants = self.data.get('grants', {}) or {}
        if user not in grants or capability not in grants[user]:
            raise KeyError(f'لا يوجد منح لهذه القدرة: {user}/{capability}')
        del grants[user][capability]
        self._save()
        return {'user': user, 'capability': capability, 'revoked': True}

    # --------------------------------------------- 71 parallel solutions
    def fan_out(self, problem: str, approaches: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('parallel_solutions')
        problem = str(problem or '').strip()
        if not problem:
            raise ValueError('وصف المشكلة مطلوب.')
        if not approaches or len(approaches) < 2:
            raise ValueError('الحلول المتوازية تحتاج مسارين على الأقل للمقارنة.')
        ranked = []
        for a in approaches:
            name = str(a.get('name') or '').strip()
            if not name:
                raise ValueError('كل مسار يحتاج اسمًا.')
            speed = float(a.get('speed', 0))
            cost = float(a.get('cost', 0))
            risk = float(a.get('risk', 0))
            score = round(speed * 2 - cost - risk, 3)
            ranked.append({'name': name, 'score': score,
                           'speed': speed, 'cost': cost, 'risk': risk})
        ranked.sort(key=lambda r: -r['score'])
        return {'problem': problem, 'ranked': ranked, 'chosen': ranked[0]['name'],
                'note_ar': 'الترتيب: السرعة تُضاعف، والتكلفة والمخاطرة تُخصم.'}

    # --------------------------------------------- 73 hidden dependencies
    def scan_imports(self, code: str) -> dict[str, Any]:
        self._require('hidden_dependencies')
        try:
            tree = ast.parse(str(code or ''))
        except SyntaxError as exc:
            raise ValueError('الكود لا يقبل التحليل النحوي: ' + str(exc))
        stdlib = getattr(sys, 'stdlib_module_names', frozenset())
        seen, imports = {}, []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split('.')[0]
                    imports.append({'module': alias.name, 'root': root, 'line': node.lineno})
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split('.')[0]
                    imports.append({'module': node.module, 'root': root, 'line': node.lineno})
                if node.level:
                    imports.append({'module': '.' * node.level, 'root': '__relative__', 'line': node.lineno})
        for item in imports:
            seen[item['root']] = seen.get(item['root'], 0) + 1
        classified = []
        for item in imports:
            root = item['root']
            if root == '__relative__':
                kind = 'local'
            elif root in stdlib:
                kind = 'stdlib'
            else:
                kind = 'third_party'
            classified.append(dict(item, kind=kind))
        duplicates = sorted(r for r, c in seen.items() if c > 1)
        return {'imports': classified, 'counts': {
                    k: sum(1 for i in classified if i['kind'] == k)
                    for k in ('stdlib', 'third_party', 'local')},
                'duplicate_roots': duplicates,
                'note_ar': 'تحليل نحوي فقط — لا استيراد ولا تنفيذ للكود.'}

    # --------------------------------------------- 74 sandbox env
    def create_sandbox(self, name: str, allowed_paths: list[str]) -> dict[str, Any]:
        self._require('sandbox_env')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم البيئة المعزولة مطلوب.')
        paths = [str(p).strip() for p in (allowed_paths or []) if str(p).strip()]
        if not paths:
            raise ValueError('السماحيات فارغة — البيئة المعزولة تحتاج قائمة مسارات محددة.')
        sandboxes = self.data.setdefault('sandboxes', {})
        sandboxes[name] = {'allowed_paths': paths, 'created_at': self._now()}
        self._save()
        return {'name': name, 'allowed_paths': paths}

    def review_sandbox_plan(self, name: str, steps: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('sandbox_env')
        sandbox = (self.data.get('sandboxes', {}) or {}).get(str(name or '').strip())
        if sandbox is None:
            raise KeyError(f'لا توجد بيئة معزولة بهذا الاسم: {name}')
        reviewed = []
        for step in steps or []:
            path = str(step.get('path') or '').strip()
            action = str(step.get('action') or '').strip()
            allowed = any(path == p or path.startswith(p.rstrip('/') + '/') for p in sandbox['allowed_paths'])
            reviewed.append({'path': path, 'action': action,
                             'verdict': 'approved' if allowed else 'forbidden'})
        blocked = any(r['verdict'] == 'forbidden' for r in reviewed)
        return {'sandbox': name, 'steps': reviewed,
                'plan_status': 'blocked' if blocked else 'approved',
                'note_ar': 'مراجعة خطة فقط — لا يُنفّذ أي شيء هنا.'}

    # --------------------------------------------- 81 temporal flow
    def record_step(self, workflow: str, step: str, duration_s: float) -> dict[str, Any]:
        self._require('temporal_flow')
        workflow, step = str(workflow or '').strip(), str(step or '').strip()
        if not workflow or not step:
            raise ValueError('اسم سير العمل والخطوة مطلوبان.')
        duration = float(duration_s or 0)
        if duration < 0:
            raise ValueError('المدة لا يمكن أن تكون سالبة.')
        flows = self.data.setdefault('workflows', {})
        flow = flows.setdefault(workflow, {})
        flow.setdefault(step, []).append(duration)
        self._save()
        return {'workflow': workflow, 'step': step, 'samples': len(flow[step])}

    def workflow_forecast(self, workflow: str) -> dict[str, Any]:
        self._require('temporal_flow')
        flow = (self.data.get('workflows', {}) or {}).get(str(workflow or '').strip())
        if not flow:
            raise KeyError(f'لا يوجد سير عمل مسجل: {workflow}')
        stats = []
        for step, samples in flow.items():
            avg = sum(samples) / len(samples)
            stats.append({'step': step, 'avg_s': round(avg, 3), 'samples': len(samples)})
        bottleneck = max(stats, key=lambda s: s['avg_s'])
        eta = round(sum(s['avg_s'] for s in stats), 3)
        all_samples = [x for samples in flow.values() for x in samples]
        half = max(1, len(all_samples) // 2)
        first_half = sum(all_samples[:half]) / half
        second_half = sum(all_samples[half:]) / max(1, len(all_samples) - half)
        trend = 'improving' if second_half < first_half else ('slowing' if second_half > first_half else 'stable')
        return {'workflow': workflow, 'steps': stats, 'bottleneck': bottleneck['step'],
                'eta_seconds': eta, 'trend': trend}

    # --------------------------------------------- 92 graduated autonomy
    def set_autonomy(self, level: str) -> dict[str, Any]:
        self._require('graduated_autonomy')
        level = str(level or '').strip().lower()
        if level not in _AUTONOMY_LEVELS:
            raise ValueError('المستويات المتاحة: ' + ', '.join(_AUTONOMY_LEVELS))
        self.data['autonomy_level'] = level
        self._save()
        return {'level': level, 'rank': _AUTONOMY_LEVELS[level]}

    def can(self, action: str) -> dict[str, Any]:
        self._require('graduated_autonomy')
        if action not in _ACTION_MIN:
            raise ValueError('أفعال غير معروفة. المتاح: ' + ', '.join(_ACTION_MIN))
        level = str(self.data.get('autonomy_level') or 'watch')
        required = _ACTION_MIN[action]
        current = _AUTONOMY_LEVELS.get(level, 0)
        allowed = current >= required
        approval = action == 'delete_data' and allowed
        return {'action': action, 'current_level': level, 'required_rank': required,
                'allowed': allowed, 'human_approval_also_required': approval,
                'note_ar': 'حذف البيانات يحتاج مستوى كاملًا + موافقة بشرية دائمًا.'}

    # --------------------------------------------- 95 world model
    def update_entity(self, name: str, attributes: dict[str, Any]) -> dict[str, Any]:
        self._require('world_model')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم الكيان مطلوب.')
        entities = self.data.setdefault('entities', {})
        entry = entities.setdefault(name, {})
        for k, v in (attributes or {}).items():
            entry[str(k)] = v
        entry['updated_at'] = self._now()
        self._save()
        return {'name': name, 'attributes': dict(entry)}

    def query_world(self, filter_attrs: dict[str, Any] | None = None) -> dict[str, Any]:
        self._require('world_model')
        entities = self.data.get('entities', {}) or {}
        matches = {}
        for name, attrs in entities.items():
            if all(attrs.get(str(k)) == v for k, v in (filter_attrs or {}).items()):
                matches[name] = {k: v for k, v in attrs.items() if k != 'updated_at'}
        return {'entities': len(entities), 'matches': matches}

    # --------------------------------------------- 99 self dev lab
    def add_skill(self, skill: str, level: int = 0, target: int = 5) -> dict[str, Any]:
        self._require('self_dev_lab')
        skill = str(skill or '').strip()
        if not skill:
            raise ValueError('اسم المهارة مطلوب.')
        skills = self.data.setdefault('skills', {})
        skills[skill] = {'level': max(0, int(level or 0)), 'target': max(1, int(target or 5)),
                         'practice_hours': 0.0}
        self._save()
        return dict(skills[skill], skill=skill)

    def practice(self, skill: str, hours: float) -> dict[str, Any]:
        self._require('self_dev_lab')
        skills = self.data.get('skills', {}) or {}
        if skill not in skills:
            raise KeyError(f'مهارة غير مسجلة: {skill}')
        entry = skills[skill]
        entry['practice_hours'] = round(entry['practice_hours'] + max(0.0, float(hours or 0)), 2)
        gained = int(entry['practice_hours'] // 2)
        entry['level'] = min(entry['target'], entry['level'] + gained)
        self._save()
        return dict(entry, skill=skill)

    def development_plan(self) -> dict[str, Any]:
        self._require('self_dev_lab')
        skills = self.data.get('skills', {}) or {}
        pending = sorted(((s, e) for s, e in skills.items() if e['level'] < e['target']),
                         key=lambda kv: (kv[1]['level'], kv[0]))
        return {'weakest_first': [{'skill': s, 'level': e['level'], 'target': e['target'],
                                   'hours_to_next': round(max(0.0, 2 - (e['practice_hours'] % 2)), 1)}
                                  for s, e in pending],
                'note_ar': 'الخطة: الأضعف أولًا — كل ساعتين ترفع مستوى حتى السقف.'}

    # --------------------------------------------- 107 dynamic persona
    _TRAITS = ('humor', 'patience', 'detail', 'initiative')

    def apply_interaction(self, impacts: dict[str, float]) -> dict[str, Any]:
        self._require('dynamic_persona')
        traits = self.data.setdefault('persona_traits', {t: 50.0 for t in self._TRAITS})
        history = self.data.setdefault('persona_history', [])
        applied = {}
        for trait, delta in (impacts or {}).items():
            if trait not in self._TRAITS:
                raise ValueError('سمات الشخصية المتاحة: ' + ', '.join(self._TRAITS))
            traits[trait] = round(_clamp(traits[trait] + float(delta or 0)), 2)
            applied[trait] = traits[trait]
        history.append({'impacts': applied, 'created_at': self._now()})
        self._save()
        return {'traits': traits, 'interactions': len(history)}

    def persona_snapshot(self) -> dict[str, Any]:
        self._require('dynamic_persona')
        traits = self.data.get('persona_traits', {}) or {}
        dominant = max(traits.items(), key=lambda kv: kv[1])[0] if traits else None
        return {'traits': traits, 'dominant_trait': dominant,
                'interactions': len(self.data.get('persona_history', []) or [])}

    def reset_persona(self) -> dict[str, Any]:
        self._require('dynamic_persona')
        self.data['persona_traits'] = {t: 50.0 for t in self._TRAITS}
        self.data['persona_history'] = []
        self._save()
        return {'traits': self.data['persona_traits'], 'note_ar': 'أعيد ضبط الشخصية للمحايد.'}

    # --------------------------------------------- 108 expressive comms
    def compose_message(self, text: str, tone: str = 'friendly', audience: str = 'user') -> dict[str, Any]:
        self._require('expressive_comms')
        text = str(text or '').strip()
        if not text:
            raise ValueError('نص الرسالة مطلوب.')
        tone = str(tone or '').strip().lower()
        if tone not in _TONES:
            raise ValueError('الأنماط المتاحة: ' + ', '.join(_TONES))
        spec = _TONES[tone]
        return {'composed': f"{spec['open']} {text} {spec['close']}", 'tone': tone,
                'audience': str(audience or 'user').strip() or 'user', 'markers': spec['markers']}

    # --------------------------------------------- 112 command center
    def register_system(self, name: str, status: str = 'unknown') -> dict[str, Any]:
        self._require('command_center')
        name, status = str(name or '').strip(), str(status or '').strip().lower()
        if not name:
            raise ValueError('اسم النظام مطلوب.')
        if status not in _STATUS_SEVERITY:
            raise ValueError('الحالات المتاحة: ' + ', '.join(_STATUS_SEVERITY))
        systems = self.data.setdefault('systems', {})
        systems[name] = {'status': status, 'updated_at': self._now()}
        self._save()
        return {'name': name, 'status': status}

    def center_status(self) -> dict[str, Any]:
        self._require('command_center')
        systems = self.data.get('systems', {}) or {}
        counts: dict[str, int] = {}
        worst, worst_sev = None, -1
        for name, s in systems.items():
            sev = _STATUS_SEVERITY[s['status']]
            counts[s['status']] = counts.get(s['status'], 0) + 1
            if sev > worst_sev:
                worst, worst_sev = name, sev
        escalation = [n for n, s in systems.items() if _STATUS_SEVERITY[s['status']] >= 2]
        return {'systems': len(systems), 'by_status': counts,
                'worst_system': worst, 'escalation_list': escalation,
                'overall': 'critical' if worst_sev == 3 else ('degraded' if worst_sev == 2 else 'ok')}

    # --------------------------------------------- 125 game dev studio
    def design_game(self, name: str, mechanics: list[dict[str, Any]], budget: float = 100.0) -> dict[str, Any]:
        self._require('game_dev_studio')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم اللعبة مطلوب.')
        if not mechanics:
            raise ValueError('اللعبة تحتاج آلية لعب واحدة على الأقل.')
        used = 0.0
        clean = []
        for m in mechanics:
            mname = str(m.get('name') or '').strip()
            cost = float(m.get('cost', 0))
            if not mname:
                raise ValueError('كل آلية تحتاج اسمًا.')
            used += cost
            clean.append({'name': mname, 'cost': round(cost, 2)})
        if used > float(budget):
            raise ValueError(f'ميزانية التوازن تجاوزت: {round(used, 2)} > {budget}')
        games = self.data.setdefault('games', [])
        game = {'id': len(games) + 1, 'name': name, 'mechanics': clean,
                'budget_used': round(used, 2), 'balance': 'ok', 'created_at': self._now()}
        games.append(game)
        self._save()
        return dict(game)

    def balance_report(self) -> dict[str, Any]:
        self._require('game_dev_studio')
        games = self.data.get('games', []) or []
        return {'games': len(games),
                'avg_budget_used': round(sum(g['budget_used'] for g in games) / len(games), 2) if games else 0.0,
                'all_balanced': all(g['balance'] == 'ok' for g in games)}

    # --------------------------------------------- 127 video director
    def plan_video(self, title: str, scenes: list[dict[str, Any]], fps: int = 30) -> dict[str, Any]:
        self._require('video_director')
        title = str(title or '').strip()
        if not title:
            raise ValueError('عنوان الفيديو مطلوب.')
        if not scenes:
            raise ValueError('الفيديو يحتاج مشهدًا واحدًا على الأقل.')
        storyboard, cursor = [], 0
        for scene in scenes:
            name = str(scene.get('name') or '').strip()
            seconds = float(scene.get('seconds', 0))
            if not name or seconds <= 0:
                raise ValueError('كل مشهد يحتاج اسمًا ومددة موجبة.')
            storyboard.append({'scene': name, 'start_s': cursor, 'seconds': round(seconds, 2)})
            cursor += seconds
        return {'title': title, 'fps': int(fps), 'storyboard': storyboard,
                'total_seconds': round(cursor, 2), 'mode': 'plan_only',
                'note_ar': 'تخطيط لوحة عمل فقط — الرندر الفعلي يحتاج محرك رسوميات.'}

    # --------------------------------------------- 135 personal decision log
    def log_decision(self, choice: str, expected: str, confidence: float) -> dict[str, Any]:
        self._require('personal_decision_log')
        choice, expected = str(choice or '').strip(), str(expected or '').strip()
        if not choice or not expected:
            raise ValueError('القرار والنتيجة المتوقعة مطلوبان.')
        decisions = self.data.setdefault('decisions', [])
        entry = {'id': len(decisions) + 1, 'choice': choice, 'expected': expected,
                 'confidence': round(_clamp(float(confidence or 0)), 3),
                 'actual': None, 'created_at': self._now()}
        decisions.append(entry)
        self._save()
        return dict(entry)

    def review_decision(self, decision_id: int, actual: str) -> dict[str, Any]:
        self._require('personal_decision_log')
        for d in self.data.get('decisions', []):
            if d['id'] == int(decision_id):
                d['actual'] = str(actual or '').strip()
                d['hit'] = d['actual'] == d['expected']
                self._save()
                return {'id': d['id'], 'hit': d['hit']}
        raise KeyError(f'لا يوجد قرار برقم {decision_id}.')

    def decision_accuracy(self) -> dict[str, Any]:
        self._require('personal_decision_log')
        decisions = [d for d in self.data.get('decisions', []) if d.get('actual')]
        hits = sum(1 for d in decisions if d.get('hit'))
        return {'reviewed': len(decisions), 'hits': hits,
                'accuracy': round(hits / len(decisions), 3) if decisions else None,
                'note_ar': 'دقة التنبؤ الشخصي تقاس على القرارات المراجَعة فقط.'}

    # --------------------------------------------- 139 setup engineer
    def plan_install(self, components: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('setup_engineer')
        names, requires = [], {}
        for c in components or []:
            name = str(c.get('name') or '').strip()
            if not name:
                raise ValueError('كل مكوّن يحتاج اسمًا.')
            if name in names:
                raise ValueError(f'مكوّن مكرر: {name}')
            names.append(name)
            requires[name] = [str(r).strip() for r in (c.get('requires') or []) if str(r).strip()]
        for name, reqs in requires.items():
            for r in reqs:
                if r not in names:
                    raise ValueError(f'الاعتماد {r} للمكوّن {name} غير موجود في القائمة.')
        order, done = [], set()
        pending = list(names)
        while pending:
            ready = [n for n in pending if all(r in done for r in requires[n])]
            if not ready:
                raise ValueError('اعتماديات دائرية — لا يمكن ترتيب التثبيت.')
            for n in sorted(ready):
                order.append(n)
                done.add(n)
                pending.remove(n)
        steps = [{'step': i + 1, 'install': n, 'requires': requires[n]} for i, n in enumerate(order)]
        rollback = [{'step': i + 1, 'uninstall': n} for i, n in enumerate(reversed(order))]
        return {'order': order, 'steps': steps, 'rollback': rollback,
                'note_ar': 'ترتيب طوبولوجي + خطة تراجع عكسية.'}

    # --------------------------------------------- 141 isolated plugins
    def register_plugin(self, name: str, permissions: list[str], approved: bool = False) -> dict[str, Any]:
        self._require('isolated_plugins')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم الإضافة مطلوب.')
        perms = [str(p).strip() for p in (permissions or [])]
        for p in perms:
            if p not in _PLUGIN_PERMS:
                raise ValueError('صلاحيات غير معروفة. المتاح: ' + ', '.join(_PLUGIN_PERMS))
        if 'system_exec' in perms and not approved:
            raise ValueError('صلاحية system_exec تحتاج موافقة صريحة (approved=True).')
        plugins = self.data.setdefault('plugins', {})
        plugins[name] = {'permissions': perms, 'approved': bool(approved),
                         'registered_at': self._now()}
        self._save()
        return {'name': name, 'permissions': perms, 'approved': bool(approved)}

    def review_plugin_run(self, name: str, action: str) -> dict[str, Any]:
        self._require('isolated_plugins')
        plugin = (self.data.get('plugins', {}) or {}).get(str(name or '').strip())
        if plugin is None:
            raise KeyError(f'إضافة غير مسجلة: {name}')
        required = _PLUGIN_ACTIONS.get(str(action or '').strip().lower())
        if required is None:
            raise ValueError('أفعال الإضافة المتاحة: ' + ', '.join(_PLUGIN_ACTIONS))
        allowed = required in plugin['permissions']
        return {'plugin': name, 'action': action, 'required_permission': required,
                'allowed': allowed,
                'note_ar': 'مراجعة قدرة فقط — التنفيذ الفعلي للإضافات معزول لاحقًا.'}

    def plugins_report(self) -> dict[str, Any]:
        self._require('isolated_plugins')
        plugins = self.data.get('plugins', {}) or {}
        return {'plugins': len(plugins),
                'with_system_exec': [n for n, p in plugins.items() if 'system_exec' in p['permissions']]}

    # --------------------------------------------- 142 data control
    def classify_data(self, record_id: str, level: str, category: str = '') -> dict[str, Any]:
        self._require('data_control')
        record_id = str(record_id or '').strip()
        if not record_id:
            raise ValueError('معرّف السجل مطلوب.')
        level = str(level or '').strip().lower()
        if level not in _DATA_LEVELS:
            raise ValueError('المستويات المتاحة: ' + ', '.join(_DATA_LEVELS))
        records = self.data.setdefault('data_records', {})
        records[record_id] = {'level': level, 'category': str(category or '').strip(),
                              'classified_at': self._now()}
        self._save()
        return {'record_id': record_id, 'level': level}

    def data_inventory(self) -> dict[str, Any]:
        self._require('data_control')
        records = self.data.get('data_records', {}) or {}
        counts: dict[str, int] = {}
        for r in records.values():
            counts[r['level']] = counts.get(r['level'], 0) + 1
        restricted = [rid for rid, r in records.items() if _DATA_LEVELS[r['level']] >= 2]
        return {'records': len(records), 'by_level': counts,
                'restricted_ids': restricted,
                'export_rule': 'التصدير المباشر مسموح للمستوى internal فأقل؛ سويّتها تحتاج موافقة.'}

    def request_deletion(self, record_id: str, approved: bool = False) -> dict[str, Any]:
        self._require('data_control')
        records = self.data.get('data_records', {}) or {}
        if record_id not in records:
            raise KeyError(f'سجل غير مصنّف: {record_id}')
        if not approved:
            return {'record_id': record_id, 'status': 'needs_human_approval',
                    'note_ar': 'حذف البيانات دائمًا بموافقة بشرية — لا حذف تلقائي.'}
        del records[record_id]
        self._save()
        return {'record_id': record_id, 'status': 'deleted'}

    # --------------------------------------------- 143 accessibility system
    def save_profile(self, name: str, settings: dict[str, Any]) -> dict[str, Any]:
        self._require('accessibility_system')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم الملف الشخصي مطلوب.')
        contrast = str((settings or {}).get('contrast') or 'normal').strip().lower()
        if contrast not in ('normal', 'high', 'inverted'):
            raise ValueError('قيم التباين: normal أو high أو inverted.')
        profile = {'font_scale': max(1.0, float((settings or {}).get('font_scale', 1.0))),
                   'contrast': contrast,
                   'narration': bool((settings or {}).get('narration', False)),
                   'keyboard_nav': bool((settings or {}).get('keyboard_nav', True))}
        profiles = self.data.setdefault('a11y_profiles', {})
        profiles[name] = profile
        self._save()
        return {'name': name, 'settings': profile}

    def check_component(self, props: dict[str, Any]) -> dict[str, Any]:
        self._require('accessibility_system')
        violations = []
        if float((props or {}).get('text_size', 12)) < 12:
            violations.append('small_text')
        if not (props or {}).get('keyboard_focus', False):
            violations.append('no_keyboard_focus')
        if (props or {}).get('color_only', False):
            violations.append('color_only_cue')
        if not (props or {}).get('alt_text') and (props or {}).get('is_image'):
            violations.append('missing_alt_text')
        return {'violations': violations,
                'verdict': 'accessible' if not violations else 'needs_fixes'}

    def accessibility_report(self) -> dict[str, Any]:
        self._require('accessibility_system')
        profiles = self.data.get('a11y_profiles', {}) or {}
        return {'profiles': len(profiles),
                'with_narration': [n for n, p in profiles.items() if p['narration']],
                'all_keyboard_nav': all(p['keyboard_nav'] for p in profiles.values()) if profiles else None}
