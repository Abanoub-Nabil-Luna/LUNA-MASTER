"""Group 13: gated wiring for six ready-but-orphaned service modules.

These modules already exist with their own passing tests; this hub adds the
shared group gate/persistence contract and routes each feature to its real
service instance — no reimplementation, no capability duplication (verified
against docs/research/CONFLICT_AUDIT_REMAINING_FEATURES_AR.md).

Catalog feature: LOKY-047.
Catalog feature: LOKY-057.
Catalog feature: LOKY-076.
Catalog feature: LOKY-092.
Catalog feature: LOKY-097.
Catalog feature: LOKY-138.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from loky_archive_index import ArchiveIndex, hash_file
from loky_task_evidence import EvidenceLedger
from loky_source_rights import Source, SourceRightsManager
from loky_gradual_autonomy import GradualAutonomy
from loky_experience_reasoning import Case, ExperienceReasoner
from loky_capability_benchmark import BenchTask, CapabilityBenchmark, RunResult

FEATURES = [
    (47, 'الأرشيف الذكي', 'smart_archive'),
    (57, 'إدارة الحقوق والمصادر', 'source_rights'),
    (76, 'إثبات إنجاز المهام بالأدلة', 'task_evidence'),
    (92, 'الاستقلالية التدريجية', 'gradual_autonomy'),
    (97, 'الاستنتاج عبر الخبرات', 'experience_reasoning'),
    (138, 'مختبر قياس الذكاء والأداء', 'capability_benchmark'),
]


def _now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


class GroupThirteenServices:
    """المجموعة الثالثة عشرة: توصيل ست وحدات جاهزة ببوابات المجموعات المشتركة."""

    GROUP_KEY = 'group13'

    def __init__(self, root: str | Path, *, content_protector=None):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'group13'
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data = {}
        self._load_defaults()
        self._save()
        self.archive_database_path = self.data_dir / 'archive_index.sqlite3'
        self._archive = ArchiveIndex(
            self.archive_database_path, content_protector=content_protector
        )
        self.archive_migration_error = ''
        self.archive_legacy_backup_path = (
            self.root / 'lok_data' / 'archive' / 'archive.sqlite3'
        )
        legacy_archive_path = self.archive_legacy_backup_path
        if legacy_archive_path.is_file():
            try:
                migration = self._archive.merge_from_database(legacy_archive_path)
                if migration.get('status') not in ('merged', 'already_imported'):
                    self.archive_migration_error = str(migration.get('status', 'unknown'))
            except Exception as error:
                self.archive_migration_error = type(error).__name__
        self._rights = SourceRightsManager()
        self._ledger = EvidenceLedger()
        self._autonomy = GradualAutonomy()
        self._reasoner = ExperienceReasoner()
        self._benchmark = CapabilityBenchmark()
        self._closed = False

    def archive_legacy_backup_retained(self) -> bool:
        """Whether the previous archive DB is still present as a rollback copy."""
        return self.archive_legacy_backup_path.is_file()

    @property
    def archive_index(self) -> ArchiveIndex:
        """Return the canonical shared archive index (service methods remain preferred)."""
        return self._archive

    def close(self) -> None:
        """Release the SQLite archive connection exactly once."""
        if self._closed:
            return
        self._archive.close()
        self._closed = True

    def __enter__(self):
        if self._closed:
            raise RuntimeError("GroupThirteenServices is already closed.")
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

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
            raise RuntimeError('الميزة أو المجموعة الثالثة عشرة متوقفة. فعّلها من مركز المهارات.')

    # ------------------------------------------------------- 047 smart archive
    def archive_file(self, path: str | Path, tags: list[str] | None = None) -> dict[str, Any]:
        self._require('smart_archive')
        target = Path(path)
        if not target.is_file():
            raise ValueError(f'الملف المراد أرشفته غير موجود على جهازك: {target}')
        entry = self._archive.index_file(target, tags=[str(t) for t in (tags or [])])
        return dict(entry)

    def archive_content_indexing_available(self) -> bool:
        """Whether persisted extracted text can be protected on this device."""
        return bool(self._archive.content_protection_available)

    def archive_content_indexing_error(self) -> str:
        """Return a non-sensitive local protection diagnostic for the archive UI."""
        return str(self._archive.content_protection_error or "")

    def archive_has_unprotected_legacy_content(self) -> bool:
        """Whether the canonical archive still has plaintext rows or pending compaction."""
        return bool(self._archive.has_unprotected_persistent_content)

    def index_archive_content(self, path: str | Path, content: str) -> dict[str, Any]:
        """Store extracted document text only after the user opts into content indexing."""
        self._require('smart_archive')
        return dict(self._archive.index_content(path, content))

    def get_archive_content(self, path: str | Path) -> str | None:
        """Read an indexed document's content through the archive permission gate."""
        self._require('smart_archive')
        return self._archive.get_indexed_content(path)

    def find_archived(self, tag: str) -> list[dict[str, Any]]:
        self._require('smart_archive')
        return [dict(e) for e in self._archive.find_by_tag(str(tag or '').strip())]

    def find_archive_duplicates(self) -> list[list[dict[str, Any]]]:
        self._require('smart_archive')
        return [[dict(r) for r in group] for group in self._archive.find_duplicates()]

    def archive_stats(self) -> dict[str, Any]:
        self._require('smart_archive')
        return dict(self._archive.stats())

    def get_archived_item(self, path: str | Path) -> dict[str, Any] | None:
        """Return one archive metadata row through the same feature permission gate."""
        self._require('smart_archive')
        item = self._archive.get_item(path)
        return dict(item) if item is not None else None

    def hash_file_sha256(self, path: str | Path) -> str:
        self._require('smart_archive')
        target = Path(path)
        if not target.is_file():
            raise ValueError(f'الملف غير موجود: {target}')
        return hash_file(target)

    def list_archived(self, query: str = '', tag: str | None = None) -> list[dict[str, Any]]:
        self._require('smart_archive')
        return [dict(item) for item in self._archive.list_items(
            query=str(query or '').strip(),
            tag=None if tag in (None, '') else str(tag).strip(),
            include_expired=True,
        )]

    def update_archive_tags(self, path: str | Path, tags: list[str]) -> bool:
        self._require('smart_archive')
        return bool(self._archive.update_tags(path, tags))

    def remove_archive_record(self, path: str | Path) -> bool:
        """Remove an index record only. The original file is never deleted."""
        self._require('smart_archive')
        return bool(self._archive.remove(path))

    def archive_retention_days(self) -> int | None:
        self._require('smart_archive')
        return self._archive.retention_days

    def set_archive_retention(self, days: int | None) -> int:
        self._require('smart_archive')
        return int(self._archive.set_retention_policy(days))

    def preview_expired_archive(self, now=None) -> dict[str, Any]:
        self._require('smart_archive')
        items = self._archive.expired_items(now)
        return {
            'status': 'preview',
            'count': len(items),
            'items': [dict(item) for item in items],
            'source_files_deleted': 0,
        }

    def purge_expired_archive(self, *, dry_run: bool = True, now=None) -> dict[str, Any]:
        """Purge expired index rows only; dry-run stays the default."""
        self._require('smart_archive')
        return dict(self._archive.purge_expired(now, dry_run=bool(dry_run)))

    # ------------------------------------------------------ 057 source rights
    def register_source(self, source_id: str, title: str, url: str = '',
                        license: str | None = None,
                        allowed_uses: list[str] | None = None,
                        notes: str = '') -> dict[str, Any]:
        self._require('source_rights')
        source = Source(
            source_id=str(source_id or '').strip(),
            title=str(title or '').strip(),
            url=str(url or '').strip(),
            license=None if license in (None, '', 'خاص') else str(license).strip(),
            allowed_uses=[str(u).strip() for u in (allowed_uses or []) if str(u).strip()],
            notes=str(notes or ''),
        )
        if not source.source_id or not source.title:
            raise ValueError('معرّف المصدر وعنوانه مطلوبان للتسجيل.')
        self._rights.register(source)
        return {'registered': source.source_id, 'title': source.title,
                'license': source.license, 'allowed_uses': source.allowed_uses}

    def check_source_use(self, source_id: str, use: str) -> dict[str, Any]:
        self._require('source_rights')
        return dict(self._rights.check_use(str(source_id or '').strip(), str(use or '').strip()))

    def source_rights_audit(self) -> dict[str, Any]:
        self._require('source_rights')
        return dict(self._rights.audit())

    # ------------------------------------------------------- 076 task evidence
    def register_proof_task(self, task_id: str, title: str, criteria: list[str]) -> dict[str, Any]:
        self._require('task_evidence')
        proof = self._ledger.register_task(
            str(task_id or '').strip(), str(title or '').strip(),
            [str(c).strip() for c in (criteria or []) if str(c).strip()])
        return {'task_id': proof.task_id, 'title': proof.title,
                'criteria': list(proof.criteria)}

    def attach_proof_evidence(self, task_id: str, criterion: str, description: str,
                              content: str | None = None) -> dict[str, Any]:
        self._require('task_evidence')
        item = self._ledger.attach_evidence(
            str(task_id or '').strip(), str(criterion or '').strip(),
            str(description or '').strip(), None if content in (None, '') else str(content))
        return {'criterion': item.criterion, 'description': item.description,
                'sha256': item.content_sha256, 'step': item.provided_at_step}

    def declare_task_complete(self, task_id: str) -> dict[str, Any]:
        self._require('task_evidence')
        return dict(self._ledger.declare_complete(str(task_id or '').strip()))

    def proof_report(self, task_id: str) -> dict[str, Any]:
        self._require('task_evidence')
        return dict(self._ledger.proof_report(str(task_id or '').strip()))

    def verify_proof_evidence(self, task_id: str, index: int, content: str) -> bool:
        self._require('task_evidence')
        return bool(self._ledger.verify_evidence(
            str(task_id or '').strip(), int(index), str(content or '')))

    # ---------------------------------------------------- 092 gradual autonomy
    def authorize_action(self, action_type: str) -> dict[str, Any]:
        self._require('gradual_autonomy')
        return dict(self._autonomy.authorize(str(action_type or '').strip()))

    def record_action_result(self, action_type: str, ok: bool,
                             violation: bool = False) -> dict[str, Any]:
        self._require('gradual_autonomy')
        return dict(self._autonomy.record_result(
            str(action_type or '').strip(), bool(ok), bool(violation)))

    def set_autonomy_level(self, level: int, reason: str) -> dict[str, Any]:
        self._require('gradual_autonomy')
        self._autonomy.set_level(int(level), str(reason or '').strip())
        return {'level': int(level), 'reason_ar': str(reason)}

    def autonomy_state(self) -> dict[str, Any]:
        self._require('gradual_autonomy')
        state = self._autonomy.state
        return {'level': state.level, 'streak_ok': state.streak_ok,
                'recent_violations': state.recent_violations,
                'description_ar': self._autonomy.describe(),
                'history': list(state.history)[-10:]}

    # -------------------------------------------------- 097 experience reasoning
    def add_experience_case(self, case_id: str, features: dict[str, str],
                            action: str, outcome: str, success: bool) -> dict[str, Any]:
        self._require('experience_reasoning')
        case = Case(
            case_id=str(case_id or '').strip(),
            features={str(k): str(v) for k, v in (features or {}).items()},
            action=str(action or '').strip(),
            outcome=str(outcome or '').strip(),
            success=bool(success),
        )
        if not case.case_id or not case.action:
            raise ValueError('معرّف الحالة والفعل مطلوبان.')
        self._reasoner.add_case(case)
        return {'case_id': case.case_id, 'action': case.action, 'success': case.success}

    def suggest_from_experience(self, query: dict[str, str]) -> dict[str, Any]:
        self._require('experience_reasoning')
        suggestion = self._reasoner.suggest({str(k): str(v) for k, v in (query or {}).items()})
        if suggestion is None:
            return {'suggestion': None,
                    'reason_ar': 'لا توجد حالة خبرة كافية الشبه لهذا السياق بعد.'}
        return {
            'action': suggestion.action,
            'confidence': round(float(suggestion.confidence), 3),
            'evidence_count': int(suggestion.evidence_count),
            'low_evidence': bool(suggestion.low_evidence),
        }

    def experience_stats(self) -> dict[str, Any]:
        self._require('experience_reasoning')
        return dict(self._reasoner.stats())

    # ------------------------------------------------- 138 capability benchmark
    def run_benchmark_demo(self) -> dict[str, Any]:
        """تشغيل قياس حتمي بمهام تعريفية ثابتة ومُنفّذ محلي (بلا شبكة وبلا نماذج)."""
        self._require('capability_benchmark')
        if not self.data.get('bench_demo_registered'):
            demo_tasks = [
                BenchTask('arith_sum', 'اجمع 2 و 3', 'accounting',
                          lambda out: 1.0 if getattr(out, 'text', out) == '5' else 0.0),
                BenchTask('echo_loyal', 'كرر النص كما هو', 'instruction_following',
                          lambda out: 1.0 if 'كما هو' in str(getattr(out, 'text', out)) else 0.0),
            ]
            for task in demo_tasks:
                self._benchmark.register(task)
            self.data['bench_demo_registered'] = True
            self._save()

        class _DemoOutput:
            def __init__(self, text: str):
                self.text = text

        def executor(prompt: str, capability: str) -> _DemoOutput:
            if capability == 'accounting':
                return _DemoOutput('5')
            return _DemoOutput('أكرر النص كما هو دون تغيير')

        result = self._benchmark.run(executor)
        summary = {
            'scores': {k: round(v, 3) for k, v in result.scores.items()},
            'by_capability': {k: round(v, 3) for k, v in result.by_capability.items()},
            'note_ar': 'قياس حتمي على مهام تعريفية محلية؛ قياس نموذج لغوي حقيقي يحتاج ربط المُنفّذ بمزوّدك.',
        }
        self.data['last_benchmark'] = summary
        self._save()
        return summary

    def save_benchmark_baseline(self) -> dict[str, Any]:
        self._require('capability_benchmark')
        last = self.data.get('last_benchmark')
        if not last:
            raise ValueError('شغّل القياس أولًا قبل حفظ خط الأساس.')
        result = RunResult(scores=dict(last['scores']),
                           by_capability=dict(last['by_capability']))
        self._benchmark.save_baseline(result)
        return {'saved': True, 'scores': dict(last['scores'])}

    def compare_benchmark_to_baseline(self) -> dict[str, Any]:
        self._require('capability_benchmark')
        last = self.data.get('last_benchmark')
        if not last:
            raise ValueError('شغّل القياس أولًا قبل المقارنة بخط الأساس.')
        result = RunResult(scores=dict(last['scores']),
                           by_capability=dict(last['by_capability']))
        return dict(self._benchmark.compare_to_baseline(result))
