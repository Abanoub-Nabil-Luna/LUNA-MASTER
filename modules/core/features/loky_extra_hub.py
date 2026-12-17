"""Extra capability hub: wires LUNA's twelve standalone reasoning services into
one gated, persisted runtime layer reachable from the main window.

Before this hub the services (confidence meter, correction learning, decision
journal, situational dialogue, experiment branches, file relations, hidden
dependencies, notification center, parallel solutions, release manager, skills
assessment, temporal perception) existed only as isolated modules with tests.
This hub composes them behind the same contract as groups 1-10: explicit
feature gates in group_features.json (group key 'extra'), Arabic error
messages, no network, no arbitrary code execution, and honest composition
methods that chain several services in one deterministic call.

Catalog feature: LOKY-000 (wiring only, no new spec claimed).
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from loky_confidence_meter import ConfidenceMeter, Evidence
from loky_correction_learning import CorrectionLearner
from loky_decision_journal import DecisionJournal
from loky_dialogue_context import DialogueSituation, SituationalDialogueManager
from loky_experiment_branches import ExperimentBranchManager
from loky_file_relations import FileRelationsMemory
from loky_hidden_dependencies import DependencyRecord, HiddenDependencyFinder
from loky_notification_center import Notification, NotificationCenter
from loky_parallel_solutions import ParallelSolutions
from loky_release_manager import ReleaseManager
from loky_skills_assessment import SkillsAssessment
from loky_temporal_perception import TemporalPerception

FEATURES = [
    (1, 'مقياس الثقة في الإجابات', 'confidence_meter'),
    (2, 'تعلّم التصحيحات التلقائي', 'correction_learning'),
    (3, 'سجل القرارات ونتائجها', 'decision_journal'),
    (4, 'إدارة الحوار حسب الموقف', 'dialogue_context'),
    (5, 'فروع التجارب وترويجها', 'experiment_branches'),
    (6, 'ذاكرة علاقات الملفات', 'file_relations'),
    (7, 'كشف الاعتماديات الخفية', 'hidden_dependencies'),
    (8, 'مركز الإشعارات وساعات الهدوء', 'notification_center'),
    (9, 'الحلول المتوازية المنسّقة', 'parallel_solutions'),
    (10, 'مدير الإصدارات وبوابة الجاهزية', 'release_manager'),
    (11, 'تقييم مهارات لونا', 'skills_assessment'),
    (12, 'الإدراك الزمني لتوقّيت الخطوات', 'temporal_perception'),
    (13, 'محاكي القرارات والمقارنة العددية', 'decision_simulator'),
]

_SKILL_SEED = [
    ('memory', 'الذاكرة', 2),
    ('automation', 'الأتمتة', 3),
    ('dialogue', 'الحوار', 2),
]


def _plain(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    return value


class ExtraHubServices:
    """بوابة موحّدة لخدمات لونا الإضافية: تشغيل/إيقاف + تركيب عملي بين الخدمات."""

    GROUP_KEY = 'extra'

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'extra'
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data = {}
        self._load_defaults()
        self._save()

        self._confidence = ConfidenceMeter()
        self._corrections = CorrectionLearner()
        self._journal = DecisionJournal()
        self._dialogue = SituationalDialogueManager()
        self._branches = ExperimentBranchManager()
        self._files = FileRelationsMemory()
        self._delivered: list[dict[str, Any]] = []
        self._notifications = NotificationCenter(dispatcher=self._collect_delivery,
                                                 quiet_hours=(22.0, 7.0), max_batch=5)
        self._parallel = ParallelSolutions(
            generator=self._parallel_candidates,
            executor=self._parallel_execute,
            scorer=lambda result: float(result.get('score', 0.0)),
        )
        self._releases = ReleaseManager()
        self._skills = SkillsAssessment()
        for skill_id, name, target in _SKILL_SEED:
            try:
                self._skills.add_skill(skill_id, name, target_level=target)
            except ValueError:
                pass
        self._temporal = TemporalPerception(now_fn=time.time)
        self._semantic_memory = None

    def bind_semantic_memory(self, memory) -> None:
        """Attach the single persistent SemanticMemory instance owned by main.py.

        الربط بالذاكرة العامة المشروعة: تصحيح مقبول يُكتب فيها مباشرة —
        بلا ذاكرة تصحيحات ثانية وبلا نسخة موازية.
        """
        self._semantic_memory = memory
        # النظام 10: نفس لحظة الربط الحي تشمل الملف الشخصي — بلا نقطة ربط
        # جديدة وبلا أي أثر على مسار التصحيحات: أي فشل هنا يُترك بلا مفعول.
        try:
            from modules.core.ui_support.loky_persona import memory_link
            memory_link().bind(memory)
        except Exception:
            pass

    def persona_profile_stats(self) -> dict[str, Any]:
        """حالة ربط الملف الشخصي بالذاكرة المشروعة — للعرض في الإعدادات."""
        try:
            from modules.core.ui_support.loky_persona import memory_link
            link = memory_link()
            return {'memory_bound': link.memory_bound, 'last_sync': link.last_sync}
        except Exception:
            return {'memory_bound': False, 'last_sync': ''}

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
            raise RuntimeError('الميزة أو مجموعة القدرات الإضافية متوقفة. فعّلها من مركز المهارات.')

    # ---------------------------------------------------- 1 confidence meter
    def answer_confidence(self, claim: str, evidences: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('confidence_meter')
        claim = str(claim or '').strip()
        if not claim:
            raise ValueError('الادّعاء مطلوب لتقييم الثقة.')
        items = []
        for item in (evidences or []):
            if not isinstance(item, dict):
                raise ValueError('كل دليل يجب أن يكون كائنًا بحقول: text, supports.')
            items.append(Evidence(
                text=str(item.get('text', '')),
                supports=bool(item.get('supports', True)),
                source_reliability=float(item.get('source_reliability', 0.5)),
                strength=float(item.get('strength', 0.5)),
            ))
        if not items:
            raise ValueError('لا دلالات: مرّر دليلًا واحدًا على الأقل.')
        return _plain(self._confidence.evaluate(claim, items))

    def register_source(self, name: str, reliability: float) -> dict[str, Any]:
        self._require('confidence_meter')
        self._confidence.register_source(str(name or '').strip(), float(reliability))
        return {'source': str(name), 'reliability': float(reliability)}

    # ----------------------------------------------- 2 correction learning
    def teach_correction(self, original: str, corrected: str) -> dict[str, Any]:
        self._require('correction_learning')
        result = self._corrections.add_correction(original, corrected)
        if result.get('status') == 'ok' and self._semantic_memory is not None:
            try:
                memory_result = self._semantic_memory.learn_from_correction(original, corrected)
                result['memory_write'] = {
                    'status': 'ok',
                    'item_id': str(memory_result.get('item', {}).get('id', '')),
                }
            except Exception as exc:
                result['memory_write'] = {'status': 'error', 'error': type(exc).__name__}
        return result

    def assist_turn(self, text: str, mode: str = 'focused', interruptible: bool = True,
                    unread: int = 0, active_task: str | None = None,
                    requested: str = 'detailed') -> dict[str, Any]:
        self._require('correction_learning')
        self._require('dialogue_context')
        text = str(text or '').strip()
        if not text:
            raise ValueError('النص مطلوب لخدمة الدور الحواري.')
        situation = DialogueSituation(
            mode=str(mode or 'focused'),
            interruptible=bool(interruptible),
            unread_notifications=max(0, int(unread)),
            active_task=(str(active_task) if active_task else None),
        )
        return {
            'correction': self._corrections.find_correction(text),
            'reply_plan': _plain(self._dialogue.plan_response(situation, requested=str(requested or 'detailed'))),
        }

    def correction_stats(self) -> dict[str, Any]:
        self._require('correction_learning')
        stats = dict(self._corrections.stats())
        stats['memory_bound'] = self._semantic_memory is not None
        return stats

    # -------------------------------------------------- 3 decision journal
    def record_decision(self, title: str, context: str = '', causes: list[str] | None = None,
                        alternatives: list[str] | None = None, expected: str = '') -> dict[str, Any]:
        self._require('decision_journal')
        decision_id = self._journal.record(title, context=context, causes=causes,
                                           alternatives=alternatives, expected=expected)
        return {'decision_id': decision_id, 'pending': len(self._journal.pending())}

    def close_decision(self, decision_id: str, actual: str, success: bool) -> dict[str, Any]:
        self._require('decision_journal')
        return self._journal.link_outcome(decision_id, actual, bool(success))

    def decision_report(self) -> dict[str, Any]:
        self._require('decision_journal')
        return self._journal.stats()

    # ------------------------------------------- 3-ب محاكي القرارات (039+023)
    # لا يوجد مسار ثانٍ للمحاكي داخل الـHub: النظام الواحد (39) يُخدَم عبر
    # features.loky_decision_simulator.ScenarioLab — المهارة المرتبطة في
    # main.py وأدوات decision_simulator_* في agent_tools. صف الميزة 13 هنا
    # للعرض فقط، وبأي استدعاء محلي مكرر سينكسر التوحيد الموثق.
    def decision_simulator_path(self) -> str:
        """المسار الوحيد الموثق لمحاكي القرارات (النظام 39)."""
        self._require('decision_simulator')
        return 'features.loky_decision_simulator.ScenarioLab'

    # ------------------------------------------------- 4 dialogue context
    def dialogue_plan(self, mode: str = 'focused', interruptible: bool = True,
                      unread: int = 0, active_task: str | None = None,
                      requested: str = 'detailed') -> dict[str, Any]:
        self._require('dialogue_context')
        situation = DialogueSituation(
            mode=str(mode or 'focused'),
            interruptible=bool(interruptible),
            unread_notifications=max(0, int(unread)),
            active_task=(str(active_task) if active_task else None),
        )
        return _plain(self._dialogue.plan_response(situation, requested=str(requested or 'detailed')))

    def dialogue_history(self) -> list[dict[str, Any]]:
        self._require('dialogue_context')
        return _plain(self._dialogue.history())

    # ----------------------------------------------- 5 experiment branches
    def create_branch(self, branch_id: str, name: str, parent: str | None = None,
                      hypothesis: str = '') -> dict[str, Any]:
        self._require('experiment_branches')
        return _plain(self._branches.create(str(branch_id).strip(), str(name).strip(),
                                            parent=(str(parent) if parent else None),
                                            hypothesis=str(hypothesis or '')))

    def promote_branch(self, branch_id: str, note: str = '') -> dict[str, Any]:
        self._require('experiment_branches')
        return _plain(self._branches.promote(str(branch_id).strip(), note=str(note or '')))

    def abandon_branch(self, branch_id: str, reason: str = '') -> dict[str, Any]:
        self._require('experiment_branches')
        return _plain(self._branches.abandon(str(branch_id).strip(), reason=str(reason or '')))

    def branch_stats(self) -> dict[str, Any]:
        self._require('experiment_branches')
        return dict(self._branches.stats())

    # --------------------------------------------------- 6 file relations
    def record_file_pair(self, file_a: str, file_b: str) -> dict[str, Any]:
        self._require('file_relations')
        return dict(self._files.record_pair(file_a, file_b))

    def record_file_sequence(self, paths: list[str]) -> dict[str, Any]:
        self._require('file_relations')
        count = self._files.record_sequence([str(p) for p in (paths or [])])
        return {'recorded_edges': count}

    def related_files(self, path: str, min_count: int = 1) -> list[dict[str, Any]]:
        self._require('file_relations')
        return [dict(row) for row in self._files.related(path, min_count=min_count)]

    # ----------------------------------------------- 7 hidden dependencies
    def dependency_audit(self, records: list[dict[str, Any]],
                         observed: dict[str, list[str]] | None = None) -> dict[str, Any]:
        self._require('hidden_dependencies')
        parsed = []
        for item in (records or []):
            if not isinstance(item, dict) or not str(item.get('name', '')).strip():
                raise ValueError('كل سجل اعتماديات يحتاج اسم كيان وقائمة يتطلّبها.')
            parsed.append(DependencyRecord(
                name=str(item['name']).strip(),
                declared_requires=[str(d) for d in (item.get('requires') or [])],
            ))
        if not parsed:
            raise ValueError('مرّر سجل اعتماديات واحدًا على الأقل.')
        finder = HiddenDependencyFinder(parsed)
        usage = {str(k): {str(v) for v in (vals or [])} for k, vals in (observed or {}).items()}
        return _plain(finder.report(usage or None))

    # ----------------------------------------------- 8 notification center
    def _collect_delivery(self, notif: Notification) -> None:
        self._delivered.append(_plain(notif))

    def send_notification(self, title: str, body: str = '', priority: int = 1,
                          dedupe_key: str | None = None) -> dict[str, Any]:
        self._require('notification_center')
        title = str(title or '').strip()
        if not title:
            raise ValueError('عنوان الإشعار مطلوب.')
        self._notif_seq = getattr(self, '_notif_seq', 0) + 1
        notif = Notification(
            notif_id=f'N{self._notif_seq}',
            title=title,
            body=str(body or ''),
            priority=int(priority),
            dedupe_key=(str(dedupe_key) if dedupe_key else None),
        )
        return _plain(self._notifications.push(notif))

    def flush_notifications(self, current_hour: float) -> dict[str, Any]:
        self._require('notification_center')
        result = self._notifications.flush(float(current_hour))
        payload = _plain(result)
        payload['delivered_log'] = list(self._delivered)
        self._delivered.clear()
        return payload

    def pending_notifications(self) -> list[str]:
        self._require('notification_center')
        return list(self._notifications.pending())

    # ------------------------------------------------- 9 parallel solutions
    @staticmethod
    def _parallel_candidates(task: str) -> list[dict[str, str]]:
        return [
            {'id': 'a', 'description': 'حل مباشر: تجزئة المهمة إلى خطوة واحدة متسلسلة'},
            {'id': 'b', 'description': 'حل مفصّل: خطة متعددة المراحل بمراجعة داخلية'},
            {'id': 'c', 'description': 'حل مُتحفّظ: أقصر إجابة ممكنة بلا تفاصيل'},
        ]

    @staticmethod
    def _parallel_execute(candidate: dict[str, str]) -> dict[str, Any]:
        if candidate.get('id') == 'b':
            raise ValueError('المسار المفصّل فشل في المحاكاة المحدّدة (بلا شبكة).')
        summary = {
            'a': 'تنفيذ متسلسل مباشر للمهمة مع تحقّق نهائي',
            'c': 'إجابة مختصرة تحقق الحد الأدنى',
        }[candidate.get('id', 'a')]
        return {'strategy': candidate.get('id', 'a'), 'summary': summary,
                'score': 1.0 if candidate.get('id') == 'a' else 0.6}

    def solve_in_parallel(self, task: str) -> dict[str, Any]:
        self._require('parallel_solutions')
        outcome = self._parallel.solve(str(task or '').strip() or 'مهمة عامة')
        payload = _plain(outcome)
        payload['comparison_table'] = _plain(self._parallel.comparison_table(outcome))
        return payload

    # --------------------------------------------------- 10 release manager
    def release_pack(self, bump_kind: str, reason: str, tests_passed: bool,
                     license_clean: bool, docs_updated: bool = True,
                     changelog: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        self._require('release_manager')
        for entry in (changelog or []):
            self._releases.add_changelog(str(entry.get('type', 'feat')),
                                         str(entry.get('description', '')),
                                         loky_ref=(str(entry['loky_ref']) if entry.get('loky_ref') else None))
        self._releases.set_readiness(bool(tests_passed), bool(license_clean), bool(docs_updated))
        release = self._releases.cut_release(str(bump_kind), str(reason))
        return {'release': _plain(release),
                'changelog_markdown': self._releases.changelog_markdown(release),
                'history': list(self._releases.history())}

    def release_status(self) -> dict[str, Any]:
        self._require('release_manager')
        return {'current_version': self._releases.current_version(),
                'history': list(self._releases.history())}

    # -------------------------------------------------- 11 skills assessment
    def skill_evidence(self, skill_id: str, kind: str, description: str,
                       loky_ref: str | None = None) -> dict[str, Any]:
        self._require('skills_assessment')
        self._skills.add_evidence(str(skill_id).strip(), str(kind).strip(),
                                  str(description or ''), loky_ref=(str(loky_ref) if loky_ref else None))
        return _plain(self._skills.report())

    def skills_report(self) -> dict[str, Any]:
        self._require('skills_assessment')
        return _plain(self._skills.report())

    # ------------------------------------------------ 12 temporal perception
    def workflow_eta(self, steps: list[str], done: list[str] | None = None) -> dict[str, Any]:
        self._require('temporal_perception')
        clean = [str(s).strip() for s in (steps or []) if str(s).strip()]
        if len(clean) < 2:
            raise ValueError('مرّر خطوتين على الأقل لبناء نمط زمني.')
        for step in clean:
            self._temporal.observe(step)
        return {
            'typical_sequence': list(self._temporal.typical_sequence()),
            'median_durations': {k: v for k, v in self._temporal.step_durations().items()},
            'predicted_next': self._temporal.predict_next(clean[-1]),
            'eta': _plain(self._temporal.predict_eta([str(s) for s in (done or [])])),
        }
