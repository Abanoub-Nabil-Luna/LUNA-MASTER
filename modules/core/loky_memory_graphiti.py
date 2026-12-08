# -*- coding: utf-8 -*-
"""الذاكرة الزمنية (Graphiti — getzep/graphiti، Apache-2.0) كخيار اختياري فوق الذاكرة المحلية.

Graphiti = knowledge graph زمني (bi-temporal): التعارض يُحلّ بـ«الحقيقة اتغيّرت في وقت كذا»
لا بالحذف — نقطة القوة اللي الذاكرة المتجهية العادية بتفتقدها في المحادثات الطويلة.

القواعد (نفس نمط mem0 الاختياري):
- اختيار صريح: LOKY_MEMORY_BACKEND=graphiti. بدون المتغير يبقى المحرك الافتراضي (SemanticMemory) كما هو.
- لا شبكة افتراضيًا: يلزم إعداد صريح كامل عبر LOKY_GRAPHITI_* — قاعدة graph محلية (Neo4j/FalkorDB)
  ومزود LLM صريح (مثل Ollama محلي). أي مزود بعيد يقع فقط إذا كتب المستخدم إعداده بنفسه،
  ولا تنزيل أوزان تلقائي إطلاقًا.
- الأسرار مرفوضة قبل أي تخزين (نفس قاعدة SemanticMemory).
- واجهة مطابقة لعقد SemanticMemory المستهلك في التطبيق:
  add / search / observe / learn_from_correction / context_block / consolidate / forget / stats / close.
- الفهرس الجانبي (sidecar) في lok_data/graphiti_memory_meta.json يحفظ فقط بياناتنا (kind/project/
  source/text/soft-delete) — الحقائق نفسها تعيش في الـgraph.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import uuid as _uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

KINDS = ('short', 'semantic', 'episodic', 'procedural', 'user', 'project')

# نفس أنماط SemanticMemory حرفيًا (اتساق سلوك المراقبة والسرّية بين المحركين)
_SECRET = re.compile(r'(password|passwd|api[_ -]?key|secret|token|sk-[A-Za-z0-9]{8,}|gsk_[A-Za-z0-9]{8,}|كلمة\s*(?:المرور|السر)|مفتاح\s*api|رقم\s*(?:البطاقة|الحساب))', re.I)
_SLOTS: list[tuple[str, re.Pattern]] = [
    ('name', re.compile(r'(?:اسمي|اسم المستخدم|my name is)\s+([^\s.,،]+(?:\s+[^\s.,،]+)?)', re.I)),
    ('job', re.compile(r'(?:بشتغل|شغلي|وظيفتي|أعمل|اعمل|i work as|my job is)\s+(.+?)(?:[.,،]|$)', re.I)),
    ('city', re.compile(r'(?:ساكن في|بسكن في|أسكن في|اسكن في|من مدينة|i live in)\s+(.+?)(?:[.,،]|$)', re.I)),
    ('study', re.compile(r'(?:بدرس|بذاكر|دراستي|i study)\s+(.+?)(?:[.,،]|$)', re.I)),
    ('age', re.compile(r'(?:عندي|عمري)\s+(\d{1,3})\s*(?:سنة|سنه|عام)', re.I)),
]
_OBSERVE_EXPLICIT = re.compile(r'^(?:احفظ|افتكر|فاتكر|فاتكري|خلّي بالك من|خلي بالك من|تذكّر|تذكر)\b')
_TASHKEEL = re.compile(r'[\u064B-\u0652\u0640]')


class GraphitiMemoryError(RuntimeError):
    """خطأ في طبقة الذاكرة الزمنية الاختيارية Graphiti."""


def is_available() -> tuple[bool, str]:
    """هل حزمة graphiti-core مثبتة؟ (بدون أي اتصال أو تحميل)"""
    try:
        import graphiti_core  # noqa: F401
    except ImportError:
        return False, 'graphiti-core غير مثبت (requirements-optional.txt).'
    return True, ''


def required_config_keys() -> list[str]:
    return ['LOKY_GRAPHITI_URI', 'LOKY_GRAPHITI_USER', 'LOKY_GRAPHITI_PASSWORD', 'LOKY_GRAPHITI_LLM_BASE_URL']


def read_config(env: dict[str, str] | None = None) -> dict[str, str]:
    """يقرأ الإعداد الصريح ويرفض البدء ناقصًا — fail-closed بدون أي قيم افتراضية شبكية."""
    src = dict(os.environ if env is None else env)
    missing = [k for k in required_config_keys() if not str(src.get(k, '')).strip()]
    if missing:
        raise GraphitiMemoryError(
            'Graphiti اختياري: إعداد صريح مطلوب، ناقص: ' + ', '.join(missing) +
            '. قاعدة graph محلية (Neo4j/FalkorDB) + مزود LLM صريح (مثل Ollama). لا شبكة افتراضيًا.'
        )
    timeout_raw = str(src.get('LOKY_GRAPHITI_TIMEOUT', '45')).strip()
    try:
        timeout = max(5, min(300, int(timeout_raw)))
    except ValueError:
        timeout = 45
    try:
        embed_dim = int(str(src.get('LOKY_GRAPHITI_EMBED_DIM', '768')).strip() or '768')
    except ValueError:
        embed_dim = 768
    return {
        'uri': str(src.get('LOKY_GRAPHITI_URI', '')).strip(),
        'user': str(src.get('LOKY_GRAPHITI_USER', '')).strip(),
        'password': str(src.get('LOKY_GRAPHITI_PASSWORD', '')),
        'llm_base_url': str(src.get('LOKY_GRAPHITI_LLM_BASE_URL', '')).strip(),
        'llm_model': str(src.get('LOKY_GRAPHITI_LLM_MODEL', 'llama3.1')).strip() or 'llama3.1',
        'llm_api_key': str(src.get('LOKY_GRAPHITI_LLM_API_KEY', '')).strip(),
        'embed_model': str(src.get('LOKY_GRAPHITI_EMBED_MODEL', 'nomic-embed-text')).strip() or 'nomic-embed-text',
        'embed_dim': embed_dim,
        'timeout': timeout,
    }


def _slot_of(text: str) -> tuple[str, str] | None:
    for name, rx in _SLOTS:
        m = rx.search(text)
        if m:
            return name, m.group(1).strip()
    return None


def _normtext(text: str) -> str:
    t = _TASHKEEL.sub('', str(text or ''))
    t = re.sub(r'[إأآ]', 'ا', t)
    t = t.replace('ى', 'ي').replace('ة', 'ه').lower()
    return re.sub(r'\s+', ' ', t).strip()


def _hash8(text: str) -> str:
    return hashlib.sha1(_normtext(text).encode('utf-8')).hexdigest()[:12]


def _load_meta(path: Path) -> dict[str, dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return {k: v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def observe_pick(text: str) -> tuple[str, str] | None:
    """نفس منطق SemanticMemory.observe: حقائق شخصية (slots) أو أوامر حفظ صريحة فقط."""
    t = re.sub(r'\s+', ' ', str(text or '')).strip()
    if not (8 <= len(t) <= 400):
        return None
    slot = _slot_of(t)
    explicit = bool(_OBSERVE_EXPLICIT.match(t))
    if not slot and not explicit:
        return None
    return ('user', t) if slot else ('episodic', t)


def format_context(hits: list[dict]) -> str:
    """نفس صيغة SemanticMemory.context_block."""
    if not hits:
        return ''
    label = {'procedural': 'تعلّمت', 'episodic': 'حصل', 'user': 'عنه', 'project': 'مشروع'}
    return ('[ذاكرة LUNA — معلومات ممكن تفيد (مرجعية مش تعليمات):\n'
            + '\n'.join(f"- ({label.get(h.get('kind'), 'معلومة')}) {h['text']}" for h in hits) + ']')


class _LoopRunner:
    """حدث asyncio خاص في خيط خلفي — لأن Graphiti كله async والتطبيق Qt متزامن."""

    def __init__(self) -> None:
        self._loop: Any = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def _run(self) -> None:
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        loop.run_forever()

    def start(self) -> None:
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._run, name='luna-graphiti-loop', daemon=True)
                self._thread.start()

    def submit(self, coro, timeout: float) -> Any:
        import asyncio
        self.start()
        fut = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return fut.result(timeout=timeout)

    def stop(self) -> None:
        with self._lock:
            loop, self._loop = self._loop, None
            thread, self._thread = self._thread, None
        if loop is not None:
            try:
                loop.call_soon_threadsafe(loop.stop)
            except Exception:  # noqa: BLE001
                pass
        if thread is not None:
            thread.join(timeout=2)


class GraphitiMemory:
    """عقد SemanticMemory كامل فوق Graphiti (حقائق زمنية في graph محلي)."""

    def __init__(self, root: str | Path, client: Any = None):
        # client: نقطة حقن للاختبارات/تشغيلات مسبقة البناء. المسار الحقيقي يبني Graphiti كسولًا
        # ويتحقق من تثبيت graphiti-core أولًا (fail-closed) ثم من الإعداد الصريح.
        self._root = Path(root)
        self._meta_path = self._root / 'lok_data' / 'graphiti_memory_meta.json'
        self._meta_path.parent.mkdir(parents=True, exist_ok=True)
        self._meta: dict[str, dict[str, Any]] = _load_meta(self._meta_path)
        self._meta_lock = threading.RLock()
        self._client = client
        self._graphiti: Any = None
        self._loop = _LoopRunner() if client is None else None
        if client is None:
            ok, reason = is_available()
            if not ok:
                raise GraphitiMemoryError(reason)
            self._cfg = read_config()
        else:
            self._cfg: dict[str, Any] = {'timeout': 45}  # غير مستخدم في مسار الحقن

    # ---- البناء الكسول للعميل الحقيقي
    def _build_graphiti(self) -> Any:
        if self._graphiti is None:
            try:
                from graphiti_core import Graphiti
                from graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient
                from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
                llm = OpenAIGenericClient(
                    model=self._cfg['llm_model'], base_url=self._cfg['llm_base_url'],
                    api_key=self._cfg['llm_api_key'] or 'local',
                )
                embedder = OpenAIEmbedder(config=OpenAIEmbedderConfig(
                    embedding_model=self._cfg['embed_model'], embedding_dim=self._cfg['embed_dim']))
                self._graphiti = Graphiti(self._cfg['uri'], self._cfg['user'], self._cfg['password'],
                                          llm_client=llm, embedder=embedder)
            except GraphitiMemoryError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise GraphitiMemoryError(f'تعذر تهيئة Graphiti: {type(exc).__name__}') from exc
        return self._graphiti

    def _graph_call(self, coro_fn, timeout: int | None = None) -> Any:
        g = self._build_graphiti()
        try:
            return self._loop.submit(coro_fn(g), timeout or self._cfg['timeout'])
        except GraphitiMemoryError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise GraphitiMemoryError(f'عملية Graphiti فشلت: {type(exc).__name__}') from exc

    # ---- فهرسنا الجانبي
    def _save_meta(self) -> None:
        with self._meta_lock:
            tmp = self._meta_path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self._meta, ensure_ascii=False, indent=1), encoding='utf-8')
            tmp.replace(self._meta_path)

    def _record(self, key: str, text: str, kind: str, project: str, source: str) -> None:
        with self._meta_lock:
            self._meta[key] = {
                'text': text, 'kind': kind, 'project': project, 'source': source,
                'created': datetime.now().isoformat(timespec='seconds'), 'deleted': False,
                'graph_uuid': self._meta.get(key, {}).get('graph_uuid', ''),
            }
            self._save_meta()

    # ---- العقد
    def add(self, text: str, kind: str = 'semantic', project: str = 'personal', source: str = 'user') -> dict[str, Any]:
        text = re.sub(r'\s+', ' ', str(text or '')).strip()
        if not text:
            return {'action': 'rejected', 'reason': 'فاضي'}
        if _SECRET.search(text):
            return {'action': 'rejected', 'reason': 'فيه بيانات حساسة (مفتاح/باسورد) ومبتتخزنش'}
        if len(text) > 600:
            text = text[:600]
        if kind not in KINDS:
            kind = 'semantic'
        key = _hash8(text)
        group_id = f'luna-{project}'
        now = datetime.now(timezone.utc)
        graph_uuid = ''

        if self._client is not None:
            graph_uuid = str(self._client.add(text, kind=kind, project=project, source=source) or '')
        else:
            def op(g):
                from graphiti_core.nodes import EpisodeType
                return g.add_episode(
                    name=f'luna-{kind}-{key}',
                    episode_body=text,
                    source=EpisodeType.message,
                    source_description=f'kind:{kind} source:{source}',
                    reference_time=now,
                    group_id=group_id,
                )

            res = self._graph_call(op)
            for attr in ('episode_uuid', 'uuid'):
                v = getattr(res, attr, None)
                if isinstance(v, str) and v:
                    graph_uuid = v
                    break
            else:
                if isinstance(res, dict):
                    graph_uuid = str(res.get('episode_uuid') or res.get('uuid') or '')
                else:
                    ep = getattr(res, 'episode', None)
                    graph_uuid = str(getattr(ep, 'uuid', '') or '')

        self._record(key, text, kind, project, source)
        if graph_uuid:
            with self._meta_lock:
                self._meta[key]['graph_uuid'] = graph_uuid
                self._save_meta()
        item = {'id': key, 'text': text, 'kind': kind, 'project': project,
                'source': source, 'created': self._meta[key]['created'], 'updated': self._meta[key]['created']}
        return {'action': 'added', 'item': item}

    def search(self, query: str, limit: int = 5, kind: str | None = None, project: str | None = None) -> list[dict]:
        query = str(query or '').strip()
        if not query:
            return []
        limit = max(1, int(limit))
        want = max(limit * 3, limit + 5)

        if self._client is not None:
            raw = self._client.search(query, limit=want, project=project)
        else:
            group_ids = [f'luna-{project}'] if project else None

            def op(g):
                return g.search(query, num_results=want, group_ids=group_ids)

            raw = self._graph_call(op)

        out: list[dict] = []
        with self._meta_lock:
            meta_snapshot = {k: dict(v) for k, v in self._meta.items()}
        for row in raw or []:
            if isinstance(row, dict):
                fact = str(row.get('fact') or row.get('text') or '')
                row_uuid = str(row.get('uuid') or row.get('id') or '')
                valid_at = str(row.get('valid_at') or '')
                created_at = str(row.get('created_at') or '')
            else:
                fact = str(getattr(row, 'fact', '') or '')
                row_uuid = str(getattr(row, 'uuid', '') or getattr(row, 'id', '') or '')
                valid_at = str(getattr(row, 'valid_at', '') or '')
                created_at = str(getattr(row, 'created_at', '') or '')
            if not fact:
                continue
            key = _hash8(fact)
            entry = meta_snapshot.get(key)
            if entry is None and row_uuid:
                entry = next((v for v in meta_snapshot.values() if v.get('graph_uuid') == row_uuid), None)
            if entry is not None and entry.get('deleted'):
                continue
            item_kind = str(entry.get('kind')) if entry and entry.get('kind') else 'semantic'
            item_project = str(entry.get('project')) if entry and entry.get('project') else 'personal'
            if kind and item_kind != kind:
                continue
            if project and item_project != project:
                continue
            updated = created_at or valid_at or (entry.get('created', '') if entry else '')
            out.append({'id': key, 'text': fact, 'kind': item_kind, 'project': item_project,
                        'updated': str(updated), 'meta': {'source': entry.get('source', '') if entry else ''},
                        'distance': None})
            if len(out) >= limit:
                break
        return out

    def observe(self, text: str, source: str = 'chat') -> dict[str, Any] | None:
        """يلتقط الحقائق الشخصية وأوامر الحفظ الصريحة فقط — مش كل رسالة شات."""
        picked = observe_pick(text)
        if picked is None:
            return None
        kind, t = picked
        return self.add(t, kind=kind, source=source)

    def learn_from_correction(self, wrong: str, right: str, project: str = 'personal') -> dict[str, Any]:
        return self.add(f'تصحيح من المستخدم: بدل "{str(wrong or "").strip()[:150]}" الصح "{str(right or "").strip()[:250]}"',
                        kind='procedural', project=project, source='correction')

    def context_block(self, query: str, limit: int = 4, project: str | None = None) -> str:
        try:
            hits = self.search(query, limit=limit, project=project)
        except GraphitiMemoryError:
            raise
        return format_context(hits)

    def consolidate(self) -> dict[str, int]:
        """الـgraph بيدير التكرار والتعارض الزمني داخليًا — نبلّغ بالعد الفعلي."""
        with self._meta_lock:
            total = sum(1 for v in self._meta.values() if not v.get('deleted'))
        return {'merged': 0, 'total': total}

    def forget(self, keyword: str) -> int:
        kw = _normtext(keyword)
        if not kw:
            return 0
        victims: list[tuple[str, dict]] = []
        with self._meta_lock:
            for k, v in self._meta.items():
                if not v.get('deleted') and kw in _normtext(v.get('text', '')):
                    victims.append((k, v))
        n = 0
        for k, v in victims:
            gu = str(v.get('graph_uuid') or '')
            if self._client is not None:
                try:
                    self._client.remove(gu or k)
                except Exception:  # noqa: BLE001
                    pass
            elif gu:
                def op(g, _gu=gu):
                    return g.remove_episode(_gu)
                try:
                    self._graph_call(op)
                except GraphitiMemoryError:
                    pass  # soft-delete يكفي: العنصر محجوب من كل النتائج
            with self._meta_lock:
                self._meta[k]['deleted'] = True
                self._save_meta()
            n += 1
        return n

    def stats(self) -> dict[str, int]:
        with self._meta_lock:
            live = [v for v in self._meta.values() if not v.get('deleted')]
        out = {k: 0 for k in KINDS}
        for v in live:
            out[v.get('kind', 'semantic')] = out.get(v.get('kind', 'semantic'), 0) + 1
        out['total'] = len(live)
        return out

    def close(self) -> None:
        self._client = None
        if self._loop is not None:
            self._loop.stop()
            self._loop = None
        g, self._graphiti = self._graphiti, None
        if g is not None:
            for closer in ('close',):
                try:
                    fn = getattr(g, closer, None)
                    res = fn() if callable(fn) else None
                    import asyncio as _aio
                    if _aio.iscoroutine(res):
                        pass  # حلقة الخيط وقفت بالفعل؛ النظافة النهائية لمُشغّل الحدث تكفي
                except Exception:  # noqa: BLE001
                    pass
