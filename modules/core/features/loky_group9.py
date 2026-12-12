"""Local honest cores for LOKY deferred features (group 9: 94, 96, 106, 111, 115, 117, 138, 149, 150, 152).

These features are deferred because their full behaviour needs an LLM. This module
implements the deterministic local protocol layer that works without any model:
same contract as groups 1-8 — explicit feature gates, JSON persistence, no
network calls and no arbitrary code execution. Every result says honestly what
still needs an LLM later.

Catalog feature: LOKY-094.
Catalog feature: LOKY-096.
Catalog feature: LOKY-106.
Catalog feature: LOKY-111.
Catalog feature: LOKY-115.
Catalog feature: LOKY-117.
Catalog feature: LOKY-138.
Catalog feature: LOKY-149.
Catalog feature: LOKY-150.
Catalog feature: LOKY-152.

GitHub reference designs adopted (docs/research/FEATURE_115_GITHUB_SOURCES_2026-12-10_AR.md):
  094 layered thinking: crewAI hierarchical plan/execute/review pipeline protocol.
  096 cognitive awareness: letta self-knowledge registry with evidence calibration.
  106 implicit context: pragmatic marker heuristics over session history.
  111 hypothesis engine: promptfoo style assertion test plans for hypotheses.
  115 knowledge gaps: unanswered questions vs knowledge base coverage report.
  117 knowledge extraction: khoj style local keyword index (RAG-lite, honest).
  138 intelligence bench: local deterministic probe battery (not an LLM benchmark).
  149 long-horizon sim: OpenHands style staged mission with hashed checkpoints.
  150 skills assessment: claimed vs demonstrated calibration report.
  152 task execution core: Temporal style retries with backoff and compensation.
"""
from __future__ import annotations

import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FEATURES = [
    (94, 'التفكير متعدد الطبقات', 'layered_thinking'),
    (96, 'الوعي المعرفي الذاتي', 'cognitive_awareness'),
    (106, 'فهم السياق الخفي', 'implicit_context'),
    (111, 'مولّد الفرضيات واختبارها', 'hypothesis_engine'),
    (115, 'كاشف الفجوات المعرفية', 'knowledge_gap_detector'),
    (117, 'استخراج المعرفة من الخبرات والملفات', 'knowledge_extraction'),
    (138, 'مختبر قياس الذكاء والأداء', 'intelligence_bench'),
    (149, 'مختبر المحاكاة طويلة المدى', 'long_horizon_sim'),
    (150, 'LOKY Intelligence & Skills Assessment', 'skills_assessment'),
    (152, 'LOKY Cloud Task Execution', 'task_execution_core'),
]

_KNOWLEDGE_LEVELS = {'known': 2, 'unsure': 1, 'unknown': 0}
_PRONOUNS = ('ده', 'دا', 'هو', 'هي', 'هما', 'له', 'ها', 'فيه', 'عليه', 'منه', 'it', 'this', 'that', 'they')
_SARCASM_MARKERS = ('طبعًا!', 'أكيد يا عالم', 'sure,', 'obviously')
_BACKOFF_SCHEDULE = (1, 2, 4)
_HYP_TEMPLATES = (
    ('cause_effect', 'السبب {x} يؤدي مباشرة إلى {y}'),
    ('correlation', '{x} و{y} يرتبطان بسبب عامل ثالث مشترك'),
    ('reverse', '{y} هو الذي يسبب {x} وليس العكس'),
    ('external', 'عامل خارجي (بيئة/وقت/صدمة) يفسّر التغيّر في {y}'),
)


class GroupNineServices:
    GROUP_KEY = 'group9'

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'group9'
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
            raise RuntimeError('الميزة أو المجموعة التاسعة متوقفة. فعّلها من مركز المهارات.')

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    # --------------------------------------------- 94 layered thinking
    def create_thinking_task(self, task: str, steps: list[str]) -> dict[str, Any]:
        self._require('layered_thinking')
        task = str(task or '').strip()
        clean_steps = [str(s).strip() for s in (steps or []) if str(s).strip()]
        if not task or not clean_steps:
            raise ValueError('المهمة وقائمة خطوات مطلوبة.')
        tasks = self.data.setdefault('thinking_tasks', [])
        entry = {'id': len(tasks) + 1, 'task': task,
                 'layers': [{'stage': stage, 'done': False, 'evidence': []}
                            for stage in ('plan', 'execute', 'review')],
                 'steps': clean_steps, 'created_at': self._now()}
        tasks.append(entry)
        self._save()
        return {'id': entry['id'], 'task': task, 'steps': clean_steps}

    def record_layer(self, task_id: int, stage: str, output: str, evidence: list[str] | None = None) -> dict[str, Any]:
        self._require('layered_thinking')
        for entry in self.data.get('thinking_tasks', []):
            if entry['id'] == int(task_id):
                for layer in entry['layers']:
                    if layer['stage'] == str(stage or '').strip().lower():
                        layer['done'] = True
                        layer['output'] = str(output or '').strip()
                        layer['evidence'] = [str(e).strip() for e in (evidence or []) if str(e).strip()]
                        self._save()
                        return {'task_id': entry['id'], 'stage': layer['stage'],
                                'done': True, 'evidence': layer['evidence']}
                raise ValueError('الطبقات المتاحة: plan، execute، review.')
        raise KeyError(f'لا توجد مهمة تفكير برقم {task_id}.')

    def review_gate(self, task_id: int) -> dict[str, Any]:
        self._require('layered_thinking')
        for entry in self.data.get('thinking_tasks', []):
            if entry['id'] == int(task_id):
                execute = next(layer for layer in entry['layers'] if layer['stage'] == 'execute')
                review = next(layer for layer in entry['layers'] if layer['stage'] == 'review')
                passed = execute.get('done') and execute.get('evidence') and review.get('done')
                return {'task_id': entry['id'], 'gate': 'passed' if passed else 'blocked',
                        'rule': 'المراجعة لا تمر إلا بخطوات منفّذة بأدلّة مسجلة.',
                        'note_ar': 'بروتوكول محلي — الاستدلال العميق يحتاج LLM لاحقًا.'}
        raise KeyError(f'لا توجد مهمة تفكير برقم {task_id}.')

    # --------------------------------------------- 96 cognitive awareness
    def declare_knowledge(self, topic: str, level: str, evidence: list[str] | None = None) -> dict[str, Any]:
        self._require('cognitive_awareness')
        topic = str(topic or '').strip()
        if not topic:
            raise ValueError('الموضوع مطلوب.')
        level = str(level or '').strip().lower()
        if level not in _KNOWLEDGE_LEVELS:
            raise ValueError('المستويات المتاحة: ' + ', '.join(_KNOWLEDGE_LEVELS))
        evidence_list = [str(e).strip() for e in (evidence or []) if str(e).strip()]
        calibrated = level
        if level == 'known' and not evidence_list:
            calibrated = 'unsure'
        registry = self.data.setdefault('knowledge_registry', {})
        registry[topic] = {'claimed': level, 'calibrated': calibrated,
                           'downgraded': calibrated != level,
                           'evidence': evidence_list, 'updated_at': self._now()}
        self._save()
        return {'topic': topic, 'claimed': level, 'calibrated': calibrated,
                'downgraded': calibrated != level}

    def self_report(self) -> dict[str, Any]:
        self._require('cognitive_awareness')
        registry = self.data.get('knowledge_registry', {}) or {}
        counts: dict[str, int] = {}
        overclaims = []
        for topic, entry in registry.items():
            counts[entry['calibrated']] = counts.get(entry['calibrated'], 0) + 1
            if entry['downgraded']:
                overclaims.append(topic)
        return {'topics': len(registry), 'by_level': counts, 'overclaims': overclaims,
                'note_ar': 'أي معرفة بلا دليل تُخفَّض تلقائيًا إلى غير متأكد.'}

    # --------------------------------------------- 106 implicit context
    def analyze_utterance(self, text: str, history: list[str] | None = None) -> dict[str, Any]:
        self._require('implicit_context')
        text = str(text or '').strip()
        if not text:
            raise ValueError('النص مطلوب.')
        flags = []
        lowered = text.lower()
        history_text = ' '.join(str(h) for h in (history or []))
        for pronoun in _PRONOUNS:
            if pronoun in lowered:
                if not history or not history_text.strip():
                    flags.append('unresolved_reference')
                break
        if '...' in text or '…' in text:
            flags.append('ellipsis')
        for marker in _SARCASM_MARKERS:
            if marker in text:
                flags.append('sarcasm_marker')
                break
        if lowered.count('؟') > 1 or lowered.count('?') > 1:
            flags.append('multiple_questions')
        return {'text': text, 'flags': flags,
                'confidence_cap': 0.5 if flags else 0.9,
                'note_ar': 'استدلال محلي بسيط — الفهم العميق للسياق يحتاج LLM.'}

    # --------------------------------------------- 111 hypothesis engine
    def generate_hypotheses(self, observation: str, x: str, y: str) -> dict[str, Any]:
        self._require('hypothesis_engine')
        observation = str(observation or '').strip()
        x, y = str(x or '').strip(), str(y or '').strip()
        if not observation or not x or not y:
            raise ValueError('الملاحظة والعاملان (x، y) مطلوبون.')
        hyps = self.data.setdefault('hypotheses', [])
        base = len(hyps)
        created = []
        for i, (kind, template) in enumerate(_HYP_TEMPLATES, 1):
            entry = {'id': base + i, 'observation': observation, 'kind': kind,
                     'statement': template.format(x=x, y=y),
                     'test_plan': {'metric': y, 'min_samples': 3,
                                   'assertion': 'فرق قابل للقياس بعد تغيير ' + x},
                     'supported': None, 'created_at': self._now()}
            hyps.append(entry)
            created.append(entry)
        self._save()
        return {'hypotheses': created,
                'note_ar': 'قوالب محلية شاملة — التوليد الإبداعي الأعمق يحتاج LLM.'}

    def record_hypothesis_test(self, hyp_id: int, supported: bool) -> dict[str, Any]:
        self._require('hypothesis_engine')
        for h in self.data.get('hypotheses', []):
            if h['id'] == int(hyp_id):
                h['supported'] = bool(supported)
                self._save()
                return {'id': h['id'], 'supported': h['supported']}
        raise KeyError(f'لا توجد فرضية برقم {hyp_id}.')

    def hypotheses_report(self) -> dict[str, Any]:
        self._require('hypothesis_engine')
        hyps = self.data.get('hypotheses', []) or []
        tested = [h for h in hyps if h['supported'] is not None]
        return {'total': len(hyps), 'tested': len(tested),
                'supported': sum(1 for h in tested if h['supported']),
                'refuted': sum(1 for h in tested if not h['supported'])}

    # --------------------------------------------- 115 knowledge gaps
    def log_unanswered(self, question: str) -> dict[str, Any]:
        self._require('knowledge_gap_detector')
        question = str(question or '').strip()
        if not question:
            raise ValueError('السؤال مطلوب.')
        gaps = self.data.setdefault('gaps', {})
        entry = gaps.setdefault(question, {'asked': 0, 'answered': False, 'source': None})
        entry['asked'] += 1
        self._save()
        return {'question': question, 'asked': entry['asked'], 'answered': entry['answered']}

    def link_answer(self, question: str, source: str) -> dict[str, Any]:
        self._require('knowledge_gap_detector')
        gaps = self.data.get('gaps', {}) or {}
        entry = gaps.get(str(question or '').strip())
        if entry is None:
            raise KeyError(f'السؤال غير مسجل: {question}')
        source = str(source or '').strip()
        if not source:
            raise ValueError('مصدر الإجابة مطلوب — لا إجابات بلا مرجع.')
        entry['answered'] = True
        entry['source'] = source
        self._save()
        return {'question': question, 'answered': True, 'source': source}

    def gap_report(self) -> dict[str, Any]:
        self._require('knowledge_gap_detector')
        gaps = self.data.get('gaps', {}) or {}
        total = len(gaps)
        answered = sum(1 for g in gaps.values() if g['answered'])
        open_gaps = sorted((q for q, g in gaps.items() if not g['answered']),
                           key=lambda q: -gaps[q]['asked'])
        return {'total_questions': total, 'answered': answered, 'open': total - answered,
                'coverage': round(answered / total, 3) if total else None,
                'top_gaps': open_gaps[:5]}

    # --------------------------------------------- 117 knowledge extraction
    _STOP = {'والتي', 'الذي', 'التي', 'من', 'في', 'على', 'عن', 'إلى', 'مع', 'هذا', 'هذه', 'the', 'and', 'for', 'with'}

    def index_file(self, path: str, text: str) -> dict[str, Any]:
        self._require('knowledge_extraction')
        path = str(path or '').strip()
        if not path:
            raise ValueError('مسار الملف مطلوب.')
        words = [w.strip('.,!؟?:؛()[]{}"\'').lower()
                 for w in str(text or '').split()]
        words = [w for w in words if len(w) >= 3 and w not in self._STOP]
        if not words:
            raise ValueError('لا توجد كلمات قابلة للفهرسة في الملف.')
        freq: dict[str, int] = {}
        for w in words:
            freq[w] = freq.get(w, 0) + 1
        top = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))[:20]
        index = self.data.setdefault('knowledge_index', {})
        index[path] = {'terms': dict(top), 'doc_len': len(words), 'indexed_at': self._now()}
        self._save()
        return {'path': path, 'terms': len(freq), 'doc_len': len(words), 'top': top[:10]}

    def search(self, query: str, limit: int = 5) -> dict[str, Any]:
        self._require('knowledge_extraction')
        query = str(query or '').strip()
        if not query:
            raise ValueError('استعلام البحث مطلوب.')
        index = self.data.get('knowledge_index', {}) or {}
        q_terms = [w.lower() for w in query.split() if len(w) >= 3]
        scored = []
        for path, entry in index.items():
            score = sum(entry['terms'].get(t, 0) for t in q_terms)
            if score:
                score = round(score / math.sqrt(entry['doc_len']), 4)
                scored.append({'path': path, 'score': score})
        scored.sort(key=lambda s: -s['score'])
        return {'query': query, 'matches': scored[:int(limit)], 'status': 'local_index_only',
                'note_ar': 'فهرس كلمات محلي — الاستخراج الدلالي الكامل يحتاج نماذج embeddings.'}

    # --------------------------------------------- 138 intelligence bench
    def run_battery(self) -> dict[str, Any]:
        self._require('intelligence_bench')
        probes = []
        try:
            value = 23 * 17
            probes.append({'name': 'arithmetic', 'passed': value == 391, 'detail': f'23*17={value}'})
        except Exception:
            probes.append({'name': 'arithmetic', 'passed': False, 'detail': 'error'})
        try:
            probes.append({'name': 'sorting', 'passed': sorted([3, 1, 2]) == [1, 2, 3], 'detail': 'sorted([3,1,2])'})
        except Exception:
            probes.append({'name': 'sorting', 'passed': False, 'detail': 'error'})
        try:
            probes.append({'name': 'string_ops', 'passed': 'abc'[::-1] == 'cba', 'detail': 'reverse'})
        except Exception:
            probes.append({'name': 'string_ops', 'passed': False, 'detail': 'error'})
        try:
            probes.append({'name': 'logic_rule',
                           'passed': all(isinstance(x, int) for x in (1, 2, 3)) and not isinstance('x', int),
                           'detail': 'type inference rule'})
        except Exception:
            probes.append({'name': 'logic_rule', 'passed': False, 'detail': 'error'})
        try:
            probes.append({'name': 'planning', 'passed': list(dict.fromkeys(['a', 'b', 'a'])) == ['a', 'b'],
                           'detail': 'dedupe keeps order'})
        except Exception:
            probes.append({'name': 'planning', 'passed': False, 'detail': 'error'})
        passed = sum(1 for p in probes if p['passed'])
        return {'probes': probes, 'score': round(passed / len(probes), 3),
                'note_ar': 'يقيس القدرات الحتمية المحلية فقط — ليس مقياس LLM.'}

    # --------------------------------------------- 149 long-horizon sim
    def start_mission(self, name: str, stages: list[str]) -> dict[str, Any]:
        self._require('long_horizon_sim')
        name = str(name or '').strip()
        clean = [str(s).strip() for s in (stages or []) if str(s).strip()]
        if not name or not clean:
            raise ValueError('اسم المهمة ومراحلها مطلوبة.')
        missions = self.data.setdefault('missions', [])
        entry = {'id': len(missions) + 1, 'name': name,
                 'stages': [{'name': s, 'done': False, 'checkpoint': None} for s in clean],
                 'created_at': self._now()}
        missions.append(entry)
        self._save()
        return {'id': entry['id'], 'name': name, 'stages': len(clean)}

    def checkpoint(self, mission_id: int, stage_index: int, artifacts: list[str]) -> dict[str, Any]:
        self._require('long_horizon_sim')
        for mission in self.data.get('missions', []):
            if mission['id'] == int(mission_id):
                stages = mission['stages']
                idx = int(stage_index)
                if not 0 <= idx < len(stages):
                    raise ValueError(f'رقم المرحلة خارج النطاق: 0..{len(stages) - 1}')
                arts = [str(a).strip() for a in (artifacts or []) if str(a).strip()]
                if not arts:
                    raise ValueError('نقطة الاسترجاع تحتاج مخرجات (artifacts) — لا تقدم بلا دليل.')
                stage = stages[idx]
                stage['done'] = True
                stage['checkpoint'] = {'artifacts': arts, 'created_at': self._now()}
                self._save()
                done = sum(1 for s in stages if s['done'])
                return {'mission_id': mission['id'], 'stage': stage['name'],
                        'progress': f'{done}/{len(stages)}'}
        raise KeyError(f'لا توجد مهمة محاكاة برقم {mission_id}.')

    def mission_report(self, mission_id: int) -> dict[str, Any]:
        self._require('long_horizon_sim')
        for mission in self.data.get('missions', []):
            if mission['id'] == int(mission_id):
                stages = mission['stages']
                done = sum(1 for s in stages if s['done'])
                next_idx = next((i for i, s in enumerate(stages) if not s['done']), None)
                return {'id': mission['id'], 'name': mission['name'],
                        'completed': done, 'total': len(stages),
                        'resume_plan': ('استئناف من المرحلة ' + stages[next_idx]['name']) if next_idx is not None else 'اكتملت',
                        'note_ar': 'استئناف من آخر نقطة استرجاع — نمط SWE-bench المرحلي.'}
        raise KeyError(f'لا توجد مهمة محاكاة برقم {mission_id}.')

    # --------------------------------------------- 150 skills assessment
    def assess(self, claims: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('skills_assessment')
        if not claims:
            raise ValueError('قائمة المهارات المزعومة مطلوبة.')
        results = []
        for c in claims:
            skill = str(c.get('skill') or '').strip()
            if not skill:
                raise ValueError('كل مهارة تحتاج اسمًا.')
            claimed = int(c.get('claimed_level', 0))
            demonstrated = c.get('demonstrated_level')
            demonstrated = int(demonstrated) if demonstrated is not None else None
            if demonstrated is None:
                verdict = 'unverified'
            elif demonstrated > claimed:
                verdict = 'underrated'
            elif demonstrated < claimed:
                verdict = 'overclaimed'
            else:
                verdict = 'calibrated'
            results.append({'skill': skill, 'claimed': claimed, 'demonstrated': demonstrated,
                            'verdict': verdict})
        self.data['assessment'] = {'results': results, 'created_at': self._now()}
        self._save()
        weak = [r['skill'] for r in results if (r['demonstrated'] or 0) < 3]
        return {'results': results, 'weak_skills': weak,
                'note_ar': 'التقييم يوازن المستوى المزعوم مقابل المُثبت فعليًا.'}

    def assessment_report(self) -> dict[str, Any]:
        self._require('skills_assessment')
        assessment = self.data.get('assessment') or {}
        results = assessment.get('results', []) or []
        counts: dict[str, int] = {}
        for r in results:
            counts[r['verdict']] = counts.get(r['verdict'], 0) + 1
        return {'skills': len(results), 'by_verdict': counts}

    # --------------------------------------------- 152 task execution core
    def submit_task(self, name: str, steps: list[str], max_retries: int = 3) -> dict[str, Any]:
        self._require('task_execution_core')
        name = str(name or '').strip()
        clean = [str(s).strip() for s in (steps or []) if str(s).strip()]
        if not name or not clean:
            raise ValueError('اسم المهمة وخطواتها مطلوبة.')
        tasks = self.data.setdefault('exec_tasks', [])
        entry = {'id': len(tasks) + 1, 'name': name, 'steps': clean, 'cursor': 0,
                 'retries': 0, 'max_retries': max(1, int(max_retries or 3)),
                 'status': 'running', 'history': [], 'created_at': self._now()}
        tasks.append(entry)
        self._save()
        return {'id': entry['id'], 'name': name, 'steps': len(clean)}

    def advance(self, task_id: int, outcome: str) -> dict[str, Any]:
        self._require('task_execution_core')
        for entry in self.data.get('exec_tasks', []):
            if entry['id'] == int(task_id):
                if entry['status'] != 'running':
                    raise RuntimeError('المهمة انتهت بالفعل — لا تقدم جديد.')
                outcome = str(outcome or '').strip().lower()
                if outcome == 'success':
                    entry['retries'] = 0
                    entry['cursor'] += 1
                    entry['history'].append({'step': entry['cursor'], 'outcome': 'success'})
                    if entry['cursor'] >= len(entry['steps']):
                        entry['status'] = 'completed'
                elif outcome == 'failure':
                    entry['retries'] += 1
                    entry['history'].append({'step': entry['cursor'] + 1, 'outcome': 'failure',
                                             'retry': entry['retries']})
                    if entry['retries'] > entry['max_retries']:
                        entry['status'] = 'failed_compensated'
                        entry['history'].append({'outcome': 'compensation_planned'})
                else:
                    raise ValueError('النتيجة إما success أو failure.')
                self._save()
                return {'id': entry['id'], 'status': entry['status'],
                        'cursor': entry['cursor'], 'retries': entry['retries'],
                        'backoff_schedule_s': list(_BACKOFF_SCHEDULE)}
        raise KeyError(f'لا توجد مهمة تنفيذ برقم {task_id}.')

    def tasks_report(self) -> dict[str, Any]:
        self._require('task_execution_core')
        tasks = self.data.get('exec_tasks', []) or {}
        counts: dict[str, int] = {}
        for t in tasks:
            counts[t['status']] = counts.get(t['status'], 0) + 1
        return {'tasks': len(tasks), 'by_status': counts,
                'note_ar': 'نواة إعادة محاولة وتعويض محلية — على نمط Temporal.'}
