"""مكتبة الأتمتة — حفظ خطوات جلسات التحكم الآمنة كأتمتات قابلة لإعادة التشغيل باسم.

الأتمتة = قائمة أفعال «آمنة» فقط (نفس تصنيف `loky_control_sessions.classify_action`)
محفوظة في JSON داخل مجلد مستخدم واحد. لا يُحفظ أي أمر كتابة أو كيبورد أو shell أبدًا.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from loky_control_sessions import build_replay_plan, describe_action

MAX_NAME_LEN = 60
_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def normalize_name(name: str) -> str:
    """اسم آمن للملف (يدعم العربية) — يرفض الأسماء الفارغة أو مسارات التخفي."""
    cleaned = _INVALID_CHARS.sub(' ', str(name or '')).strip()
    cleaned = re.sub(r'\s+', ' ', cleaned)
    cleaned = cleaned.strip(' .')
    if not cleaned:
        raise ValueError('اسم الأتمتة مطلوب.')
    return cleaned[:MAX_NAME_LEN].strip()


def _automation_path(store_dir: str | Path, name: str) -> Path:
    return Path(store_dir) / (normalize_name(name) + '.json')


def save_automation(store_dir: str | Path, name: str, entries: list,
                    source: str = '') -> dict:
    """يستخرج الخطوات الآمنة من سجل جلسة ويحفظها كأتمتة مسمّاة.

    يرفض الأتمتة إن لم توجد خطوات آمنة، ولا يستبدل أتمتة موجودة (لا حذف صامت).
    """
    plan = build_replay_plan(entries)
    if not plan['actions']:
        raise ValueError('مفيش خطوات آمنة قابلة للحفظ في هذه الجلسة.')
    path = _automation_path(store_dir, name)
    if path.exists():
        raise FileExistsError(f"أتمتة باسم «{normalize_name(name)}» موجودة بالفعل — احذفها أولًا أو اختر اسمًا آخر.")
    automation = {
        'name': normalize_name(name),
        'created_at': datetime.now(timezone.utc).isoformat(),
        'source': str(source or ''),
        'count': len(plan['actions']),
        'skipped_sensitive': plan['skipped'],
        'actions': plan['actions'],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(automation, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return automation


def list_automations(store_dir: str | Path) -> list[dict]:
    """كل الأتمتات المحفوظة، الأحدث تعديلًا أولًا."""
    root = Path(store_dir)
    if not root.is_dir():
        return []
    items: list[dict] = []
    for path in sorted(root.glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or not isinstance(data.get('actions'), list):
            continue
        items.append({'name': str(data.get('name', path.stem)),
                      'count': int(data.get('count', len(data['actions']))),
                      'created_at': str(data.get('created_at', '')),
                      'path': str(path)})
    return items


def load_automation(store_dir: str | Path, name: str) -> dict | None:
    """أتمتة واحدة بالاسم، أو None إن لم توجد."""
    path = _automation_path(store_dir, name)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get('actions'), list) else None


def delete_automation(store_dir: str | Path, name: str) -> bool:
    """حذف أتمتة بالاسم — True فقط لو حُذفت فعلًا."""
    path = _automation_path(store_dir, name)
    try:
        path.unlink()
        return True
    except OSError:
        return False


def describe_automation(automation: dict) -> str:
    """ملخص عربي للأتمتة: الاسم، عدد الخطوات، وأول 5 خطوات."""
    actions = automation.get('actions', [])
    lines = [f"الأتمتة «{automation.get('name', '؟')}» — {len(actions)} خطوة آمنة"]
    lines += [f"  {i}. {describe_action(act)}" for i, act in enumerate(actions[:5], 1)]
    if len(actions) > 5:
        lines.append(f'  … و{len(actions) - 5} خطوة أخرى')
    skipped = automation.get('skipped_sensitive')
    if skipped:
        lines.append(f"({skipped} خطوة حساسة من الجلسة الأصلية اتحذفت نهائيًا — مش هتتنفذ أبدًا)")
    return '\n'.join(lines)
