"""Local honest cores for the last six device-bound features (group 11: 085, 087, 091, 103, 105, 124).

These were the final specification-only features. Each one gets a real local
protocol core that consumes data the user's own laptop provides (microphone
envelope or transcript, on-screen error text, peripheral plug events, distance
readings, gesture tokens) and applies deterministic logic with no network, no
models and no arbitrary code execution. Plans that would need live hardware are
plan_only and say so honestly in Arabic.

Catalog feature: LOKY-085.
Catalog feature: LOKY-087.
Catalog feature: LOKY-091.
Catalog feature: LOKY-103.
Catalog feature: LOKY-105.
Catalog feature: LOKY-124.

Core designs:
  085 full voice-command mode: energy-envelope VAD segmentation + wake-word gate
      + explicit command grammar (no ASR model; accepts a transcript from any
      local speech layer and plans the action deterministically).
  087 error understanding from screen content: signature parser over screen text
      (Python tracebacks, Windows status codes, common OS messages) mapped to an
      Arabic cause + fix checklist; accepts text captured on the laptop.
  091 peripheral device manager: registry + explicit connection state machine +
      capability negotiation with granted/denied reasons (plug events come from
      the host machine).
  103 advanced spatial perception: occupancy grid over a room model, range-scan
      ray marking, line-of-walk path clearance and nearest free direction.
  105 natural gesture + voice interaction: timed fusion of gesture tokens and
      speech tokens into one intent with combined confidence and honest misses.
  124 electronics & circuits lab: exact deterministic calculators (Ohm's law,
      series/parallel resistance, LED series resistor, voltage divider, 555
      astable timer) with unit validation and Arabic errors.
"""
from __future__ import annotations

import json
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FEATURES = [
    (85, 'وضع القيادة الصوتية الكامل', 'voice_command'),
    (87, 'فهم الأخطاء من الصور', 'screen_error_reader'),
    (91, 'مدير الأجهزة الطرفية', 'peripheral_manager'),
    (103, 'الإدراك المكاني المتقدم', 'spatial_perception'),
    (105, 'التفاعل الطبيعي بالإشارات والصوت', 'gesture_voice_fusion'),
    (124, 'مختبر الإلكترونيات والدوائر', 'electronics_lab'),
]

_PERIPHERAL_KINDS = ('camera', 'microphone', 'headset', 'printer', 'gamepad', 'serial', 'storage')
_PERIPHERAL_CAPS = ('capture_audio', 'capture_video', 'print', 'haptics', 'mount', 'raw_serial')
_PERIPHERAL_STATES = ('disconnected', 'connecting', 'connected', 'error')
_GESTURE_MEANINGS = {
    'point_left': 'target_left',
    'point_right': 'target_right',
    'point_center': 'target_center',
    'open_palm': 'stop_or_show',
    'thumbs_up': 'confirm',
    'thumbs_down': 'cancel',
}
_VOICE_ACTIONS = {
    'افتح': 'open',
    'اقفل': 'close',
    'شغّل': 'start',
    'أوقف': 'stop',
    'ابحث': 'search',
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GroupElevenServices:
    """المجموعة الحادية عشرة: نوى محلية صادقة للميزات الست الأخيرة المرتبطة بالجهاز."""

    GROUP_KEY = 'group11'

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.data_dir = self.root / 'lok_data' / 'group11'
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data = {}
        self._load_defaults()
        self._save()
        self._peripherals: dict[str, dict[str, Any]] = {}
        self._peripheral_seq = 0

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
            raise RuntimeError('الميزة أو المجموعة الحادية عشرة متوقفة. فعّلها من مركز المهارات.')

    # ------------------------------------------ 85 full voice-command mode
    def configure_voice_mode(self, wake_word: str, energy_threshold: float = 0.35,
                             min_segment: int = 3) -> dict[str, Any]:
        self._require('voice_command')
        wake_word = str(wake_word or '').strip()
        if not wake_word:
            raise ValueError('كلمة الاستيقاظ مطلوبة لوضع القيادة الصوتية.')
        if not 0.0 < float(energy_threshold) < 1.0:
            raise ValueError('عتبة الطاقة يجب أن تكون بين 0 و1.')
        config = {
            'wake_word': wake_word,
            'energy_threshold': float(energy_threshold),
            'min_segment': max(1, int(min_segment)),
            'configured_at': _now(),
        }
        self.data['voice_mode'] = config
        self._save()
        return dict(config)

    def feed_audio_envelope(self, samples: list[float]) -> dict[str, Any]:
        """تقطيع مظروف الطاقة القادم من المايك إلى مقاطع كلام (VAD حتمي)."""
        self._require('voice_command')
        config = self.data.get('voice_mode')
        if not config:
            raise ValueError('اضبط وضع القيادة الصوتية أولًا (كلمة الاستيقاظ والعتبة).')
        values = [float(s) for s in (samples or [])]
        if len(values) < 4:
            raise ValueError('مرّر أربعة قياسات طاقة على الأقل من المايك.')
        threshold = float(config['energy_threshold'])
        segments = []
        start = None
        for index, value in enumerate(values):
            if value >= threshold and start is None:
                start = index
            elif value < threshold and start is not None:
                if index - start >= int(config['min_segment']):
                    segments.append({
                        'start': start,
                        'end': index - 1,
                        'peak': round(max(values[start:index]), 4),
                    })
                start = None
        if start is not None and len(values) - start >= int(config['min_segment']):
            segments.append({
                'start': start,
                'end': len(values) - 1,
                'peak': round(max(values[start:]), 4),
            })
        return {
            'frames': len(values),
            'threshold': threshold,
            'segments': segments,
            'speech_detected': bool(segments),
        }

    def match_voice_command(self, transcript: str) -> dict[str, Any]:
        """مطابقة نص التحويل الصوتي على قواعد الأمر المعلنة (خطة تنفيذ فقط)."""
        self._require('voice_command')
        config = self.data.get('voice_mode')
        if not config:
            raise ValueError('اضبط وضع القيادة الصوتية أولًا.')
        text = str(transcript or '').strip()
        if not text:
            raise ValueError('نص التحويل الصوتي مطلوب.')
        wake = str(config['wake_word'])
        if wake not in text:
            return {'accepted': False, 'reason': f'كلمة الاستيقاظ «{wake}» غير موجودة في النص.'}
        after_wake = text.split(wake, 1)[1].strip()
        verb = next((v for v in _VOICE_ACTIONS if after_wake.startswith(v)), None)
        if verb is None:
            return {'accepted': False,
                    'reason': 'الفعل غير معروف. الأفعال المتاحة: ' + '، '.join(sorted(_VOICE_ACTIONS))}
        target = after_wake[len(verb):].strip()
        if not target:
            return {'accepted': False, 'reason': 'الهدف مطلوب بعد الفعل.'}
        plan = {
            'intent': _VOICE_ACTIONS[verb],
            'verb': verb,
            'target': target,
            'mode': 'plan_only',
            'note_ar': 'خطة تنفيذ صادقة: التشغيل الفعلي يحتاج طبقة تنفيذ محلية على جهازك.',
            'at': _now(),
        }
        history = self.data.setdefault('voice_history', [])
        history.append(plan)
        if len(history) > 50:
            del history[:-50]
        self._save()
        return {'accepted': True, **plan}

    def voice_mode_report(self) -> dict[str, Any]:
        self._require('voice_command')
        config = dict(self.data.get('voice_mode') or {})
        return {'config': config, 'recent_commands': list(self.data.get('voice_history', [])[-10:])}

    # ------------------------------------ 87 error understanding from screen
    _PY_TRACEBACK = re.compile(
        r'Traceback \(most recent call last\):.*?(\w+(?:Error|Exception))\s*:\s*(.+)',
        re.S)
    _WIN_CODE = re.compile(r'0x[0-9A-Fa-f]{8}')
    _COMMON = (
        ('Access is denied', 'رفض وصول: الأذونات غير كافية', ['شغّل الأداة بصلاحيات أعلى بعد موافقتك.', 'تحقق من مالك الملف/المجلد.']),
        ('Connection refused', 'الاتصال مرفوض: الخدمة الهدف لا تستمع', ['تأكد أن الخدمة المحلية تعمل.', 'تحقق من المنفذ في الإعدادات.']),
        ('timeout', 'انتهاء مهلة: الاستجابة تأخرت', ['أعد المحاولة بعد استقرار الشبكة/الجهاز.', 'ارفع مدة المهلة إن كانت العملية ثقيلة.']),
        ('No module named', 'وحدة بايثون ناقصة', ['ثبّت الحزمة الناقصة من ملف المتطلبات.', 'تحقق من بيئة التشغيل الصحيحة.']),
    )

    def analyze_screen_text(self, text: str) -> dict[str, Any]:
        """فهم خطأ من نص مأخوذ من شاشة جهازك (لقطة نصية) وتحويله لسبب وخطوات إصلاح."""
        self._require('screen_error_reader')
        text = str(text or '').strip()
        if not text:
            raise ValueError('مرّر نص الشاشة الملتقط أولًا (من النسخ أو قارئ شاشة محلي).')
        findings: list[dict[str, Any]] = []
        match = self._PY_TRACEBACK.search(text)
        if match:
            findings.append({
                'kind': 'python_traceback',
                'exception': match.group(1),
                'detail': match.group(2).strip()[:200],
                'cause_ar': f'استثناء بايثون من نوع {match.group(1)}',
                'fix_ar': ['اقرأ آخر سطر في التتبع — فيه نوع الخطأ ورسالته.',
                           'رجع لأول إطار في التتبع — فيه الملف والسطر الذي بدأ منه.'],
            })
        code = self._WIN_CODE.search(text)
        if code:
            findings.append({
                'kind': 'windows_status_code',
                'code': code.group(0),
                'cause_ar': f'رمز حالة نظام: {code.group(0)}',
                'fix_ar': ['ابحث عن الرمز في سجل أحداث النظام المحلي.', 'سجّل الرمز في تقرير لونا لمتابعته.'],
            })
        for needle, cause, fixes in self._COMMON:
            if needle.lower() in text.lower():
                findings.append({
                    'kind': 'common_message',
                    'signature': needle,
                    'cause_ar': cause,
                    'fix_ar': fixes,
                })
        if not findings:
            findings.append({
                'kind': 'unrecognized',
                'cause_ar': 'لم يُتعرّف على نمط معروف في النص.',
                'fix_ar': ['انسخ سطر الخطأ الأخير فقط وأعد المحاولة.', 'أضف النمط إلى قاعدة لونا ليتعرف عليه لاحقًا.'],
            })
        errors = self.data.setdefault('screen_errors', [])
        error_id = f'E{len(errors) + 1:04d}'
        record = {'id': error_id, 'at': _now(), 'findings': findings, 'notes': []}
        errors.append(record)
        if len(errors) > 100:
            del errors[:-100]
        self._save()
        return record

    def attach_fix_note(self, error_id: str, note: str) -> dict[str, Any]:
        self._require('screen_error_reader')
        note = str(note or '').strip()
        if not note:
            raise ValueError('الملاحظة مطلوبة.')
        for record in self.data.get('screen_errors', []):
            if record['id'] == str(error_id):
                record['notes'].append(note)
                self._save()
                return dict(record)
        raise KeyError(f'لا يوجد خطأ مسجّل بهذا المعرف: {error_id}')

    def screen_error_report(self) -> dict[str, Any]:
        self._require('screen_error_reader')
        errors = self.data.get('screen_errors', [])
        kinds: dict[str, int] = {}
        for record in errors:
            for finding in record['findings']:
                kinds[finding['kind']] = kinds.get(finding['kind'], 0) + 1
        return {'total': len(errors), 'by_kind': kinds, 'recent': errors[-5:]}

    # --------------------------------------- 91 peripheral device manager
    def register_peripheral(self, name: str, kind: str, capabilities: list[str]) -> dict[str, Any]:
        self._require('peripheral_manager')
        name = str(name or '').strip()
        kind = str(kind or '').strip().lower()
        if not name:
            raise ValueError('اسم الجهاز الطرفي مطلوب.')
        if kind not in _PERIPHERAL_KINDS:
            raise ValueError(f'نوع جهاز غير معروف: {kind}. المعروف: {sorted(_PERIPHERAL_KINDS)}')
        caps = [str(c) for c in (capabilities or [])]
        unknown = [c for c in caps if c not in _PERIPHERAL_CAPS]
        if unknown:
            raise ValueError(f'قدرات غير معروفة: {unknown}. المعروف: {sorted(_PERIPHERAL_CAPS)}')
        self._peripheral_seq += 1
        device = {
            'id': f'P{self._peripheral_seq:03d}',
            'name': name,
            'kind': kind,
            'capabilities': caps,
            'state': 'disconnected',
            'profile': None,
            'events': [f'{_now()}: تم التسجيل'],
        }
        self._peripherals[device['id']] = device
        return dict(device)

    def _device(self, device_id: str) -> dict[str, Any]:
        device = self._peripherals.get(str(device_id))
        if device is None:
            raise KeyError(f'لا يوجد جهاز طرفي بهذا المعرف: {device_id}')
        return device

    def connect_peripheral(self, device_id: str) -> dict[str, Any]:
        self._require('peripheral_manager')
        device = self._device(device_id)
        if device['state'] == 'connected':
            device['events'].append(f'{_now()}: محاولة اتصال وهو متصل بالفعل (رفض)')
            raise RuntimeError(f"الجهاز {device_id} متصل بالفعل.")
        device['state'] = 'connected'
        device['events'].append(f'{_now()}: تم الاتصال')
        return dict(device)

    def disconnect_peripheral(self, device_id: str) -> dict[str, Any]:
        self._require('peripheral_manager')
        device = self._device(device_id)
        device['state'] = 'disconnected'
        device['events'].append(f'{_now()}: تم الفصل')
        return dict(device)

    def negotiate_profile(self, device_id: str, requested: dict[str, Any]) -> dict[str, Any]:
        self._require('peripheral_manager')
        device = self._device(device_id)
        if device['state'] != 'connected':
            raise RuntimeError(f'لا تفاوض على ملف تعريف قبل الاتصال: {device_id}')
        wants = [str(c) for c in (requested.get('capabilities') or [])]
        missing = [c for c in wants if c not in device['capabilities']]
        granted = {
            'device': device_id,
            'granted': [c for c in wants if c in device['capabilities']],
            'denied': missing,
            'profile': requested.get('profile'),
        }
        device['profile'] = granted['profile'] if not missing else device['profile']
        device['events'].append(f"{_now()}: تفاوض — منح {granted['granted']} رفض {granted['denied']}")
        return granted

    def peripheral_report(self) -> dict[str, Any]:
        self._require('peripheral_manager')
        devices = [dict(d) for d in self._peripherals.values()]
        return {
            'total': len(devices),
            'connected': sum(1 for d in devices if d['state'] == 'connected'),
            'devices': devices,
        }

    # ------------------------------------ 103 advanced spatial perception
    def define_room(self, width_m: float, depth_m: float, cell_m: float = 0.25) -> dict[str, Any]:
        self._require('spatial_perception')
        for label, value in (('العرض', width_m), ('العمق', depth_m)):
            if not 1.0 <= float(value) <= 50.0:
                raise ValueError(f'{label} الغرفة يجب أن يكون بين 1 و50 مترًا.')
        if not 0.05 <= float(cell_m) <= 1.0:
            raise ValueError('حجم الخلية يجب أن يكون بين 0.05 و1 متر.')
        grid = {
            'width_m': float(width_m),
            'depth_m': float(depth_m),
            'cell_m': float(cell_m),
            'cols': int(math.ceil(float(width_m) / float(cell_m))),
            'rows': int(math.ceil(float(depth_m) / float(cell_m))),
        }
        grid['occupied_cells'] = 0
        self.data['room'] = grid
        self.data['obstacles'] = []
        self._save()
        return dict(grid)

    def ingest_range_scan(self, readings: list[dict[str, float]]) -> dict[str, Any]:
        """تحويل قراءات مسافة (زاوية بالدرجات + مسافة بالأمتار) إلى خلايا مشغولة."""
        self._require('spatial_perception')
        room = self.data.get('room')
        if not room:
            raise ValueError('عرّف الغرفة أولًا قبل إدخال قراءات المسافة.')
        clean = [r for r in (readings or []) if isinstance(r, dict)]
        if len(clean) < 2:
            raise ValueError('مرّر قِراءتين على الأقل (زاوية + مسافة) من حسّاس جهازك.')
        cell = float(room['cell_m'])
        origin_x = float(room['width_m']) / 2.0
        marks: list[dict[str, float]] = []
        for reading in clean:
            angle_deg = float(reading.get('angle_deg', 0.0))
            distance_m = float(reading.get('distance_m', 0.0))
            if distance_m <= 0:
                raise ValueError('المسافة يجب أن تكون أكبر من صفر.')
            distance_m = min(distance_m, float(room['width_m']))
            radians = math.radians(angle_deg)
            x = origin_x + distance_m * math.sin(radians)
            y = distance_m * math.cos(radians)
            if 0 <= x <= float(room['width_m']) and 0 <= y <= float(room['depth_m']):
                marks.append({'x': round(x, 3), 'y': round(y, 3),
                              'cell': (int(x / cell), int(y / cell))})
        obstacles = self.data.setdefault('obstacles', [])
        known = {(o['cell'][0], o['cell'][1]) for o in obstacles}
        added = 0
        for mark in marks:
            if mark['cell'] not in known:
                obstacles.append({'x': mark['x'], 'y': mark['y'], 'cell': list(mark['cell'])})
                known.add(mark['cell'])
                added += 1
        room['occupied_cells'] = len(obstacles)
        self._save()
        return {'readings': len(clean), 'new_cells': added, 'occupied_cells': len(obstacles),
                'marks': marks}

    def path_clear(self, target_x: float, target_y: float) -> dict[str, Any]:
        """مسار مستقيم من نقطة الأصل إلى الهدف: هل الطريق خالٍ؟"""
        self._require('spatial_perception')
        room = self.data.get('room')
        if not room:
            raise ValueError('عرّف الغرفة أولًا.')
        tx, ty = float(target_x), float(target_y)
        if not (0 <= tx <= float(room['width_m']) and 0 <= ty <= float(room['depth_m'])):
            raise ValueError('الهدف خارج حدود الغرفة.')
        cell = float(room['cell_m'])
        steps = max(8, int(math.hypot(tx, ty) / cell) * 2)
        blocked_at = None
        for step in range(1, steps + 1):
            ratio = step / steps
            x, y = tx * ratio, ty * ratio
            probe = (int(x / cell), int(y / cell))
            for obstacle in self.data.get('obstacles', []):
                if tuple(obstacle['cell']) == probe:
                    blocked_at = {'x': round(x, 3), 'y': round(y, 3), 'cell': list(probe)}
                    break
            if blocked_at:
                break
        return {'target': {'x': tx, 'y': ty}, 'clear': blocked_at is None,
                'blocked_at': blocked_at, 'checked_points': steps}

    def nearest_free_direction(self) -> dict[str, Any]:
        self._require('spatial_perception')
        room = self.data.get('room')
        if not room:
            raise ValueError('عرّف الغرفة أولًا.')
        occupied = {(o['cell'][0], o['cell'][1]) for o in self.data.get('obstacles', [])}
        cell = float(room['cell_m'])
        best = None
        for angle_deg in range(0, 360, 15):
            radians = math.radians(angle_deg)
            reach = 0.0
            for distance in [cell * i for i in range(1, 25)]:
                x = float(room['width_m']) / 2.0 + distance * math.sin(radians)
                y = distance * math.cos(radians)
                if not (0 <= x <= float(room['width_m']) and 0 <= y <= float(room['depth_m'])):
                    break
                if (int(x / cell), int(y / cell)) in occupied:
                    break
                reach = distance
            if best is None or reach > best['reach_m']:
                best = {'angle_deg': angle_deg, 'reach_m': round(reach, 3)}
        return {'best_direction': best, 'occupied_cells': len(occupied)}

    # ------------------------------ 105 natural gesture + voice interaction
    def register_gesture_token(self, token: str) -> dict[str, Any]:
        self._require('gesture_voice_fusion')
        token = str(token or '').strip().lower()
        if token not in _GESTURE_MEANINGS:
            raise ValueError(f'إشارة غير معروفة: {token}. المعروفة: {sorted(_GESTURE_MEANINGS)}')
        return {'token': token, 'meaning': _GESTURE_MEANINGS[token]}

    def fuse(self, gesture_token: str, gesture_ts: float, transcript: str,
             voice_ts: float, window_s: float = 1.5) -> dict[str, Any]:
        """دمج إشارة (من كاميرا جهازك) مع كلام (من مايك جهازك) داخل نافذة زمنية."""
        self._require('gesture_voice_fusion')
        token = str(gesture_token or '').strip().lower()
        if token not in _GESTURE_MEANINGS:
            raise ValueError(f'إشارة غير معروفة: {token}')
        text = str(transcript or '').strip()
        if not text:
            raise ValueError('نص الكلام مطلوب للدمج.')
        gap = abs(float(voice_ts) - float(gesture_ts))
        if gap > float(window_s):
            result = {'fused': False,
                      'reason_ar': f'الفجوة الزمنية {gap:.2f}ث أوسع من نافذة الدمج {float(window_s):.2f}ث.'}
        else:
            meaning = _GESTURE_MEANINGS[token]
            wants_pointing = any(word in text for word in ('ده', 'دا', 'هذا', 'هذه', 'افتح', 'شغّل'))
            fused = meaning.startswith('target_') and wants_pointing
            result = {
                'fused': fused,
                'gesture_meaning': meaning,
                'gap_s': round(gap, 3),
                'intent': (f"{meaning}:{text}" if fused else None),
                'confidence': round(min(0.95, (1.0 - gap / float(window_s)) * 0.6 + 0.3), 3) if fused else None,
                'reason_ar': ('إشارة اتجاه + كلام إشارة = نية موحّدة.' if fused
                              else 'الإشارة والكلام لا يشتركان في نية واضحة.'),
            }
        history = self.data.setdefault('fusion_history', [])
        history.append({'at': _now(), **result})
        if len(history) > 50:
            del history[:-50]
        self._save()
        return result

    def fusion_history(self) -> list[dict[str, Any]]:
        self._require('gesture_voice_fusion')
        return list(self.data.get('fusion_history', []))

    # ------------------------------------- 124 electronics & circuits lab
    def ohms_law(self, v: float | None = None, i: float | None = None,
                 r: float | None = None) -> dict[str, Any]:
        self._require('electronics_lab')
        given = [x for x in (v, i, r) if x is not None]
        if len(given) != 2:
            raise ValueError('مرّر قيمتين معلومتين بالضبط (جهد V أو تيار A أو مقاومة Ω).')
        v = None if v is None else float(v)
        i = None if i is None else float(i)
        r = None if r is None else float(r)
        if v is not None and v < 0 or i is not None and i < 0 or r is not None and r < 0:
            raise ValueError('القيم الكهربية لا تقبل السالب.')
        if v is None:
            v = i * r
        elif i is None:
            if r == 0:
                raise ValueError('المقاومة صفر: لا يمكن حساب التيار (قسمة على صفر).')
            i = v / r
        else:
            r = v / i if i != 0 else None
            if r is None:
                raise ValueError('التيار صفر: لا يمكن حساب المقاومة (قسمة على صفر).')
        return {'v_volt': round(v, 6), 'i_amp': round(i, 6), 'r_ohm': round(r, 6)}

    def series_resistance(self, values: list[float]) -> dict[str, Any]:
        self._require('electronics_lab')
        clean = [float(x) for x in (values or [])]
        if len(clean) < 2:
            raise ValueError('مرّر مقاومتين على الأقل للسلسلة.')
        if any(x < 0 for x in clean):
            raise ValueError('المقاومات لا تقبل السالب.')
        return {'topology': 'series', 'count': len(clean), 'r_ohm': round(sum(clean), 6)}

    def parallel_resistance(self, values: list[float]) -> dict[str, Any]:
        self._require('electronics_lab')
        clean = [float(x) for x in (values or [])]
        if len(clean) < 2:
            raise ValueError('مرّر مقاومتين على الأقل للتوازي.')
        if any(x < 0 for x in clean):
            raise ValueError('المقاومات لا تقبل السالب.')
        if 0.0 in clean:
            raise ValueError('مقاومة صفر في التوازي = دارة قصر.')
        total = sum(1.0 / x for x in clean)
        return {'topology': 'parallel', 'count': len(clean), 'r_ohm': round(1.0 / total, 6)}

    def led_resistor(self, v_source: float, v_forward: float, current_ma: float) -> dict[str, Any]:
        self._require('electronics_lab')
        vs, vf = float(v_source), float(v_forward)
        amps = float(current_ma) / 1000.0
        if vs <= 0 or vf <= 0:
            raise ValueError('الجهود يجب أن تكون موجبة.')
        if vf >= vs:
            raise ValueError(f'جهد الليد {vf}V يجب أن يكون أقل من جهد المصدر {vs}V.')
        if not 0.1 <= float(current_ma) <= 100.0:
            raise ValueError('تيار الليد يجب أن يكون بين 0.1 و100 مللي أمبير.')
        r = (vs - vf) / amps
        power = (vs - vf) * amps
        return {'r_ohm': round(r, 2), 'power_watt': round(power, 6),
                'note_ar': 'اختر مقاومة تجارية بقيمة أعلى مباشرة من المحسوبة.'}

    def voltage_divider(self, v_in: float, r1: float, r2: float) -> dict[str, Any]:
        self._require('electronics_lab')
        vin, r1f, r2f = float(v_in), float(r1), float(r2)
        if vin <= 0:
            raise ValueError('جهد الدخل يجب أن يكون موجبًا.')
        if r1f <= 0 or r2f <= 0:
            raise ValueError('المقاومتان يجب أن تكونا أكبر من صفر.')
        vout = vin * r2f / (r1f + r2f)
        return {'v_in': vin, 'v_out': round(vout, 6), 'ratio': round(r2f / (r1f + r2f), 6)}

    def timer_555(self, r1_ohm: float, r2_ohm: float, c_uf: float) -> dict[str, Any]:
        self._require('electronics_lab')
        r1, r2, c = float(r1_ohm), float(r2_ohm), float(c_uf)
        if r1 <= 0 or r2 <= 0:
            raise ValueError('المقاومتان يجب أن تكونا أكبر من صفر.')
        if not 0.0001 <= c <= 10000.0:
            raise ValueError('المكثف يجب أن يكون بين 0.0001 و10000 ميكروفاراد.')
        farads = c * 1e-6
        frequency = 1.44 / ((r1 + 2.0 * r2) * farads)
        duty = (r1 + r2) / (r1 + 2.0 * r2)
        return {'frequency_hz': round(frequency, 4), 'duty_cycle': round(duty, 4),
                'high_s': round(0.693 * (r1 + r2) * farads, 9),
                'low_s': round(0.693 * r2 * farads, 9)}

    def lab_report(self) -> dict[str, Any]:
        self._require('electronics_lab')
        return {'calculators': ['ohms_law', 'series', 'parallel', 'led_resistor',
                                'voltage_divider', 'timer_555'],
                'mode': 'محلي حتمي بالكامل — بلا شبكة وبلا محاكاة خارجية.',
                'at': _now()}
