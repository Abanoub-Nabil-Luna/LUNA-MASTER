"""Local honest cores for four tractable partial features (group 12: 005, 027, 040, 044).

LOKY-025 (file organizer) and LOKY-050 (file search) are intentionally absent:
current LUNA already ships GROUP_THREE.organize_files with preview+confirm and
the search_user_files agent tool, so duplicate implementations were removed to
avoid capability conflicts.

Each core is deterministic, offline and Arabic-messaged: an undo journal with
restore plans and optional in-root application, an earliest-deadline time-block
planner, a static causal diagnosis graph, and least-squares trend risk
prediction. No network, no models, no arbitrary code execution.

Catalog feature: LOKY-005.
Catalog feature: LOKY-027.
Catalog feature: LOKY-040.
Catalog feature: LOKY-044.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

FEATURES = [
    (5, 'التراجع واستعادة الملفات', 'file_undo'),
    (27, 'مدير الوقت الذكي', 'time_manager'),
    (40, 'التشخيص السببي للأعطال', 'causal_diagnosis'),
    (44, 'التنبؤ بالمشكلات والمخاطر', 'risk_prediction'),
]

_MAX_SNAPSHOT_CHARS = 200_000
_MAX_JOURNAL = 60

_CAUSES: dict[str, dict[str, Any]] = {
    'ضغط_المعالج': {
        'prior': 0.30,
        'symptoms': {'بطء': 0.60, 'سخونة': 0.30, 'تجميد': 0.25},
        'check_ar': 'افتح مدير المهام ورتّب العمود بـ CPU واقفل أعلى عملية مستهلكة.',
    },
    'امتلاء_القرص': {
        'prior': 0.22,
        'symptoms': {'بطء': 0.35, 'تجميد': 0.30, 'رفض_الحفظ': 0.70},
        'check_ar': 'افحص المساحة الحرة على قرص النظام ونظّف مجلد التنزيلات وسلة المحذوفات.',
    },
    'خلل_تعريف': {
        'prior': 0.20,
        'symptoms': {'انهيار': 0.45, 'انقطاع_شبكة': 0.20, 'لا_صوت': 0.35},
        'check_ar': 'حدّث أو أعد تثبيت تعريف الجهاز من إدارة الأجهزة.',
    },
    'سخونة_غبار': {
        'prior': 0.15,
        'symptoms': {'سخونة': 0.65, 'انهيار': 0.25, 'بطء': 0.15},
        'check_ar': 'نظّف فتحات التهوية والمراوح وراقب حرارة المعالج.',
    },
    'راوتر_الشبكة': {
        'prior': 0.25,
        'symptoms': {'انقطاع_شبكة': 0.70, 'بطء': 0.15},
        'check_ar': 'أعد تشغيل الراوتر واختبر الاتصال بجهاز آخر على نفس الشبكة.',
    },
    'جهاز_الصوت': {
        'prior': 0.20,
        'symptoms': {'لا_صوت': 0.65},
        'check_ar': 'تأكد من اختيار جهاز الإخراج الصحيح ومن مستوى الصوت وكتم الميكروفون.',
    },
    'برمجية_خبيثة': {
        'prior': 0.08,
        'symptoms': {'بطء': 0.25, 'انقطاع_شبكة': 0.20, 'اعلانات': 0.80},
        'check_ar': 'شغّل فحصًا كاملًا بأداة الحماية المثبتة على جهازك.',
    },
}


def _now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


class GroupTwelveServices:
    """المجموعة الثانية عشرة: نوى محلية صادقة لأربع ميزات جزئية مكملة لقدرات لونا."""

    GROUP_KEY = 'group12'

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'group12'
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data = {}
        self._load_defaults()
        self._save()
        self._journal: list[dict[str, Any]] = []
        self._journal_pos = 0
        self._tasks: list[dict[str, Any]] = []
        self._task_seq = 0
        self._metrics: dict[str, list[float]] = {}
        self._metric_thresholds: dict[str, tuple[float, float]] = {}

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
            raise RuntimeError('الميزة أو المجموعة الثانية عشرة متوقفة. فعّلها من مركز المهارات.')

    # ------------------------------------------------- 005 undo and restore
    def _push_journal(self, entry: dict[str, Any]) -> dict[str, Any]:
        del self._journal[self._journal_pos:]
        self._journal.append(entry)
        if len(self._journal) > _MAX_JOURNAL:
            del self._journal[:-_MAX_JOURNAL]
        self._journal_pos = len(self._journal)
        self.data['undo_journal_size'] = len(self._journal)
        self._save()
        return dict(entry)

    def record_write(self, path: str, new_content: str, old_content: str | None) -> dict[str, Any]:
        self._require('file_undo')
        target = str(path or '').strip()
        if not target:
            raise ValueError('مسار الملف مطلوب لتسجيل الكتابة.')
        old = None if old_content is None else str(old_content)
        if old is not None and len(old) > _MAX_SNAPSHOT_CHARS:
            raise ValueError('حجم اللقطة القديمة أكبر من حد الأمان (200 ألف حرف). التراجع غير مدعوم لهذا الملف.')
        return self._push_journal({
            'op': 'write', 'path': target, 'old': old,
            'new_len': len(str(new_content or '')), 'at': _now(),
        })

    def record_delete(self, path: str, old_content: str) -> dict[str, Any]:
        self._require('file_undo')
        target = str(path or '').strip()
        if not target:
            raise ValueError('مسار الملف مطلوب لتسجيل الحذف.')
        old = str(old_content or '')
        if len(old) > _MAX_SNAPSHOT_CHARS:
            raise ValueError('حجم اللقطة المحذوفة أكبر من حد الأمان (200 ألف حرف). الاستعادة غير مدعومة.')
        return self._push_journal({
            'op': 'delete', 'path': target, 'old': old, 'at': _now(),
        })

    def record_move(self, src: str, dst: str) -> dict[str, Any]:
        self._require('file_undo')
        source, target = str(src or '').strip(), str(dst or '').strip()
        if not source or not target:
            raise ValueError('المصدر والهدف مطلوبان لتسجيل النقل.')
        return self._push_journal({
            'op': 'move', 'path': source, 'dst': target, 'at': _now(),
        })

    def _restore_plan(self, entry: dict[str, Any]) -> dict[str, Any]:
        op = entry['op']
        if op == 'write':
            if entry.get('old') is None:
                return {'entry': entry, 'action_ar': f"حذف الملف الذي أُنشئ حديثًا: {entry['path']}",
                        'kind': 'delete_new'}
            return {'entry': entry, 'action_ar': f"إعادة المحتوى السابق إلى: {entry['path']}",
                    'kind': 'write_old'}
        if op == 'delete':
            return {'entry': entry, 'action_ar': f"استعادة الملف المحذوف: {entry['path']}",
                    'kind': 'restore_deleted'}
        return {'entry': entry, 'action_ar': f"إعادة النقل من {entry['dst']} إلى {entry['path']}",
                'kind': 'move_back'}

    def undo(self, apply_in: str | Path | None = None) -> dict[str, Any]:
        self._require('file_undo')
        if self._journal_pos <= 0:
            return {'undone': False, 'reason_ar': 'لا يوجد إجراء للتراجع عنه.'}
        self._journal_pos -= 1
        entry = self._journal[self._journal_pos]
        result = {'undone': True, **self._restore_plan(entry)}
        return self._maybe_apply(result, apply_in)

    def redo(self, apply_in: str | Path | None = None) -> dict[str, Any]:
        self._require('file_undo')
        if self._journal_pos >= len(self._journal):
            return {'redone': False, 'reason_ar': 'لا يوجد إجراء لإعادته.'}
        entry = self._journal[self._journal_pos]
        self._journal_pos += 1
        op = entry['op']
        if op == 'write':
            plan = {'entry': entry, 'action_ar': f"إعادة كتابة المحتوى الجديد في: {entry['path']}", 'kind': 'redo_write'}
        elif op == 'delete':
            plan = {'entry': entry, 'action_ar': f"إعادة حذف: {entry['path']}", 'kind': 'redo_delete'}
        else:
            plan = {'entry': entry, 'action_ar': f"إعادة النقل إلى {entry['dst']}", 'kind': 'redo_move'}
        result = {'redone': True, **plan}
        return self._maybe_apply(result, apply_in)

    def _maybe_apply(self, result: dict[str, Any], apply_in: str | Path | None) -> dict[str, Any]:
        result.pop('content', None)
        if apply_in is None:
            result['applied'] = False
            result['note_ar'] = 'خطة استعادة صادقة: مرّر مجلدًا مسموحًا لتنفيذها فعليًا على جهازك.'
            return result
        base = Path(apply_in).resolve()
        entry = result['entry']
        kind = result['kind']
        target = base / entry['path']
        if kind == 'write_old' or kind == 'restore_deleted':
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(entry.get('old') or '', encoding='utf-8')
        elif kind == 'delete_new':
            if target.exists():
                target.unlink()
        elif kind == 'move_back':
            source = base / entry['dst']
            if source.exists():
                os.replace(source, target)
        elif kind == 'redo_write':
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(entry.get('old') or '', encoding='utf-8')
        elif kind == 'redo_delete':
            if target.exists():
                target.unlink()
        elif kind == 'redo_move':
            source = base / entry['path']
            if source.exists():
                os.replace(source, base / entry['dst'])
        result['applied'] = True
        result['base_dir'] = base.as_posix()
        return result

    def undo_journal(self) -> list[dict[str, Any]]:
        self._require('file_undo')
        return [{'index': i, 'op': e['op'], 'path': e['path'],
                 'is_next': i < self._journal_pos}
                for i, e in enumerate(self._journal)]

    # ------------------------------------------------- 027 smart time manager
    def add_task(self, name: str, estimate_minutes: float, priority: int = 2,
                 deadline_minutes: float | None = None) -> dict[str, Any]:
        self._require('time_manager')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم المهمة مطلوب.')
        estimate = float(estimate_minutes)
        if estimate <= 0:
            raise ValueError('الوقت المقدّر للمهمة يجب أن يكون أكبر من صفر.')
        if int(priority) not in (1, 2, 3):
            raise ValueError('الأولوية يجب أن تكون 1 (عالية) أو 2 (متوسطة) أو 3 (منخفضة).')
        self._task_seq += 1
        task = {
            'id': f'T{self._task_seq:03d}', 'name': name, 'estimate': estimate,
            'priority': int(priority),
            'deadline': None if deadline_minutes is None else float(deadline_minutes),
            'added_at': _now(),
        }
        self._tasks.append(task)
        self.data['time_tasks'] = list(self._tasks)
        self._save()
        return dict(task)

    def plan_day(self, capacity_minutes: float = 480.0, focus: float = 50.0,
                 brk: float = 10.0) -> dict[str, Any]:
        self._require('time_manager')
        capacity, focus_len, brk_len = float(capacity_minutes), float(focus), float(brk)
        if capacity <= 0 or focus_len <= 0 or brk_len < 0:
            raise ValueError('السعة وطول التركيز يجب أن يكونا أكبر من صفر.')
        if not self._tasks:
            raise ValueError('لا توجد مهام. أضف مهمة أولًا.')
        ordered = sorted(
            self._tasks,
            key=lambda t: (t['deadline'] is None, t['deadline'] or 0, t['priority'], t['id']),
        )
        schedule: list[dict[str, Any]] = []
        cursor = 0.0
        used = 0.0
        block_index = 0
        for task in ordered:
            remaining = task['estimate']
            first = True
            while remaining > 1e-9:
                if cursor + focus_len > capacity + 1e-9:
                    break
                slot = min(focus_len, remaining)
                schedule.append({
                    'block': block_index, 'task': task['name'], 'id': task['id'],
                    'start_min': round(cursor, 1), 'minutes': round(slot, 1),
                    'priority': task['priority'],
                    'continues': not first,
                })
                cursor += slot + brk_len
                used += slot
                remaining -= slot
                block_index += 1
                first = False
        scheduled_minutes: dict[str, float] = {}
        for slot in schedule:
            scheduled_minutes[slot['id']] = scheduled_minutes.get(slot['id'], 0.0) + slot['minutes']
        unscheduled = [t['name'] for t in ordered if scheduled_minutes.get(t['id'], 0.0) <= 1e-9]
        incomplete = [t['name'] for t in ordered
                      if 1e-9 < scheduled_minutes.get(t['id'], 0.0) < t['estimate'] - 1e-9]
        return {
            'schedule': schedule,
            'blocks': len(schedule),
            'used_minutes': round(used, 1),
            'capacity_minutes': capacity,
            'overload_minutes': round(max(0.0, sum(t['estimate'] for t in ordered) - capacity), 1),
            'unscheduled': unscheduled,
            'incomplete': incomplete,
            'order_ar': 'ترتيب الموعد النهائي الأقرب أولًا ثم الأولوية العالية (1) ثم الاسم.',
        }

    def time_report(self) -> dict[str, Any]:
        self._require('time_manager')
        return {
            'tasks': list(self._tasks),
            'count': len(self._tasks),
            'total_estimate_minutes': round(sum(t['estimate'] for t in self._tasks), 1),
        }

    # --------------------------------------- 040 causal fault diagnosis
    def diagnose(self, symptoms: list[str], findings: dict[str, bool] | None = None) -> dict[str, Any]:
        self._require('causal_diagnosis')
        clean = [str(s or '').strip() for s in (symptoms or []) if str(s or '').strip()]
        if not clean:
            raise ValueError('مرّر عرضًا واحدًا على الأقل (مثل: بطء، انهيار، سخونة، لا_صوت، انقطاع_شبكة، رفض_الحفظ، اعلانات).')
        unknown = [s for s in clean if not any(s in c['symptoms'] for c in _CAUSES.values())]
        if unknown:
            raise ValueError('أعراض غير معروفة: ' + '، '.join(unknown)
                             + '. الأعراض المعروفة: ' + '، '.join(sorted({s for c in _CAUSES.values() for s in c['symptoms']})))
        evidence = {str(k): bool(v) for k, v in (findings or {}).items() if str(k) in _CAUSES}
        ranked = []
        for cause, spec in _CAUSES.items():
            score = spec['prior'] + sum(spec['symptoms'][s] for s in clean if s in spec['symptoms'])
            if cause in evidence:
                score += 0.5 if evidence[cause] else -0.4
            ranked.append({
                'cause': cause,
                'score': round(score, 3),
                'check_ar': spec['check_ar'],
                'confirmed_by_finding': cause in evidence and evidence[cause],
            })
        ranked.sort(key=lambda r: (-r['score'], r['cause']))
        result = {
            'symptoms': clean,
            'findings': evidence,
            'causes': ranked[:3],
            'note_ar': 'تشخيص سببي حتمي على رسم سببي ثابت؛ التأكيد النهائي بفحوصات على جهازك.',
        }
        self.data['last_diagnosis'] = result
        self._save()
        return result

    def known_symptoms(self) -> list[str]:
        self._require('causal_diagnosis')
        return sorted({s for c in _CAUSES.values() for s in c['symptoms']})

    # --------------------------------------------- 044 risk prediction
    def record_metric(self, name: str, value: float, warning: float, critical: float) -> dict[str, Any]:
        self._require('risk_prediction')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم المؤشر مطلوب.')
        if float(critical) <= float(warning):
            raise ValueError('حد الخطر يجب أن يكون أعلى من حد التحذير.')
        history = self._metrics.setdefault(name, [])
        history.append(float(value))
        if len(history) > 120:
            del history[:-120]
        self._metric_thresholds[name] = (float(warning), float(critical))
        self.data['risk_metrics'] = {k: v[-20:] for k, v in self._metrics.items()}
        self.data['risk_thresholds'] = {k: list(v) for k, v in self._metric_thresholds.items()}
        self._save()
        return {'metric': name, 'value': float(value),
                'warning': float(warning), 'critical': float(critical)}

    def predict_risk(self, name: str) -> dict[str, Any]:
        self._require('risk_prediction')
        name = str(name or '').strip()
        history = self._metrics.get(name) or self.data.get('risk_metrics', {}).get(name) or []
        if len(history) < 3:
            raise ValueError('تحتاج ثلاث قراءات على الأقل لنفس المؤشر لاستخراج اتجاه.')
        thresholds = self._metric_thresholds.get(name) or tuple(self.data.get('risk_thresholds', {}).get(name) or ())
        if len(thresholds) != 2:
            raise ValueError('حدود التحذير والخطر غير مضبوطة لهذا المؤشر.')
        warning, critical = float(thresholds[0]), float(thresholds[1])
        window = history[-10:]
        n = len(window)
        mean_x = (n - 1) / 2
        mean_y = sum(window) / n
        slope = sum((i - mean_x) * (y - mean_y) for i, y in enumerate(window)) / sum((i - mean_x) ** 2 for i in range(n))
        last = window[-1]
        if last >= critical:
            level = 'critical'
        elif last >= warning:
            level = 'warning'
        else:
            level = 'ok'
        minutes_to_warning = round((warning - last) / slope, 1) if slope > 1e-9 and last < warning else None
        minutes_to_critical = round((critical - last) / slope, 1) if slope > 1e-9 and last < critical else None
        return {
            'metric': name, 'last': last, 'slope_per_sample': round(slope, 5),
            'level': level, 'warning': warning, 'critical': critical,
            'minutes_to_warning': minutes_to_warning,
            'minutes_to_critical': minutes_to_critical,
            'samples': n,
            'note_ar': 'تنبؤ باتجاه خطي على آخر قراءات جهازك؛ القراءة الفعلية دائمًا أدق من التوقع.',
        }

    def risks_report(self) -> list[dict[str, Any]]:
        self._require('risk_prediction')
        report = []
        for name in sorted(set(list(self._metrics) + list(self.data.get('risk_metrics', {})))):
            try:
                report.append(self.predict_risk(name))
            except ValueError:
                report.append({'metric': name, 'level': 'insufficient_data'})
        return report
