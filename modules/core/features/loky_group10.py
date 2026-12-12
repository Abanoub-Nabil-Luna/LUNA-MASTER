"""Local honest cores for LOKY deferred features (group 10: 067, 068, 069, 078, 086, 088, 104, 118, 120, 122, 126, 129, 133, 136, 144, 159).

These features were deferred because their full behaviour needs a real device
(microphone, screen control, camera), heavy audio/LLM models or external tools.
This module implements the deterministic local protocol layer that works
without any of them: same contract as groups 1-9 — explicit feature gates,
JSON persistence, no network calls and no arbitrary code execution. Plans are
plan_only and every result says honestly what still needs a device or a model.

Catalog feature: LOKY-067.
Catalog feature: LOKY-068.
Catalog feature: LOKY-069.
Catalog feature: LOKY-078.
Catalog feature: LOKY-086.
Catalog feature: LOKY-088.
Catalog feature: LOKY-104.
Catalog feature: LOKY-118.
Catalog feature: LOKY-120.
Catalog feature: LOKY-122.
Catalog feature: LOKY-126.
Catalog feature: LOKY-129.
Catalog feature: LOKY-133.
Catalog feature: LOKY-136.
Catalog feature: LOKY-144.
Catalog feature: LOKY-159.

GitHub reference designs adopted (docs/research/FEATURE_115_GITHUB_SOURCES_2026-12-10_AR.md):
  067 visual automation builder: n8n style acyclic node graph validation.
  068 control session recorder: playwright trace/review/replay-plan protocol.
  069 window control planner: Windows-MCP style plan-only window geometry.
  078 multi-monitor awareness: home-assistant style device/area registry.
  086 instant UI generator: dify style declarative widget specs (template, no LLM).
  088 local collaboration: syncthing style staged change sets with conflict plan.
  104 sensor fusion: weighted multi-modal fusion with conflict detection.
  118 audio studio: audacity style track/clip timeline with overlap checks.
  120 pronunciation lab: faster-whisper style WER/CER scoring on transcripts.
  122 cinematic TTS planner: OpenVoice style narration timeline (plan only).
  126 audio effects planner: audiocraft style effect chain validation (plan only).
  129 digital forensics lab: plaso style super-timeline over provided events.
  133 digital life manager: local inventory with human-approved cleanup plans.
  136 project portfolio: AppFlowy style projects/tasks/progress (local).
  144 plugin dev lab: manifest validation + scaffold + safe-load plan (no exec).
  159 collaborative workspace: shared spaces with notes and sync summary.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FEATURES = [
    (67, 'منشئ الأتمتة المرئي', 'automation_builder'),
    (68, 'تسجيل جلسات التحكم ومراجعتها وإعادة تشغيلها', 'session_recorder'),
    (69, 'التحكم الميكانيكي بالنوافذ', 'window_planner'),
    (78, 'الوعي بتعدد الشاشات', 'monitor_awareness'),
    (86, 'مولّد الواجهات التفاعلية الفورية', 'ui_generator'),
    (88, 'العمل الجماعي المحلي', 'local_collab'),
    (104, 'دمج الحواس', 'sensor_fusion'),
    (118, 'استوديو الصوت الذكي', 'audio_studio'),
    (120, 'مختبر جودة النطق', 'pronunciation_lab'),
    (122, 'الإخراج الصوتي السينمائي', 'tts_planner'),
    (126, 'مختبر المؤثرات الصوتية', 'effects_lab'),
    (129, 'مختبر التحقيق الرقمي', 'forensics_lab'),
    (133, 'مدير الحياة الرقمية على الكمبيوتر', 'digital_life'),
    (136, 'مدير محفظة المشاريع', 'project_portfolio'),
    (144, 'مختبر تطوير إضافات LOKY', 'plugin_lab'),
    (159, 'LOKY Collaborative Workspace', 'workspace'),
]

_NODE_KINDS = ('trigger', 'action', 'condition')
_SESSION_ACTIONS = ('click', 'type', 'scroll', 'hotkey', 'wait')
_WINDOW_ACTIONS = ('move', 'resize', 'focus', 'minimize', 'maximize')
_WIDGET_KINDS = ('label', 'text_input', 'button', 'checkbox', 'dropdown', 'slider')
_CHANGE_OPS = ('add', 'edit', 'delete')
_MODALITIES = ('audio', 'vision', 'motion', 'text', 'thermal')
_ITEM_KINDS = ('app', 'file', 'cache', 'download')
_PRIORITIES = ('high', 'normal', 'low')
_PLUGIN_PERMS = ('read_files', 'write_files', 'network', 'system_exec', 'notifications')
_EFFECT_RANGES = {
    'gain': {'gain_db': (-24.0, 24.0)},
    'eq': {'freq_hz': (20.0, 20000.0), 'gain_db': (-18.0, 18.0)},
    'compressor': {'ratio': (1.0, 20.0)},
    'reverb': {'mix_pct': (0.0, 100.0)},
    'delay': {'time_s': (0.0, 2.0)},
    'normalize': {'target_db': (-12.0, 0.0)},
}


def _edit_distance(a: str, b: str) -> int:
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


class GroupTenServices:
    GROUP_KEY = 'group10'

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'group10'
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
            raise RuntimeError('الميزة أو المجموعة العاشرة متوقفة. فعّلها من مركز المهارات.')

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    # --------------------------------------------- 67 visual automation builder
    def create_flow(self, name: str) -> dict[str, Any]:
        self._require('automation_builder')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم التدفّق مطلوب.')
        flows = self.data.setdefault('flows', [])
        flow = {'id': len(flows) + 1, 'name': name, 'nodes': [], 'edges': [], 'created_at': self._now()}
        flows.append(flow)
        self._save()
        return dict(flow)

    def _flow(self, flow_id: int) -> dict[str, Any]:
        for flow in self.data.get('flows', []):
            if flow['id'] == int(flow_id):
                return flow
        raise KeyError(f'لا يوجد تدفّق بهذا الرقم: {flow_id}')

    def add_node(self, flow_id: int, key: str, kind: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._require('automation_builder')
        flow = self._flow(flow_id)
        key = str(key or '').strip()
        kind = str(kind or '').strip().lower()
        if not key:
            raise ValueError('كل عقدة تحتاج مفتاحًا.')
        if any(n['key'] == key for n in flow['nodes']):
            raise ValueError(f'مفتاح العقدة مكرر: {key}')
        if kind not in _NODE_KINDS:
            raise ValueError(f'نوع العقدة يجب أن يكون واحدًا من: {", ".join(_NODE_KINDS)}')
        node = {'key': key, 'kind': kind, 'params': dict(params or {})}
        flow['nodes'].append(node)
        self._save()
        return dict(node)

    def connect(self, flow_id: int, src: str, dst: str) -> dict[str, Any]:
        self._require('automation_builder')
        flow = self._flow(flow_id)
        src, dst = str(src or '').strip(), str(dst or '').strip()
        keys = {n['key'] for n in flow['nodes']}
        if src not in keys or dst not in keys:
            raise ValueError('الاتصال يحتاج عقدتين موجودتين في التدفّق.')
        if src == dst:
            raise ValueError('لا يمكن ربط العقدة بنفسها.')
        flow['edges'].append({'from': src, 'to': dst})
        if self._has_cycle(flow):
            flow['edges'].pop()
            self._save()
            raise ValueError('اتصال دائري مرفوض — التدفّقات يجب أن تكون غير دائرية.')
        self._save()
        return {'from': src, 'to': dst, 'edges': len(flow['edges'])}

    @staticmethod
    def _has_cycle(flow: dict[str, Any]) -> bool:
        graph: dict[str, list[str]] = {n['key']: [] for n in flow['nodes']}
        for e in flow['edges']:
            graph[e['from']].append(e['to'])
        seen, stack = set(), set()

        def visit(node: str) -> bool:
            if node in stack:
                return True
            if node in seen:
                return False
            seen.add(node)
            stack.add(node)
            if any(visit(nxt) for nxt in graph.get(node, [])):
                return True
            stack.discard(node)
            return False

        return any(visit(n['key']) for n in flow['nodes'])

    def validate_flow(self, flow_id: int) -> dict[str, Any]:
        self._require('automation_builder')
        flow = self._flow(flow_id)
        issues = []
        triggers = [n['key'] for n in flow['nodes'] if n['kind'] == 'trigger']
        if len(triggers) != 1:
            issues.append(f'يجب أن يبدأ التدفّق بعقدة trigger واحدة (الحالي: {len(triggers)}).')
        reachable: set[str] = set()
        if triggers:
            queue = [triggers[0]]
            while queue:
                cur = queue.pop(0)
                if cur in reachable:
                    continue
                reachable.add(cur)
                queue.extend(e['to'] for e in flow['edges'] if e['from'] == cur)
        orphans = [n['key'] for n in flow['nodes'] if n['key'] not in reachable]
        if orphans:
            issues.append(f'عقد غير مرتبطة بعقدة البداية: {", ".join(orphans)}.')
        return {'flow': flow['name'], 'nodes': len(flow['nodes']), 'edges': len(flow['edges']),
                'valid': not issues, 'issues': issues}

    def export_plan(self, flow_id: int) -> dict[str, Any]:
        self._require('automation_builder')
        check = self.validate_flow(flow_id)
        flow = self._flow(flow_id)
        if not check['valid']:
            raise ValueError('صحّح مشاكل التدفّق قبل تصدير الخطة: ' + ' | '.join(check['issues']))
        triggers = [n['key'] for n in flow['nodes'] if n['kind'] == 'trigger'][0]
        order, queue = [], [triggers]
        while queue:
            cur = queue.pop(0)
            if any(s['node'] == cur for s in order):
                continue
            order.append({'node': cur, 'kind': next(n['kind'] for n in flow['nodes'] if n['key'] == cur)})
            queue.extend(e['to'] for e in flow['edges'] if e['from'] == cur)
        return {'flow': flow['name'], 'steps': order, 'mode': 'plan_only',
                'note_ar': 'خطة تنفيذ فقط — التشغيل الفعلي يحتاج طبقة تنفيذ آمنة لاحقًا.'}

    # --------------------------------------------- 68 control session recorder
    def start_session(self, name: str) -> dict[str, Any]:
        self._require('session_recorder')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم الجلسة مطلوب.')
        sessions = self.data.setdefault('sessions', [])
        session = {'id': len(sessions) + 1, 'name': name, 'actions': [], 'created_at': self._now()}
        sessions.append(session)
        self._save()
        return dict(session)

    def record_action(self, session_id: int, action: str, target: str, delay_s: float = 0.5) -> dict[str, Any]:
        self._require('session_recorder')
        for session in self.data.get('sessions', []):
            if session['id'] == int(session_id):
                action = str(action or '').strip().lower()
                if action not in _SESSION_ACTIONS:
                    raise ValueError(f'نوع الإجراء يجب أن يكون واحدًا من: {", ".join(_SESSION_ACTIONS)}')
                delay = float(delay_s)
                if delay < 0:
                    raise ValueError('المدة بين الإجراءات لا يمكن أن تكون سالبة.')
                entry = {'action': action, 'target': str(target or '').strip(),
                         'delay_s': round(delay, 3), 'at': self._now()}
                session['actions'].append(entry)
                self._save()
                return dict(entry)
        raise KeyError(f'لا توجد جلسة بهذا الرقم: {session_id}')

    def review_session(self, session_id: int) -> dict[str, Any]:
        self._require('session_recorder')
        for session in self.data.get('sessions', []):
            if session['id'] == int(session_id):
                counts: dict[str, int] = {}
                for a in session['actions']:
                    counts[a['action']] = counts.get(a['action'], 0) + 1
                rapid = sum(1 for a in session['actions'][1:] if a['delay_s'] < 0.2)
                return {'session': session['name'], 'actions': len(session['actions']),
                        'by_kind': counts, 'total_s': round(sum(a['delay_s'] for a in session['actions']), 3),
                        'rapid_flags': rapid,
                        'note_ar': 'إجراءات سريعة جدًا (أقل من 0.2 ثانية) تُعلَّم للمراجعة.'}
        raise KeyError(f'لا توجد جلسة بهذا الرقم: {session_id}')

    def replay_plan(self, session_id: int, speed: float = 1.0) -> dict[str, Any]:
        self._require('session_recorder')
        speed = float(speed)
        if speed <= 0:
            raise ValueError('سرعة إعادة التشغيل يجب أن تكون موجبة.')
        for session in self.data.get('sessions', []):
            if session['id'] == int(session_id):
                steps = [{'step': i + 1, 'action': a['action'], 'target': a['target'],
                          'delay_s': round(a['delay_s'] / speed, 3)}
                         for i, a in enumerate(session['actions'])]
                return {'session': session['name'], 'speed': round(speed, 3), 'steps': steps,
                        'mode': 'plan_only',
                        'note_ar': 'خطة إعادة تشغيل فقط — التنفيذ الفعلي يحتاج جهازًا حقيقيًا (LOKY-066/069).'}
        raise KeyError(f'لا توجد جلسة بهذا الرقم: {session_id}')

    # --------------------------------------------- 69 window control planner
    def declare_screen(self, name: str, width: int, height: int) -> dict[str, Any]:
        self._require('window_planner')
        name = str(name or '').strip()
        width, height = int(width), int(height)
        if not name:
            raise ValueError('اسم الشاشة مطلوب.')
        if width <= 0 or height <= 0:
            raise ValueError('أبعاد الشاشة يجب أن تكون موجبة.')
        screens = self.data.setdefault('screens', {})
        screens[name] = {'width': width, 'height': height}
        self._save()
        return {'screen': name, 'width': width, 'height': height}

    def plan_window_action(self, window: str, action: str, screen: str,
                           x: int = 0, y: int = 0, w: int = 0, h: int = 0) -> dict[str, Any]:
        self._require('window_planner')
        action = str(action or '').strip().lower()
        if action not in _WINDOW_ACTIONS:
            raise ValueError(f'إجراء النافذة يجب أن يكون واحدًا من: {", ".join(_WINDOW_ACTIONS)}')
        info = self.data.get('screens', {}).get(str(screen or '').strip())
        if info is None:
            raise KeyError(f'الشاشة غير معلنة: {screen}')
        x, y, w, h = int(x), int(y), int(w), int(h)
        if action in ('move', 'resize'):
            if x < 0 or y < 0:
                raise ValueError('إحداثيات النافذة لا يمكن أن تكون سالبة.')
            if x + w > info['width'] or y + h > info['height']:
                raise ValueError('النافذة تتجاوز حدود الشاشة المعلنة.')
        return {'window': str(window or '').strip(), 'action': action, 'screen': screen,
                'geometry': {'x': x, 'y': y, 'w': w, 'h': h}, 'mode': 'plan_only',
                'note_ar': 'خطة فقط — التنفيذ يحتاج Windows حقيقيًا (قرار D-06 مؤجَّل).'}

    # --------------------------------------------- 78 multi-monitor awareness
    def register_monitor(self, name: str, width: int, height: int, primary: bool = False) -> dict[str, Any]:
        self._require('monitor_awareness')
        name = str(name or '').strip()
        width, height = int(width), int(height)
        if not name:
            raise ValueError('اسم الشاشة مطلوب.')
        if width <= 0 or height <= 0:
            raise ValueError('أبعاد الشاشة يجب أن تكون موجبة.')
        monitors = self.data.setdefault('monitors', {})
        if primary and any(m.get('primary') for m in monitors.values()):
            raise ValueError('يوجد شاشة رئيسية بالفعل — أزلها أولًا.')
        monitors[name] = {'width': width, 'height': height, 'primary': bool(primary), 'windows': []}
        self._save()
        return {'monitor': name, 'width': width, 'height': height, 'primary': bool(primary)}

    def place_window(self, window: str, monitor: str, x: int, y: int, w: int, h: int) -> dict[str, Any]:
        self._require('monitor_awareness')
        info = self.data.get('monitors', {}).get(str(monitor or '').strip())
        if info is None:
            raise KeyError(f'الشاشة غير مسجّلة: {monitor}')
        x, y, w, h = int(x), int(y), int(w), int(h)
        if w <= 0 or h <= 0:
            raise ValueError('أبعاد النافذة يجب أن تكون موجبة.')
        if x < 0 or y < 0 or x + w > info['width'] or y + h > info['height']:
            raise ValueError('النافذة تتجاوز حدود الشاشة.')
        info['windows'].append({'window': str(window or '').strip(), 'x': x, 'y': y, 'w': w, 'h': h})
        self._save()
        return {'monitor': monitor, 'placed': len(info['windows']), 'window': str(window or '').strip()}

    def layout_report(self) -> dict[str, Any]:
        self._require('monitor_awareness')
        monitors = self.data.get('monitors', {}) or {}
        return {'monitors': {k: {'size': f"{v['width']}x{v['height']}", 'primary': v['primary'],
                                 'windows': len(v['windows'])} for k, v in monitors.items()},
                'total_windows': sum(len(v['windows']) for v in monitors.values()),
                'note_ar': 'تخطيط معلن يدويًا — كشف الشاشات الفعلي يحتاج جهازًا حقيقيًا.'}

    # --------------------------------------------- 86 instant UI generator
    def generate_ui(self, title: str, widgets: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('ui_generator')
        title = str(title or '').strip()
        if not title:
            raise ValueError('عنوان الواجهة مطلوب.')
        if not widgets:
            raise ValueError('الواجهة تحتاج عنصرًا واحدًا على الأقل.')
        spec = []
        for i, w in enumerate(widgets, 1):
            kind = str(w.get('kind') or '').strip().lower()
            label = str(w.get('label') or '').strip()
            if kind not in _WIDGET_KINDS:
                raise ValueError(f'نوع العنصر رقم {i} غير مدعوم: {kind}. المسموح: {", ".join(_WIDGET_KINDS)}')
            if not label:
                raise ValueError(f'العنصر رقم {i} يحتاج تسمية.')
            item = {'id': f'w{i}', 'kind': kind, 'label': label}
            if kind == 'dropdown':
                options = [str(o).strip() for o in (w.get('options') or []) if str(o).strip()]
                if not options:
                    raise ValueError(f'القائمة المنسدلة «{label}» تحتاج خيارًا واحدًا على الأقل.')
                item['options'] = options
            if kind == 'slider':
                lo, hi = float(w.get('min', 0)), float(w.get('max', 100))
                if lo >= hi:
                    raise ValueError(f'المؤشر «{label}» يحتاج حدًّا أدنى أصغر من الأقصى.')
                item['min'], item['max'] = lo, hi
            spec.append(item)
        uis = self.data.setdefault('uis', [])
        ui = {'id': len(uis) + 1, 'title': title, 'widgets': spec, 'created_at': self._now()}
        uis.append(ui)
        self._save()
        return {'id': ui['id'], 'title': title, 'widgets': spec, 'mode': 'spec_only',
                'note_ar': 'مواصفة واجهة قوالبية محلية — التوليد الحر بالكامل يحتاج LLM لاحقًا.'}

    def ui_preview(self, ui_id: int) -> dict[str, Any]:
        self._require('ui_generator')
        for ui in self.data.get('uis', []):
            if ui['id'] == int(ui_id):
                lines = [ui['title'], '=' * len(ui['title'])]
                for w in ui['widgets']:
                    suffix = ''
                    if w['kind'] == 'dropdown':
                        suffix = ' (' + ' / '.join(w['options']) + ')'
                    elif w['kind'] == 'slider':
                        suffix = f" [{w['min']}..{w['max']}]"
                    lines.append(f"[{w['kind']}] {w['label']}{suffix}")
                return {'id': ui['id'], 'preview': '\n'.join(lines)}
        raise KeyError(f'لا توجد واجهة بهذا الرقم: {ui_id}')

    # --------------------------------------------- 88 local collaboration
    def register_device(self, name: str) -> dict[str, Any]:
        self._require('local_collab')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم الجهاز مطلوب.')
        devices = self.data.setdefault('devices', [])
        if name not in devices:
            devices.append(name)
            self._save()
        return {'devices': list(devices)}

    def stage_changes(self, device: str, changes: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('local_collab')
        device = str(device or '').strip()
        if device not in self.data.get('devices', []):
            raise KeyError(f'الجهاز غير مسجّل: {device}')
        clean = []
        for c in changes or []:
            path = str(c.get('path') or '').strip()
            op = str(c.get('op') or '').strip().lower()
            if not path:
                raise ValueError('كل تغيير يحتاج مسارًا.')
            if op not in _CHANGE_OPS:
                raise ValueError(f'نوع العملية يجب أن يكون واحدًا من: {", ".join(_CHANGE_OPS)}')
            clean.append({'device': device, 'path': path, 'op': op})
        staged = self.data.setdefault('staged', [])
        staged.extend(clean)
        self._save()
        return {'staged': len(clean), 'total_staged': len(staged)}

    def sync_plan(self) -> dict[str, Any]:
        self._require('local_collab')
        staged = self.data.get('staged', []) or []
        by_path: dict[str, list[dict[str, Any]]] = {}
        for c in staged:
            by_path.setdefault(c['path'], []).append(c)
        auto, conflicts = [], []
        for path, entries in sorted(by_path.items()):
            devices = {e['device'] for e in entries}
            if len(devices) > 1:
                conflicts.append({'path': path, 'devices': sorted(devices),
                                  'ops': [e['op'] for e in entries]})
            else:
                auto.append({'path': path, 'op': entries[-1]['op'], 'device': entries[0]['device']})
        return {'auto': auto, 'needs_human': conflicts, 'mode': 'plan_only',
                'note_ar': 'النقل الفعلي بين الأجهزة يتم عبر مجلد مشترك خارجي (مثل syncthing) خارج حدود LUNA.'}

    # --------------------------------------------- 104 sensor fusion
    def register_sensor(self, name: str, modality: str, weight: float = 1.0) -> dict[str, Any]:
        self._require('sensor_fusion')
        name = str(name or '').strip()
        modality = str(modality or '').strip().lower()
        weight = float(weight)
        if not name:
            raise ValueError('اسم الحسّاس مطلوب.')
        if modality not in _MODALITIES:
            raise ValueError(f'الحاسّة يجب أن تكون واحدة من: {", ".join(_MODALITIES)}')
        if weight <= 0:
            raise ValueError('وزن الحسّاس يجب أن يكون موجبًا.')
        sensors = self.data.setdefault('sensors', {})
        sensors[name] = {'modality': modality, 'weight': weight, 'readings': []}
        self._save()
        return {'sensor': name, 'modality': modality, 'weight': weight}

    def submit_reading(self, sensor: str, value: float, confidence: float) -> dict[str, Any]:
        self._require('sensor_fusion')
        info = self.data.get('sensors', {}).get(str(sensor or '').strip())
        if info is None:
            raise KeyError(f'الحسّاس غير مسجّل: {sensor}')
        confidence = float(confidence)
        if not 0 <= confidence <= 1:
            raise ValueError('الثقة يجب أن تكون بين 0 و 1.')
        reading = {'value': float(value), 'confidence': confidence, 'at': self._now()}
        info['readings'].append(reading)
        self._save()
        return {'sensor': sensor, 'readings': len(info['readings'])}

    def fuse(self, modality: str) -> dict[str, Any]:
        self._require('sensor_fusion')
        modality = str(modality or '').strip().lower()
        if modality not in _MODALITIES:
            raise ValueError(f'الحاسّة يجب أن تكون واحدة من: {", ".join(_MODALITIES)}')
        values = []
        for name, info in self.data.get('sensors', {}).items():
            if info['modality'] == modality and info['readings']:
                last = info['readings'][-1]
                values.append({'sensor': name, 'value': last['value'],
                               'w': info['weight'] * last['confidence']})
        if not values:
            raise ValueError(f'لا توجد قراءات لحاسّة «{modality}».')
        total_w = sum(v['w'] for v in values) or 1.0
        fused = sum(v['value'] * v['w'] for v in values) / total_w
        spread = max(v['value'] for v in values) - min(v['value'] for v in values)
        return {'modality': modality, 'fused': round(fused, 4), 'spread': round(spread, 4),
                'status': 'consistent' if spread <= 0.2 * max(1.0, abs(fused)) else 'conflict',
                'inputs': [v['sensor'] for v in values],
                'note_ar': 'دمج محلي موزون — القنوات الحقيقية تحتاج أجهزة فعلية.'}

    # --------------------------------------------- 118 audio studio
    def create_audio_project(self, name: str, sample_rate: int = 44100) -> dict[str, Any]:
        self._require('audio_studio')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم المشروع الصوتي مطلوب.')
        rate = int(sample_rate)
        if rate not in (8000, 16000, 22050, 44100, 48000):
            raise ValueError('معدل العيّنات غير مدعوم: 8000/16000/22050/44100/48000.')
        projects = self.data.setdefault('audio_projects', [])
        project = {'id': len(projects) + 1, 'name': name, 'sample_rate': rate,
                   'clips': [], 'created_at': self._now()}
        projects.append(project)
        self._save()
        return dict(project)

    def add_clip(self, project_id: int, track: int, name: str, start_s: float, duration_s: float) -> dict[str, Any]:
        self._require('audio_studio')
        for project in self.data.get('audio_projects', []):
            if project['id'] == int(project_id):
                name = str(name or '').strip()
                start_s, duration_s = float(start_s), float(duration_s)
                track = int(track)
                if not name:
                    raise ValueError('اسم المقطع مطلوب.')
                if track < 1:
                    raise ValueError('رقم المسار يبدأ من 1.')
                if start_s < 0 or duration_s <= 0:
                    raise ValueError('البداية يجب أن تكون صفرًا أو أكثر والمدة موجبة.')
                end = start_s + duration_s
                for clip in project['clips']:
                    if clip['track'] == track and start_s < clip['end_s'] and clip['start_s'] < end:
                        raise ValueError(f"تداخل مع المقطع «{clip['name']}» على نفس المسار.")
                clip = {'track': track, 'name': name, 'start_s': round(start_s, 3),
                        'end_s': round(end, 3)}
                project['clips'].append(clip)
                self._save()
                return dict(clip)
        raise KeyError(f'لا يوجد مشروع صوتي بهذا الرقم: {project_id}')

    def edit_plan(self, project_id: int) -> dict[str, Any]:
        self._require('audio_studio')
        for project in self.data.get('audio_projects', []):
            if project['id'] == int(project_id):
                clips = sorted(project['clips'], key=lambda c: (c['track'], c['start_s']))
                total = max((c['end_s'] for c in clips), default=0.0)
                return {'project': project['name'], 'sample_rate': project['sample_rate'],
                        'clips': clips, 'timeline_s': round(total, 3), 'mode': 'plan_only',
                        'note_ar': 'خطة مونتاج فقط — التصدير الصوتي يحتاج محرك صوت بعد التثبيت.'}
        raise KeyError(f'لا يوجد مشروع صوتي بهذا الرقم: {project_id}')

    # --------------------------------------------- 120 pronunciation lab
    def score_pronunciation(self, reference: str, hypothesis: str) -> dict[str, Any]:
        self._require('pronunciation_lab')
        ref_words = str(reference or '').split()
        hyp_words = str(hypothesis or '').split()
        if not ref_words:
            raise ValueError('النص المرجعي مطلوب.')
        wer = _edit_distance(ref_words, hyp_words) / len(ref_words)
        ref_chars = str(reference or '').replace(' ', '')
        hyp_chars = str(hypothesis or '').replace(' ', '')
        cer = _edit_distance(ref_chars, hyp_chars) / max(1, len(ref_chars))
        entry = {'reference': str(reference or ''), 'hypothesis': str(hypothesis or ''),
                 'wer': round(wer, 4), 'cer': round(cer, 4), 'score': round(max(0.0, 1.0 - wer), 4),
                 'at': self._now()}
        history = self.data.setdefault('pronunciation_history', [])
        history.append(entry)
        self._save()
        entry['note_ar'] = 'حساب نصي صرف — التسجيل والتقييم الصوتي يحتاج مايكًا ونموذجًا.'
        return entry

    def pronunciation_report(self) -> dict[str, Any]:
        self._require('pronunciation_lab')
        history = self.data.get('pronunciation_history', []) or []
        if not history:
            return {'samples': 0}
        return {'samples': len(history),
                'avg_wer': round(sum(h['wer'] for h in history) / len(history), 4),
                'best_score': max(h['score'] for h in history),
                'worst_score': min(h['score'] for h in history)}

    # --------------------------------------------- 122 cinematic TTS planner
    def plan_narration(self, title: str, script: str, tone: str = 'friendly', wps: float = 2.5) -> dict[str, Any]:
        self._require('tts_planner')
        title = str(title or '').strip()
        script = str(script or '').strip()
        if not title:
            raise ValueError('عنوان السرد مطلوب.')
        if not script:
            raise ValueError('نص السرد مطلوب.')
        wps = float(wps)
        if wps <= 0:
            raise ValueError('سرعة الكلام (كلمة/ثانية) يجب أن تكون موجبة.')
        sentences = [s.strip() for s in re.split(r'[.!?؟]+\s*', script) if s.strip()]
        if not sentences:
            raise ValueError('لم يُعثر على جمل في النص.')
        cursor, segments = 0.0, []
        for i, sentence in enumerate(sentences, 1):
            words = len(sentence.split())
            duration = round(words / wps, 3)
            segments.append({'segment': i, 'words': words, 'start_s': round(cursor, 3),
                             'duration_s': duration})
            cursor += duration
        return {'title': title, 'tone': str(tone or 'friendly'), 'segments': segments,
                'total_s': round(cursor, 3), 'mode': 'plan_only',
                'note_ar': 'خطة توقيت فقط — الصوت الفعلي يحتاج نموذج TTS (مثل OpenVoice) بعد التثبيت.'}

    # --------------------------------------------- 126 audio effects planner
    def design_chain(self, name: str, effects: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('effects_lab')
        name = str(name or '').strip()
        if not name:
            raise ValueError('اسم سلسلة المؤثرات مطلوب.')
        if not effects:
            raise ValueError('السلسلة تحتاج مؤثرًا واحدًا على الأقل.')
        clean = []
        for i, eff in enumerate(effects, 1):
            kind = str(eff.get('kind') or '').strip().lower()
            if kind not in _EFFECT_RANGES:
                raise ValueError(f"المؤثر رقم {i} غير مدعوم: {kind}. المسموح: {', '.join(_EFFECT_RANGES)}")
            params = {}
            for pname, (lo, hi) in _EFFECT_RANGES[kind].items():
                value = float(eff.get(pname, lo))
                if not lo <= value <= hi:
                    raise ValueError(f"قيمة {pname} للمؤثر {kind} يجب أن تكون بين {lo} و {hi}.")
                params[pname] = value
            clean.append({'kind': kind, **params})
        chains = self.data.setdefault('effect_chains', [])
        chain = {'id': len(chains) + 1, 'name': name, 'effects': clean, 'created_at': self._now()}
        chains.append(chain)
        self._save()
        return dict(chain)

    def effects_report(self) -> dict[str, Any]:
        self._require('effects_lab')
        chains = self.data.get('effect_chains', []) or []
        return {'chains': len(chains),
                'by_kind': sorted({e['kind'] for c in chains for e in c['effects']}),
                'mode': 'plan_only',
                'note_ar': 'سلاسل مؤثرات مُتحقَّقة فقط — التوليد الفعلي يحتاج نماذج/GPU بعد التثبيت.'}

    # --------------------------------------------- 129 digital forensics lab
    def import_events(self, events: list[dict[str, Any]]) -> dict[str, Any]:
        self._require('forensics_lab')
        clean = []
        for e in events or []:
            ts = str(e.get('ts') or '').strip()
            source = str(e.get('source') or '').strip()
            kind = str(e.get('kind') or '').strip()
            if not ts or not source or not kind:
                raise ValueError('كل حدث يحتاج ts و source و kind.')
            clean.append({'ts': ts, 'source': source, 'kind': kind,
                          'detail': str(e.get('detail') or '').strip()})
        if not clean:
            raise ValueError('قائمة الأحداث مطلوبة.')
        clean.sort(key=lambda x: x['ts'])
        stored = self.data.setdefault('forensics_events', [])
        stored.extend(clean)
        self._save()
        return {'imported': len(clean), 'total': len(stored)}

    def hash_file(self, path: str) -> dict[str, Any]:
        self._require('forensics_lab')
        target = Path(str(path or '').strip())
        if not target.is_absolute():
            target = self.root / target
        target = target.resolve()
        if not str(target).startswith(str(self.root)):
            raise ValueError('فحص البصمة مقصور على ملفات داخل مجلد المشروع.')
        if not target.is_file():
            raise KeyError(f'الملف غير موجود: {target}')
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        return {'path': target.name, 'sha256': digest, 'size_bytes': target.stat().st_size,
                'note_ar': 'قراءة فقط — بصمة SHA-256 للتحقق من سلامة الملف.'}

    def timeline(self, source: str | None = None) -> dict[str, Any]:
        self._require('forensics_lab')
        events = self.data.get('forensics_events', []) or []
        if source:
            events = [e for e in events if e['source'] == str(source).strip()]
        return {'events': events, 'count': len(events)}

    def flag_anomalies(self) -> dict[str, Any]:
        self._require('forensics_lab')
        events = self.data.get('forensics_events', []) or []
        bursts: dict[tuple[str, str], int] = {}
        for e in events:
            key = (e['source'], e['ts'])
            bursts[key] = bursts.get(key, 0) + 1
        flags = [{'source': s, 'ts': ts, 'count': n}
                 for (s, ts), n in sorted(bursts.items()) if n >= 3]
        return {'anomalies': flags, 'count': len(flags),
                'note_ar': 'انفجار أحداث = 3 أحداث أو أكثر من نفس المصدر في نفس الثانية.'}

    # --------------------------------------------- 133 digital life manager
    def record_item(self, path: str, kind: str, size_mb: float, last_used_days: int) -> dict[str, Any]:
        self._require('digital_life')
        path = str(path or '').strip()
        kind = str(kind or '').strip().lower()
        size_mb = float(size_mb)
        last_used_days = int(last_used_days)
        if not path:
            raise ValueError('مسار العنصر مطلوب.')
        if kind not in _ITEM_KINDS:
            raise ValueError(f'نوع العنصر يجب أن يكون واحدًا من: {", ".join(_ITEM_KINDS)}')
        if size_mb < 0 or last_used_days < 0:
            raise ValueError('الحجم ومدة عدم الاستخدام لا يمكن أن يكونا سالبين.')
        items = self.data.setdefault('life_items', {})
        items[path] = {'kind': kind, 'size_mb': size_mb, 'last_used_days': last_used_days,
                       'recorded_at': self._now()}
        self._save()
        return {'path': path, **items[path]}

    def cleanup_plan(self, days_unused: int = 30) -> dict[str, Any]:
        self._require('digital_life')
        days_unused = int(days_unused)
        if days_unused < 0:
            raise ValueError('حد عدم الاستخدام لا يمكن أن يكون سالبًا.')
        archive, delete_candidates = [], []
        for path, item in sorted(self.data.get('life_items', {}).items()):
            if item['last_used_days'] >= days_unused:
                if item['kind'] == 'cache':
                    delete_candidates.append(path)
                else:
                    archive.append(path)
        return {'archive': archive, 'delete_with_human_approval': delete_candidates,
                'mode': 'plan_only',
                'note_ar': 'لا حذف تلقائي — الحذف يحتاج موافقة بشرية صريحة.'}

    def life_report(self) -> dict[str, Any]:
        self._require('digital_life')
        items = self.data.get('life_items', {}) or {}
        by_kind: dict[str, dict[str, float]] = {}
        for item in items.values():
            kind = item['kind']
            entry = by_kind.setdefault(kind, {'count': 0, 'size_mb': 0.0})
            entry['count'] += 1
            entry['size_mb'] += item['size_mb']
        return {'items': len(items), 'total_mb': round(sum(i['size_mb'] for i in items.values()), 2),
                'by_kind': by_kind}

    # --------------------------------------------- 136 project portfolio
    def create_project(self, name: str, goal: str) -> dict[str, Any]:
        self._require('project_portfolio')
        name, goal = str(name or '').strip(), str(goal or '').strip()
        if not name or not goal:
            raise ValueError('اسم المشروع وهدفه مطلوبان.')
        projects = self.data.setdefault('portfolio', [])
        project = {'id': len(projects) + 1, 'name': name, 'goal': goal, 'tasks': [],
                   'created_at': self._now()}
        projects.append(project)
        self._save()
        return {'id': project['id'], 'name': name, 'goal': goal}

    def add_task(self, project_id: int, title: str, priority: str = 'normal') -> dict[str, Any]:
        self._require('project_portfolio')
        priority = str(priority or 'normal').strip().lower()
        if priority not in _PRIORITIES:
            raise ValueError(f'الأولوية يجب أن تكون واحدة من: {", ".join(_PRIORITIES)}')
        for project in self.data.get('portfolio', []):
            if project['id'] == int(project_id):
                title = str(title or '').strip()
                if not title:
                    raise ValueError('عنوان المهمة مطلوب.')
                task = {'id': len(project['tasks']) + 1, 'title': title,
                        'priority': priority, 'done': False}
                project['tasks'].append(task)
                self._save()
                return dict(task)
        raise KeyError(f'لا يوجد مشروع بهذا الرقم: {project_id}')

    def complete_task(self, project_id: int, task_id: int) -> dict[str, Any]:
        self._require('project_portfolio')
        for project in self.data.get('portfolio', []):
            if project['id'] == int(project_id):
                for task in project['tasks']:
                    if task['id'] == int(task_id):
                        if task['done']:
                            raise ValueError('المهمة منجزة بالفعل.')
                        task['done'] = True
                        self._save()
                        return dict(task)
                raise KeyError(f'لا توجد مهمة بهذا الرقم: {task_id}')
        raise KeyError(f'لا يوجد مشروع بهذا الرقم: {project_id}')

    def portfolio_report(self) -> dict[str, Any]:
        self._require('project_portfolio')
        rank = {p: i for i, p in enumerate(_PRIORITIES)}
        report = []
        for project in self.data.get('portfolio', []):
            tasks = project['tasks']
            done = sum(1 for t in tasks if t['done'])
            pending = sorted((t for t in tasks if not t['done']),
                             key=lambda t: (rank[t['priority']], t['id']))
            report.append({'project': project['name'], 'goal': project['goal'],
                           'total': len(tasks), 'done': done,
                           'progress': round(done / len(tasks), 3) if tasks else 0.0,
                           'next_actions': [t['title'] for t in pending[:5]]})
        return {'projects': report}

    # --------------------------------------------- 144 plugin dev lab
    def validate_manifest(self, manifest: dict[str, Any]) -> dict[str, Any]:
        self._require('plugin_lab')
        name = str(manifest.get('name') or '').strip()
        version = str(manifest.get('version') or '').strip()
        permissions = manifest.get('permissions') or []
        if not name:
            raise ValueError('اسم الإضافة مطلوب في البيان.')
        if not re.fullmatch(r'\d+\.\d+\.\d+', version):
            raise ValueError('الإصدار يجب أن يكون بصيغة semver: 1.0.0.')
        if not isinstance(permissions, list) or not permissions:
            raise ValueError('البيان يحتاج قائمة صلاحيات.')
        unknown = [p for p in permissions if str(p) not in _PLUGIN_PERMS]
        if unknown:
            raise ValueError(f"صلاحيات غير معروفة: {', '.join(map(str, unknown))}. المسموح: {', '.join(_PLUGIN_PERMS)}")
        return {'name': name, 'version': version,
                'permissions': [str(p) for p in permissions], 'valid': True}

    def scaffold(self, name: str, permissions: list[str]) -> dict[str, Any]:
        self._require('plugin_lab')
        self.validate_manifest({'name': name, 'version': '0.1.0', 'permissions': permissions})
        files = {
            'manifest.json': json.dumps({'name': str(name), 'version': '0.1.0',
                                         'permissions': list(permissions)}, ensure_ascii=False, indent=2),
            'README.md': f"# إضافة {name}\n\nمولّدة من مختبر تطوير إضافات LOKY.\n",
            'tests/test_placeholder.py': 'def test_placeholder():\n    assert True\n',
        }
        scaffolds = self.data.setdefault('scaffolds', [])
        scaffolds.append({'name': str(name), 'permissions': list(permissions), 'files': list(files),
                          'created_at': self._now()})
        self._save()
        return {'name': str(name), 'files': files,
                'note_ar': 'هيكل ملفات نصي فقط — لا يُكتب أي كود تنفيذي هنا.'}

    def safe_load_plan(self, manifest: dict[str, Any]) -> dict[str, Any]:
        self._require('plugin_lab')
        check = self.validate_manifest(manifest)
        return {'plugin': check['name'], 'steps': [
            {'step': 1, 'action': 'verify_checksum', 'detail': 'التحقق من بصمة SHA-256 للحزمة.'},
            {'step': 2, 'action': 'copy_to_sandbox', 'detail': 'نسخ الإضافة إلى مجلد معزول.'},
            {'step': 3, 'action': 'declare_permissions', 'detail': f"الصلاحيات المعلنة: {', '.join(check['permissions'])}."},
            {'step': 4, 'action': 'human_review_gate', 'detail': 'مراجعة بشرية إلزامية قبل أي تحميل.'},
        ], 'mode': 'plan_only',
            'note_ar': 'تحميل كود حقيقي متوقف تمامًا — الخطة للتوثيق والمراجعة فقط.'}

    # --------------------------------------------- 159 collaborative workspace
    def create_space(self, name: str, members: list[str]) -> dict[str, Any]:
        self._require('workspace')
        name = str(name or '').strip()
        clean = [str(m).strip() for m in (members or []) if str(m).strip()]
        if not name:
            raise ValueError('اسم المساحة مطلوب.')
        if not clean:
            raise ValueError('المساحة تحتاج عضوًا واحدًا على الأقل.')
        spaces = self.data.setdefault('spaces', [])
        space = {'id': len(spaces) + 1, 'name': name, 'members': clean, 'notes': [],
                 'created_at': self._now()}
        spaces.append(space)
        self._save()
        return {'id': space['id'], 'name': name, 'members': clean}

    def post_note(self, space_id: int, author: str, text: str) -> dict[str, Any]:
        self._require('workspace')
        for space in self.data.get('spaces', []):
            if space['id'] == int(space_id):
                author = str(author or '').strip()
                text = str(text or '').strip()
                if author not in space['members']:
                    raise KeyError(f"«{author}» ليس عضوًا في مساحة «{space['name']}».")
                if not text:
                    raise ValueError('نص الملاحظة مطلوب.')
                note = {'author': author, 'text': text, 'at': self._now()}
                space['notes'].append(note)
                self._save()
                return dict(note)
        raise KeyError(f'لا توجد مساحة بهذا الرقم: {space_id}')

    def space_summary(self, space_id: int) -> dict[str, Any]:
        self._require('workspace')
        for space in self.data.get('spaces', []):
            if space['id'] == int(space_id):
                by_author: dict[str, int] = {}
                for note in space['notes']:
                    by_author[note['author']] = by_author.get(note['author'], 0) + 1
                return {'space': space['name'], 'members': space['members'],
                        'notes': len(space['notes']), 'by_author': by_author,
                        'latest': space['notes'][-1] if space['notes'] else None,
                        'note_ar': 'كل البيانات داخل lok_data — المزامنة بين الأجهزة تحتاج أداة خارجية.'}
        raise KeyError(f'لا توجد مساحة بهذا الرقم: {space_id}')
