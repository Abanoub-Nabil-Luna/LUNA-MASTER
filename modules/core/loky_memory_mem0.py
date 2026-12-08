# -*- coding: utf-8 -*-
"""طبقة ذاكرة أعلى مستوى (mem0 — Apache-2.0) كخيار اختياري فوق الذاكرة المتجهية.

القواعد:
- اختيار صريح: LOKY_MEMORY_BACKEND=mem0. بدون المتغير يبقى المحرك الافتراضي كما هو.
- لا شبكة افتراضيًا: mem0 يُبنى من ملف إعداد محلي (LOKY_MEM0_CONFIG_PATH) أو من
  إعداد محلي صارم عبر LOKY_MEM0_LLM_BASE_URL (Ollama محلي). أي مزود بعيد يقع فقط
  إذا كتب المستخدم إعداده بنفسه — ولا تنزيل أوزان تلقائي إطلاقًا.
- بيانات المستخدم تبقى في مخزن محلي واحد لا يغادر الجهاز.
"""
from __future__ import annotations

import json
import os
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

# مساعدات مشتركة (نفس أنماط SemanticMemory) من مصدر واحد
from loky_memory_graphiti import (  # noqa: E402
    KINDS,
    _hash8,
    _load_meta,
    _normtext,
    format_context,
    observe_pick,
)


class Mem0MemoryError(RuntimeError):
    """خطأ في طبقة الذاكرة الاختيارية mem0."""


def is_available() -> tuple[bool, str]:
    """هل حزمة mem0ai مثبتة؟ (بدون أي تحميل نماذج أو اتصال شبكة)"""
    try:
        import mem0  # noqa: F401
    except ImportError:
        return False, 'mem0ai غير مثبت (requirements-optional.txt).'
    return True, ''


def _default_store_dir() -> str:
    base = os.getenv('LOKY_MEM0_STORE_DIR', '').strip()
    if base:
        return base
    return os.path.join(os.path.expanduser('~'), '.veio', 'mem0_store')


def _local_config() -> dict:
    """إعداد محلي صارم: LLM ومضمّن محليان عبر Ollama، ومخزن متجهي محلي.

    يرفض البدء بدون مزود محلي صريح حتى لا يحدث أي نداء شبكة عن غير قصد.
    """
    cfg_path = os.getenv('LOKY_MEM0_CONFIG_PATH', '').strip()
    if cfg_path:
        with open(cfg_path, 'r', encoding='utf-8') as fh:
            cfg = json.load(fh)
        if not isinstance(cfg, dict):
            raise Mem0MemoryError('ملف إعداد mem0 يجب أن يكون JSON object.')
        return cfg
    base_url = os.getenv('LOKY_MEM0_LLM_BASE_URL', '').strip()
    if not base_url:
        raise Mem0MemoryError(
            'mem0 اختياري: يلزم LOKY_MEM0_CONFIG_PATH إلى إعداد محلي، أو '
            'LOKY_MEM0_LLM_BASE_URL لمزود LLM محلي (مثل Ollama). لا شبكة افتراضيًا.'
        )
    llm_model = os.getenv('LOKY_MEM0_LLM_MODEL', 'llama3.1').strip()
    embed_model = os.getenv('LOKY_MEM0_EMBED_MODEL', 'nomic-embed-text').strip()
    return {
        'llm': {'provider': 'ollama', 'config': {'model': llm_model, 'ollama_base_url': base_url}},
        'embedder': {'provider': 'ollama', 'config': {'model': embed_model, 'ollama_base_url': base_url}},
        'vector_store': {
            'provider': 'faiss',
            'config': {'path': os.path.join(_default_store_dir(), 'faiss_index')},
        },
        'history_store': {'path': os.path.join(_default_store_dir(), 'history.db')},
    }


class Mem0Memory:
    """واجهة بنفس شكل VectorMemoryIndex (add/search/close) فوق mem0."""

    def __init__(self, user_id: str = 'default'):
        ok, reason = is_available()
        if not ok:
            raise Mem0MemoryError(reason)
        self._user_id = str(user_id or 'default')
        self._client = None

    def _mem0(self):
        if self._client is None:
            try:
                from mem0 import Memory
            except ImportError as exc:
                raise Mem0MemoryError('mem0ai غير مثبت (requirements-optional.txt).') from exc
            cfg = _local_config()
            try:
                self._client = Memory.from_config(cfg)
            except Exception as exc:
                raise Mem0MemoryError(f'تعذر تهيئة mem0 بالإعداد المحلي: {type(exc).__name__}') from exc
        return self._client

    def add(self, texts: list[str], metas: list[dict] | None = None) -> int:
        texts = [str(t or '').strip() for t in (texts or [])]
        texts = [t for t in texts if t]
        if not texts:
            return 0
        client = self._mem0()
        added = 0
        for i, text in enumerate(texts):
            meta = metas[i] if metas and i < len(metas) and isinstance(metas[i], dict) else {}
            uid = str(meta.get('user_id') or self._user_id)
            try:
                client.add(text, user_id=uid, metadata=meta or None)
                added += 1
            except TypeError:
                client.add(text, user_id=uid)
                added += 1
        return added

    def search(self, query: str, k: int = 5, user_id: str = '') -> list[dict]:
        query = str(query or '').strip()
        if not query:
            return []
        client = self._mem0()
        uid = str(user_id or self._user_id)
        try:
            raw = client.search(query, user_id=uid, limit=max(1, int(k)))
        except TypeError:
            raw = client.search(query, user_id=uid)
        out = []
        for item in raw if isinstance(raw, list) else raw.get('results', []):
            if isinstance(item, dict):
                out.append({
                    'text': str(item.get('memory') or item.get('text') or ''),
                    'meta': {'user_id': uid, 'score': item.get('score')},
                    'distance': None,
                })
            else:
                out.append({'text': str(item), 'meta': {'user_id': uid}, 'distance': None})
        return out[:max(1, int(k))]

    def close(self) -> None:
        self._client = None


# ---- نفس الأنماط من SemanticMemory حرفيًا (اتساق سلوك المراقبة والسرّية بين المحركين)
_SECRET_RX = None  # يُستورد كسولًا من loky_memory_graphiti لتفادي التكرار


def _secrets_re():
    global _SECRET_RX
    if _SECRET_RX is None:
        import re
        _SECRET_RX = re.compile(
            r'(password|passwd|api[_ -]?key|secret|token|sk-[A-Za-z0-9]{8,}|gsk_[A-Za-z0-9]{8,}'
            r'|كلمة\s*(?:المرور|السر)|مفتاح\s*api|رقم\s*(?:البطاقة|الحساب))', re.I)
    return _SECRET_RX


class Mem0SemanticMemory:
    """عقد SemanticMemory كامل (add/search/observe/learn_from_correction/context_block/
    consolidate/forget/stats/close) فوق Mem0Memory — نفس عقد GraphitiMemory.

    الفهرس الجانبي (sidecar) يحفظ kind/project/source فقط؛ الحقائق نفسها في مخزن mem0.
    """

    def __init__(self, root: str | Path = '.', client: Any = None):
        ok, reason = is_available()
        if not ok and client is None:
            raise Mem0MemoryError(reason)
        self._root = Path(root)
        self._meta_path = self._root / 'lok_data' / 'mem0_memory_meta.json'
        self._meta_path.parent.mkdir(parents=True, exist_ok=True)
        self._meta: dict[str, dict[str, Any]] = _load_meta(self._meta_path)
        self._lock = threading.RLock()
        self._mem = client if client is not None else Mem0Memory()

    # ---- sidecar
    def _save_meta(self) -> None:
        with self._lock:
            tmp = self._meta_path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self._meta, ensure_ascii=False, indent=1), encoding='utf-8')
            tmp.replace(self._meta_path)

    def _record(self, key: str, text: str, kind: str, project: str, source: str) -> None:
        with self._lock:
            self._meta[key] = {
                'text': text, 'kind': kind, 'project': project, 'source': source,
                'created': datetime.now().isoformat(timespec='seconds'), 'deleted': False,
            }
            self._save_meta()

    # ---- العقد
    def add(self, text: str, kind: str = 'semantic', project: str = 'personal', source: str = 'user') -> dict[str, Any]:
        text = re.sub(r'\s+', ' ', str(text or '')).strip()
        if not text:
            return {'action': 'rejected', 'reason': 'فاضي'}
        if _secrets_re().search(text):
            return {'action': 'rejected', 'reason': 'فيه بيانات حساسة (مفتاح/باسورد) ومبتتخزنش'}
        if len(text) > 600:
            text = text[:600]
        if kind not in KINDS:
            kind = 'semantic'
        self._mem.add([text], metas=[{'user_id': f'luna-{project}', 'kind': kind, 'source': source}])
        key = _hash8(text)
        self._record(key, text, kind, project, source)
        item = {'id': key, 'text': text, 'kind': kind, 'project': project,
                'source': source, 'created': self._meta[key]['created'], 'updated': self._meta[key]['created']}
        return {'action': 'added', 'item': item}

    def search(self, query: str, limit: int = 5, kind: str | None = None, project: str | None = None) -> list[dict]:
        query = str(query or '').strip()
        if not query:
            return []
        limit = max(1, int(limit))
        raw = self._mem.search(query, k=max(limit * 3, limit + 5), user_id=f'luna-{project}' if project else '')
        out: list[dict] = []
        with self._lock:
            meta_snapshot = {k: dict(v) for k, v in self._meta.items()}
        for row in raw or []:
            fact = str(row.get('text', '') if isinstance(row, dict) else row)
            if not fact:
                continue
            key = _hash8(fact)
            entry = meta_snapshot.get(key)
            if entry is not None and entry.get('deleted'):
                continue
            item_kind = str(entry.get('kind')) if entry and entry.get('kind') else 'semantic'
            item_project = str(entry.get('project')) if entry and entry.get('project') else 'personal'
            if kind and item_kind != kind:
                continue
            if project and item_project != project:
                continue
            out.append({'id': key, 'text': fact, 'kind': item_kind, 'project': item_project,
                        'updated': str(entry.get('created', '')) if entry else '',
                        'meta': {'source': entry.get('source', '') if entry else ''},
                        'distance': row.get('distance') if isinstance(row, dict) else None})
            if len(out) >= limit:
                break
        return out

    def observe(self, text: str, source: str = 'chat') -> dict[str, Any] | None:
        picked = observe_pick(text)
        if picked is None:
            return None
        kind, t = picked
        return self.add(t, kind=kind, source=source)

    def learn_from_correction(self, wrong: str, right: str, project: str = 'personal') -> dict[str, Any]:
        return self.add(f'تصحيح من المستخدم: بدل "{str(wrong or "").strip()[:150]}" الصح "{str(right or "").strip()[:250]}"',
                        kind='procedural', project=project, source='correction')

    def context_block(self, query: str, limit: int = 4, project: str | None = None) -> str:
        return format_context(self.search(query, limit=limit, project=project))

    def consolidate(self) -> dict[str, int]:
        with self._lock:
            total = sum(1 for v in self._meta.values() if not v.get('deleted'))
        return {'merged': 0, 'total': total}

    def forget(self, keyword: str) -> int:
        kw = _normtext(keyword)
        if not kw:
            return 0
        victims: list[tuple[str, dict]] = []
        with self._lock:
            for k, v in self._meta.items():
                if not v.get('deleted') and kw in _normtext(v.get('text', '')):
                    victims.append((k, v))
        for k, _v in victims:
            # mem0: حذف حقيقي إن وُجدت الواجهة؛ وإلا يكفي الحجب من نتائجنا
            for method, kwargs in (('delete', {'memory_id': k}),):
                fn = getattr(self._mem, method, None)
                if callable(fn):
                    try:
                        fn(**kwargs)
                    except Exception:  # noqa: BLE001
                        pass
            with self._lock:
                self._meta[k]['deleted'] = True
                self._save_meta()
        return len(victims)

    def stats(self) -> dict[str, int]:
        with self._lock:
            live = [v for v in self._meta.values() if not v.get('deleted')]
        out = {k: 0 for k in KINDS}
        for v in live:
            out[v.get('kind', 'semantic')] = out.get(v.get('kind', 'semantic'), 0) + 1
        out['total'] = len(live)
        return out

    def close(self) -> None:
        try:
            self._mem.close()
        except Exception:  # noqa: BLE001
            pass
