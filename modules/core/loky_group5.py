"""Local-first services for LOKY group 5 (features 44\u201351).

Same contract as groups 1\u20134: explicit feature gates, JSON persistence inside the
project directory, deterministic logic, no hidden network calls and no execution
of arbitrary content. Camera/screen capture based pieces stay explicit and are
documented as needing the real device (implemented_needs_device_test).

GitHub reference designs adopted (docs/research/FEATURE_115_GITHUB_SOURCES_2026-12-10_AR.md):
  044 risk forecast: error-log pattern ranking with likelihood and mitigation.
  045 activity awareness: transition segmentation over activity samples.
  046 hand gestures: validated gesture\u2192action mapping registry (capture needs device).
  047 smart archive: content-hash dedup + manifest snapshots (borg/restic model).
  048 expert council: weighted deliberation with quorum and recorded dissent.
  049 digital twin: inventory snapshot diff model.
  050 natural file search: delegates to luna_file_search over explicit roots.
  051 code quality guard: AST rules (eval/exec, docstrings, length, bare except).
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FEATURES = [
    (44, 'التنبؤ بالمشكلات والمخاطر', 'risk_problem_forecast'),
    (45, 'الوعي بتغير النشاط', 'activity_change_awareness'),
    (46, 'التحكم بإيماءات اليد', 'hand_gesture_control'),
    (47, 'الأرشيف الذكي', 'smart_archive'),
    (48, 'مجلس الخبراء', 'expert_council'),
    (49, 'التوأم الرقمي للكمبيوتر', 'computer_digital_twin'),
    (50, 'البحث الطبيعي عن الملفات', 'natural_file_search'),
    (51, 'حارس جودة الكود', 'code_quality_guard'),
]

_ERROR_PATTERNS: list[tuple[str, re.Pattern[str], float, str]] = [
    ('memory', re.compile(r'memoryerror|out of memory|نقص الذاكرة', re.I), 0.85,
     'أغلق برامج ثقيلة أو ارفع حدود الذاكرة قبل المهمة القادمة.'),
    ('disk', re.compile(r'no space left|disk full|القرص ممتلئ', re.I), 0.9,
     'نظّف الأرشيف القديم وانقل الملفات الكبيرة قبل أي عملية كتابة كبيرة.'),
    ('network', re.compile(r'timeout|connection refused|انقطع الاتصال', re.I), 0.7,
     'أعد المحاولة مع مهلة أطول وتحقق من الشبكة قبل المهام البعيدة.'),
    ('permission', re.compile(r'permission denied|access denied|لا يوجد إذن', re.I), 0.75,
     'راجع صلاحيات الملف/المجلد عبر البوابة المركزية قبل التشغيل.'),
    ('module', re.compile(r'modulenotfounderror|importerror', re.I), 0.8,
     'ثبّت الاعتمادية الناقصة أو أضفها إلى requirements قبل التشغيل.'),
    ('syntax', re.compile(r'syntaxerror|indentationerror', re.I), 0.65,
     'راجع آخر تعديل على الملف المذكور قبل إعادة التشغيل.'),
]

_GESTURE_MIN_POINTS = 2


class GroupFiveServices:
    GROUP_KEY = 'group5'

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'group5'
        self.archives_dir = self.data_dir / 'archives'
        self.chunks_dir = self.data_dir / 'chunks'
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
            raise RuntimeError('الميزة أو المجموعة الخامسة متوقفة. فعّلها من مركز المهارات.')

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    # ------------------------------------------------- 44 risk forecast
    def forecast_risks(self, error_log_text: str = '', resource_sample: dict | None = None) -> list[dict[str, Any]]:
        self._require('risk_problem_forecast')
        text = str(error_log_text or '')
        risks: list[dict[str, Any]] = []
        for label, pattern, likelihood, mitigation in _ERROR_PATTERNS:
            hits = len(pattern.findall(text))
            if hits:
                risks.append({
                    'risk': label,
                    'likelihood': min(0.99, likelihood + 0.02 * (hits - 1)),
                    'occurrences': hits,
                    'mitigation_ar': mitigation,
                })
        if isinstance(resource_sample, dict):
            cpu = resource_sample.get('cpu_percent')
            mem = resource_sample.get('mem_percent')
            disk = resource_sample.get('disk_percent')
            if isinstance(cpu, (int, float)) and cpu >= 90:
                risks.append({'risk': 'cpu', 'likelihood': min(0.95, cpu / 100), 'occurrences': 1,
                              'mitigation_ar': 'وزّع المهام الثقيلة أو أجّلها لفترة أقل ضغطًا.'})
            if isinstance(mem, (int, float)) and mem >= 85:
                risks.append({'risk': 'memory_pressure', 'likelihood': min(0.97, mem / 100), 'occurrences': 1,
                              'mitigation_ar': 'أغلق التطبيقات غير المستخدمة قبل بدء مهام جديدة.'})
            if isinstance(disk, (int, float)) and disk >= 90:
                risks.append({'risk': 'disk_pressure', 'likelihood': min(0.97, disk / 100), 'occurrences': 1,
                              'mitigation_ar': 'أنشئ أرشيفًا ذكيًا واحذف المكرر قبل أي كتابة كبيرة.'})
        if not text.strip() and not resource_sample:
            risks.append({'risk': 'no_data', 'likelihood': 0.3, 'occurrences': 0,
                          'mitigation_ar': 'اجمع سجل أخطاء أو عينة موارد لتحليل أدق.'})
        risks.sort(key=lambda item: item['likelihood'], reverse=True)
        return risks

    # --------------------------------------- 45 activity awareness
    def activity_transitions(self, samples: list[dict[str, Any]], cpu_threshold: float = 15.0) -> list[dict[str, Any]]:
        self._require('activity_change_awareness')
        segments: list[dict[str, Any]] = []
        current: list[dict[str, Any]] = []
        for sample in samples:
            app = str(sample.get('app', ''))
            if current and current[-1].get('app') != app:
                segments.append(self._close_segment(current, cpu_threshold))
                current = []
            current.append(sample)
        if current:
            segments.append(self._close_segment(current, cpu_threshold))
        return segments

    @staticmethod
    def _close_segment(samples: list[dict[str, Any]], cpu_threshold: float) -> dict[str, Any]:
        cpus = [float(s.get('cpu', 0.0)) for s in samples if isinstance(s.get('cpu'), (int, float))]
        avg_cpu = sum(cpus) / len(cpus) if cpus else 0.0
        return {
            'app': str(samples[-1].get('app', '')),
            'started_at': samples[0].get('at'),
            'ended_at': samples[-1].get('at'),
            'duration_samples': len(samples),
            'avg_cpu': round(avg_cpu, 2),
            'state': 'idle' if avg_cpu < cpu_threshold else 'active',
        }

    # --------------------------------------- 46 hand gestures
    def add_gesture(self, name: str, pattern: list[dict[str, float]], action: str) -> dict[str, Any]:
        self._require('hand_gesture_control')
        name = str(name or '').strip()
        action = str(action or '').strip()
        if not name or not action:
            raise ValueError('اسم الإيماءة والإجراء مطلوبان.')
        points = [
            {'x': float(p.get('x', 0.0)), 'y': float(p.get('y', 0.0)), 'z': float(p.get('z', 0.0))}
            for p in (pattern or [])
            if isinstance(p, dict)
        ]
        if len(points) < _GESTURE_MIN_POINTS:
            raise ValueError('الإيماءة تحتاج نقطتين على الأقل.')
        gestures = self._gestures()
        if any(g['name'] == name for g in gestures):
            raise ValueError('هناك إيماءة بنفس الاسم.')
        conflict = next((g['name'] for g in gestures if g['action'] == action), None)
        gestures.append({'name': name, 'pattern': points, 'action': action, 'conflicts_with': conflict})
        self.data.setdefault('gestures', gestures)
        self.data['gestures'] = gestures
        self._save()
        return {'name': name, 'action': action, 'points': len(points), 'conflicts_with': conflict,
                'needs_device_capture': True}

    def _gestures(self) -> list[dict[str, Any]]:
        value = self.data.get('gestures')
        return value if isinstance(value, list) else []

    def list_gestures(self) -> list[dict[str, Any]]:
        self._require('hand_gesture_control')
        return [dict(g) for g in self._gestures()]

    def remove_gesture(self, name: str) -> bool:
        self._require('hand_gesture_control')
        gestures = [g for g in self._gestures() if g.get('name') != str(name)]
        removed = len(gestures) != len(self._gestures())
        self.data['gestures'] = gestures
        self._save()
        return removed

    def match_gesture(self, pattern: list[dict[str, float]]) -> dict[str, Any] | None:
        self._require('hand_gesture_control')
        points = [
            {'x': float(p.get('x', 0.0)), 'y': float(p.get('y', 0.0)), 'z': float(p.get('z', 0.0))}
            for p in (pattern or []) if isinstance(p, dict)
        ]
        if len(points) < _GESTURE_MIN_POINTS:
            return None
        best_name, best_distance = None, float('inf')
        for gesture in self._gestures():
            reference = gesture.get('pattern') or []
            if len(reference) != len(points):
                continue
            distance = sum(
                abs(a['x'] - b['x']) + abs(a['y'] - b['y']) + abs(a['z'] - b['z'])
                for a, b in zip(points, reference)
            ) / len(points)
            if distance < best_distance:
                best_name, best_distance = gesture['name'], distance
        if best_name is None or best_distance > 0.35:
            return None
        gesture = next(g for g in self._gestures() if g['name'] == best_name)
        return {'gesture': best_name, 'action': gesture['action'], 'distance': round(best_distance, 4)}

    # --------------------------------------- 47 smart archive
    def create_snapshot(self, paths: list[str | Path], label: str = '') -> dict[str, Any]:
        self._require('smart_archive')
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        snapshot_dir = self.archives_dir / (f'snapshot-{stamp}' + (f'-{label}' if label else ''))
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        self.chunks_dir.mkdir(parents=True, exist_ok=True)
        index_path = self.chunks_dir / 'index.json'
        try:
            index = json.loads(index_path.read_text(encoding='utf-8'))
        except Exception:
            index = {}
        manifest: list[dict[str, Any]] = []
        reused = 0
        for raw in paths or []:
            file_path = Path(raw)
            if not file_path.is_file():
                continue
            digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
            entry = {'path': str(file_path), 'sha256': digest, 'size': file_path.stat().st_size}
            chunk = self.chunks_dir / digest
            if digest in index and chunk.is_file():
                reused += 1
            else:
                shutil.copyfile(file_path, chunk)
                index[digest] = str(chunk)
            manifest.append(entry)
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding='utf-8')
        (snapshot_dir / 'manifest.json').write_text(
            json.dumps({'created_at': self._now(), 'files': manifest}, ensure_ascii=False, indent=2),
            encoding='utf-8')
        return {'snapshot': snapshot_dir.name, 'files': len(manifest), 'reused_chunks': reused,
                'total_bytes': sum(e['size'] for e in manifest)}

    def verify_snapshot(self, snapshot_name: str) -> dict[str, Any]:
        self._require('smart_archive')
        manifest_path = self.archives_dir / str(snapshot_name) / 'manifest.json'
        try:
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        except Exception:
            raise FileNotFoundError('الأرشيف غير موجود أو تالف.') from None
        broken: list[str] = []
        for entry in manifest.get('files', []):
            chunk = self.chunks_dir / entry['sha256']
            if not chunk.is_file() or hashlib.sha256(chunk.read_bytes()).hexdigest() != entry['sha256']:
                broken.append(entry['path'])
        return {'snapshot': str(snapshot_name), 'files': len(manifest.get('files', [])),
                'broken': broken, 'ok': not broken}

    def restore_snapshot(self, snapshot_name: str, target: str | Path) -> dict[str, Any]:
        self._require('smart_archive')
        manifest_path = self.archives_dir / str(snapshot_name) / 'manifest.json'
        try:
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        except Exception:
            raise FileNotFoundError('الأرشيف غير موجود أو تالف.') from None
        target_dir = Path(target).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        restored = 0
        for entry in manifest.get('files', []):
            chunk = self.chunks_dir / entry['sha256']
            if not chunk.is_file():
                continue
            destination = target_dir / Path(entry['path']).name
            shutil.copyfile(chunk, destination)
            restored += 1
        return {'snapshot': str(snapshot_name), 'restored': restored, 'target': str(target_dir)}

    def list_snapshots(self) -> list[str]:
        self._require('smart_archive')
        if not self.archives_dir.is_dir():
            return []
        return sorted(p.name for p in self.archives_dir.iterdir() if p.is_dir())

    # --------------------------------------- 48 expert council
    def register_expert(self, name: str, weight: float = 1.0, domains: list[str] | None = None) -> dict[str, Any]:
        self._require('expert_council')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم الخبير مطلوب.')
        experts = [e for e in self._experts() if e['name'] != name]
        experts.append({'name': name, 'weight': max(0.1, min(3.0, float(weight))), 'domains': list(domains or [])})
        self.data['experts'] = experts
        self._save()
        return {'name': name, 'weight': experts[-1]['weight'], 'domains': experts[-1]['domains']}

    def _experts(self) -> list[dict[str, Any]]:
        value = self.data.get('experts')
        return value if isinstance(value, list) else []

    def list_experts(self) -> list[dict[str, Any]]:
        self._require('expert_council')
        return [dict(e) for e in self._experts()]

    def deliberate(self, topic: str, opinions: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('expert_council')
        experts = {e['name']: e for e in self._experts()}
        if not experts:
            raise RuntimeError('لا يوجد خبراء مسجلون في المجلس.')
        scores: dict[str, float] = {}
        supporters: dict[str, list[str]] = {}
        for opinion in opinions or []:
            expert = experts.get(str(opinion.get('expert', '')))
            if expert is None:
                continue
            option = str(opinion.get('option', '')).strip()
            if not option:
                continue
            value = opinion.get('score', 0.5)
            value = max(0.0, min(1.0, float(value)))
            scores[option] = scores.get(option, 0.0) + value * expert['weight']
            supporters.setdefault(option, []).append(expert['name'])
        if not scores:
            raise ValueError('لا توجد آراء صالحة للمداولة.')
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        winner = ranked[0][0]
        quorum = len(supporters.get(winner, [])) >= max(1, int(0.6 * len(experts)))
        return {
            'topic': str(topic or ''),
            'winner': winner,
            'ranked': [{'option': option, 'weighted_score': round(score, 4)} for option, score in ranked],
            'quorum': quorum,
            'dissent': sorted(
                {str(o.get('expert')) for o in (opinions or [])
                 if str(o.get('option', '')) != winner and str(o.get('expert', '')) in experts}
            ),
            'decided_at': self._now(),
        }

    # --------------------------------------- 49 digital twin
    _TWIN_IGNORED = {'node_modules', '__pycache__', '.git', '.venv', 'venv', 'dist', 'lok_data'}

    def snapshot_twin(self, scan_root: str | Path | None = None, max_files: int = 4000) -> dict[str, Any]:
        self._require('computer_digital_twin')
        base = Path(scan_root).resolve() if scan_root else self.root
        files: dict[str, int] = {}
        count = 0
        for current, dirs, names in os.walk(base, followlinks=False):
            dirs[:] = [d for d in dirs if d.casefold() not in self._TWIN_IGNORED and not d.startswith('.')]
            for name in names:
                file_path = Path(current) / name
                if file_path.is_symlink():
                    continue
                try:
                    files[str(file_path.relative_to(base))] = file_path.stat().st_size
                except OSError:
                    continue
                count += 1
                if count >= max_files:
                    return {'root': str(base), 'files': files, 'truncated': True, 'created_at': self._now()}
        return {'root': str(base), 'files': files, 'truncated': False, 'created_at': self._now()}

    @staticmethod
    def diff_twins(before: dict[str, Any], after: dict[str, Any]) -> dict[str, list[str]]:
        old = before.get('files', {})
        new = after.get('files', {})
        return {
            'added': sorted(set(new) - set(old)),
            'removed': sorted(set(old) - set(new)),
            'changed': sorted(
                path for path in set(old) & set(new) if old[path] != new[path]
            ),
        }

    # --------------------------------------- 50 natural file search
    def natural_file_search(self, query: str, roots: list[str | Path] | None = None,
                            limit: int = 10) -> dict[str, Any]:
        self._require('natural_file_search')
        from luna_file_search import search_user_files
        text = str(query or '')
        search_query = text
        extension = ''
        extension_map = {'pdf': '.pdf', 'بي دي إف': '.pdf', 'csv': '.csv', 'اكسل': '.xlsx', 'excel': '.xlsx',
                         'صورة': '.png', 'image': '.png', 'word': '.docx'}
        lowered = text.casefold()
        for token, suffix in extension_map.items():
            if token in lowered:
                extension = suffix
                break
        if extension:
            search_query = re.sub(re.escape(token), ' ', text, flags=re.I)
        results = search_user_files(search_query, roots or [self.root], limit=limit)
        if extension:
            results = [r for r in results if str(r.get('path', '')).lower().endswith(extension)]
        return {'query': text, 'extension_filter': extension or None, 'results': results}

    # --------------------------------------- 51 code quality guard
    _MAX_FUNCTION_LINES = 80

    def code_quality_report(self, paths: list[str | Path]) -> dict[str, Any]:
        self._require('code_quality_guard')
        findings: list[dict[str, Any]] = []
        scanned = 0
        for raw in paths or []:
            file_path = Path(raw)
            if file_path.suffix != '.py' or not file_path.is_file():
                continue
            scanned += 1
            try:
                source = file_path.read_text(encoding='utf-8')
                tree = ast.parse(source)
            except (OSError, SyntaxError) as exc:
                findings.append({'file': str(file_path), 'rule': 'parse_error', 'detail': str(exc)})
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {'eval', 'exec'}:
                    findings.append({'file': str(file_path), 'rule': 'forbidden_eval',
                                     'line': node.lineno, 'detail': node.func.id})
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    length = (node.end_lineno or node.lineno) - node.lineno + 1
                    if length > self._MAX_FUNCTION_LINES:
                        findings.append({'file': str(file_path), 'rule': 'long_function',
                                         'line': node.lineno, 'detail': f'{node.name}: {length} lines'})
                    if not node.name.startswith('_') and ast.get_docstring(node) is None:
                        findings.append({'file': str(file_path), 'rule': 'missing_docstring',
                                         'line': node.lineno, 'detail': node.name})
                elif isinstance(node, ast.ExceptHandler) and node.type is None:
                    findings.append({'file': str(file_path), 'rule': 'bare_except', 'line': node.lineno, 'detail': ''})
            findings.append({'file': str(file_path), 'rule': 'todo_count',
                             'detail': str(len(re.findall(r'TODO|FIXME', source)))})
        penalties = sum(
            20 if f['rule'] in {'forbidden_eval', 'parse_error'} else
            5 if f['rule'] in {'long_function', 'bare_except'} else
            2 if f['rule'] == 'missing_docstring' else 0
            for f in findings
        )
        return {'scanned_files': scanned, 'findings': findings,
                'score': max(0, 100 - penalties)}
