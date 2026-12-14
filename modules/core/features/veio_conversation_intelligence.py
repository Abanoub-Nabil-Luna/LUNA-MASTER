# -*- coding: utf-8 -*-
"""ذكاء المحادثات (المرحلة 1): فهرس عام واحد + رسم علاقات + استرجاع عابر للمحادثات بمصادر.

الفجوة (أمر التنفيذ — المرحلة 1): المحادثات مخزنة لكنها معزولة عن بعضها — لا فهرس
عام، لا علاقات، ولا استرجاع لمعلومة قيلت في محادثة أخرى مع ذكر مصدرها. هذه الوحدة
تسد الفجوة فوق التخزين الموجود (CHAT_DATA في modules/services/chat_runtime.py)
دون إنشاء تخزين محادثات ثانٍ:

- **فهرس عام**: كل المحادثات ورسائلها تُفهرسة محليًا في SQLite (WAL) — الفهرسة
  تزايدية ببصمة (fingerprint) فلا تُعاد كتابة المحادثة غير المتغيرة.
- **رسم علاقات**: علاقات مسماة بين المحادثات (related_to / continues / same_topic /
  same_project / references / forked_from / corrects / supersedes / shares_artifact /
  shares_task) — يدويًا من المستخدم أو بالاكتشاف التلقائي (استنتاجات موسومة origin='auto').
- **استرجاع هجين**: معجمي (IDF بتعريب loky_dialog_memory نفسها) + إعادة ترتيب
  اختيارية بالمتجهات عبر HybridRetriever الموجود عندما يتوفر embedder — بلا أي
  نداء شبكي من هذه الوحدة.
- **مصادر**: كل نتيجة تحمل المحادثة الأصلية وعنوانها وتاريخها ورقم الرسالة.
- **أحدث القرار يفوز**: علاقتا supersedes/corrects تُسقطان المصدر الأقدم من
  الاسترجاع الافتراضي (يعود بـ include_superseded=True موسومًا superseded=True).
- **حدود واضحة**: حدا أقصى للرسائل المفهرسة لكل محادثة وللمحادثات المشاركة في
  الاكتشاف التلقائي — جهاز 8GB لا يُحمَّل تاريخ كامل في كل استعلام.

الخصوصية: الفهرس محلي بالكامل. منع وصول السياق المسترجَع إلى مزود سحابي في وضع
الخصوصية مسؤولية نقطة الربط (main.py تتحقق من privacy_mode قبل إدخال الكتلة في
الـprompt) — تمامًا كعقد `_mirror_to_conversation` و`DAILY_MEMORY.prompt_context`.

الحذف: `reindex()` يقلّع من الفهرس أي محادثة لم تعد موجودة في القائمة، فحذف
محادثة من الواجهة يزيلها من الفهرس والعلاقات تلقائيًا في أول مزامنة تالية.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:  # نفس تعريف الكلمات المفتاحية والتعريب المستخدم في ذاكرة المحادثة — بلا ازدواج.
    from loky_dialog_memory import keywords, normalize
except ImportError:  # سياق الاختبارات أو الحزم
    from modules.core.memory.loky_dialog_memory import keywords, normalize

try:  # المسترجع الهجين الموجود — إعادة ترتيب اختيارية بالمتجهات.
    from loky_embeddings import HybridRetriever
except ImportError:
    from modules.core.memory.loky_embeddings import HybridRetriever


RELATIONS = frozenset({
    'related_to', 'continues', 'same_topic', 'same_project', 'references',
    'forked_from', 'corrects', 'supersedes', 'shares_artifact', 'shares_task',
})
# علاقات تحمل «أحدث يلغي أقدم»: المصدر (src) هو الأحدث، والهدف (dst) يُسقط من الاسترجاع الافتراضي.
SUPERSEDING_RELATIONS = frozenset({'supersedes', 'corrects'})

MAX_MESSAGES_PER_SESSION = 200      # آخر رسائل المحادثة التي تُفهرس
MAX_DISCOVERY_SESSIONS = 200        # أحدث محادثات تدخل الاكتشاف التلقائي (O(n²) محكومة)
MAX_LEXICAL_POOL = 60               # مرشحو المعجم قبل إعادة الترتيب الهجين
SNIPPET_CHARS = 400
CONTEXT_MAX_CHARS = 2400
_TITLE_BONUS = 0.75                 # مكافأة مطابقة عنوان المحادثة
_EXTRA_HIT_BONUS = 0.25             # كل رسالة إضافية مطابقة في نفس المحادثة
_MIN_SCORE = 2.0
_CONTINUES_WINDOW_HOURS = 24.0
_CONTINUES_SHARED_KWS = 3
_SAME_TOPIC_JACCARD = 0.3
_USER_SENDER_PREFIX = 'أنت'


class ConversationIntelligenceError(RuntimeError):
    """علاقة غير صالحة أو محادثة غير مفهرسة أو مسار فهرس غير قابل للاستخدام."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _session_text(msg: dict) -> str:
    text = msg.get('message', msg.get('content', ''))
    return str(text or '').strip()


def _session_role(msg: dict) -> str:
    sender = str(msg.get('sender', ''))
    if sender.startswith(_USER_SENDER_PREFIX):
        return 'user'
    if sender in ('LOKY', 'assistant'):
        return 'assistant'
    return ''


def _fingerprint(session: dict) -> str:
    messages = session.get('messages', [])
    tail = _session_text(messages[-1])[:200] if messages else ''
    raw = '|'.join([
        str(session.get('title', '')),
        str(session.get('updated_at', '')),
        str(len(messages)),
        tail,
    ])
    return hashlib.sha256(raw.encode('utf-8', 'ignore')).hexdigest()[:32]


def _parse_ts(value: Any) -> float:
    try:
        return datetime.fromisoformat(str(value)).timestamp()
    except (TypeError, ValueError):
        return 0.0


class ConversationIntelligence:
    """فهرس عام واحد لكل المحادثات + رسم علاقات + استرجاع هجين بمصادر."""

    def __init__(self, path: str | Path, embedder: Any = None):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._hybrid = HybridRetriever(embedder) if embedder is not None else None
        self._db = sqlite3.connect(str(self.path), timeout=10, check_same_thread=False)
        self._db.execute('PRAGMA journal_mode=WAL')
        self._db.execute('PRAGMA synchronous=NORMAL')
        self._db.execute('PRAGMA busy_timeout=10000')
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS ci_sessions (
                sid TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT '',
                project_id TEXT,
                created_at TEXT,
                updated_at TEXT,
                msg_count INTEGER NOT NULL DEFAULT 0,
                title_kws TEXT NOT NULL DEFAULT '[]',
                fingerprint TEXT NOT NULL DEFAULT ''
            )""")
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS ci_messages (
                sid TEXT NOT NULL,
                idx INTEGER NOT NULL,
                role TEXT NOT NULL,
                text TEXT NOT NULL,
                kw TEXT NOT NULL DEFAULT '[]',
                PRIMARY KEY (sid, idx)
            )""")
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS ci_edges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                src TEXT NOT NULL,
                dst TEXT NOT NULL,
                relation TEXT NOT NULL,
                origin TEXT NOT NULL DEFAULT 'user',
                confidence REAL NOT NULL DEFAULT 1.0,
                created_at TEXT NOT NULL,
                UNIQUE (src, dst, relation)
            )""")
        self._db.commit()

    # ------------------------------------------------------------------ فهرسة
    def reindex(self, sessions: list[dict]) -> dict:
        """فهرسة تزايدية لقائمة الجلسات الحية + تقليص ما حُذف منها. لا ترفع أبدًا."""
        sessions = [s for s in (sessions or []) if isinstance(s, dict) and s.get('id')]
        known = {str(s['id']): s for s in sessions}
        with self._lock:
            existing = {row[0] for row in self._db.execute('SELECT sid FROM ci_sessions')}
            indexed = skipped = messages = 0
            for session in sessions:
                sid = str(session['id'])
                fp = _fingerprint(session)
                row = self._db.execute(
                    'SELECT fingerprint FROM ci_sessions WHERE sid = ?', (sid,)).fetchone()
                if row and row[0] == fp:
                    skipped += 1
                    continue
                msgs = [
                    (idx, _session_role(m), _session_text(m))
                    for idx, m in enumerate(session.get('messages', [])[-MAX_MESSAGES_PER_SESSION:])
                    if _session_role(m) and _session_text(m)
                ]
                title_kws = sorted(keywords(str(session.get('title', ''))))
                self._db.execute('DELETE FROM ci_messages WHERE sid = ?', (sid,))
                for idx, role, text in msgs:
                    self._db.execute(
                        'INSERT OR REPLACE INTO ci_messages (sid, idx, role, text, kw) VALUES (?,?,?,?,?)',
                        (sid, idx, role, text[:8000], json.dumps(sorted(keywords(text)), ensure_ascii=False)))
                    messages += 1
                self._db.execute(
                    'INSERT OR REPLACE INTO ci_sessions '
                    '(sid, title, project_id, created_at, updated_at, msg_count, title_kws, fingerprint) '
                    'VALUES (?,?,?,?,?,?,?,?)',
                    (sid, str(session.get('title', ''))[:300],
                     str(session.get('project_id') or '') or None,
                     str(session.get('created_at', '')), str(session.get('updated_at', '')),
                     len(msgs), json.dumps(title_kws, ensure_ascii=False), fp))
                indexed += 1
            stale = existing - set(known)
            for sid in stale:
                self.remove_session(sid)
            self._db.commit()
            return {'indexed': indexed, 'skipped': skipped, 'messages': messages,
                    'pruned': len(stale), 'sessions': len(known)}

    def remove_session(self, session_id: str) -> bool:
        """إزالة محادثة من الفهرس ورسائلها وعلاقاتها (سياسة الحذف: بلا نسخ مخفية)."""
        sid = str(session_id or '')
        if not sid:
            return False
        with self._lock:
            row = self._db.execute('SELECT 1 FROM ci_sessions WHERE sid = ?', (sid,)).fetchone()
            self._db.execute('DELETE FROM ci_messages WHERE sid = ?', (sid,))
            self._db.execute('DELETE FROM ci_edges WHERE src = ? OR dst = ?', (sid, sid))
            self._db.execute('DELETE FROM ci_sessions WHERE sid = ?', (sid,))
            self._db.commit()
            return bool(row)

    # -------------------------------------------------------------- استرجاع
    def search(self, query: str, *, limit: int = 6, exclude_sid: str | None = None,
               include_superseded: bool = False) -> list[dict]:
        """بحث عابر للمحادثات: نتائج مجزأة مع مصدرها. فشل الفهرس يعيد قائمة فارغة."""
        q = keywords(str(query or ''))
        if not q or limit <= 0:
            return []
        with self._lock:
            rows = self._db.execute(
                'SELECT sid, idx, role, text, kw FROM ci_messages').fetchall()
            sessions = {r[0]: r for r in self._db.execute(
                'SELECT sid, title, updated_at, title_kws FROM ci_sessions')}
        if not rows or not sessions:
            return []
        superset = self._superseded_sessions()

        docs: list[tuple[str, int, str, str, set[str]]] = []
        for sid, idx, role, text, kw_json in rows:
            if sid == exclude_sid or sid not in sessions:
                continue
            if sid in superset and not include_superseded:
                continue
            docs.append((sid, int(idx), role, text, set(json.loads(kw_json or '[]'))))
        if not docs:
            return []

        df: dict[str, int] = {}
        for _, _, _, _, kws in docs:
            for k in kws:
                df[k] = df.get(k, 0) + 1
        n = len(docs)
        scored: dict[str, dict] = {}
        for sid, idx, role, text, kws in docs:
            hit = q & kws
            if not hit:
                continue
            score = sum(math.log(1 + n / df[k]) for k in hit)
            rare = any(df[k] <= 2 and len(k) >= 4 for k in hit)
            if score < _MIN_SCORE and not (rare and len(hit) >= 1):
                continue
            entry = scored.get(sid)
            if entry is None:
                entry = {'session_id': sid, 'title': sessions[sid][1],
                         'updated_at': sessions[sid][2],
                         'message_index': idx, 'role': role, 'text': text,
                         'score': score, 'hits': 1}
                scored[sid] = entry
            else:
                entry['hits'] += 1
                entry['score'] += _EXTRA_HIT_BONUS
                if score > math.log(1 + n) and idx > entry['message_index']:
                    entry.update(message_index=idx, role=role, text=text)
        for entry in scored.values():
            title_kws = set(json.loads(sessions[entry['session_id']][3] or '[]'))
            entry['score'] += _TITLE_BONUS * len(q & title_kws)
        if not scored:
            return []

        pool = sorted(scored.values(), key=lambda e: e['score'], reverse=True)[:MAX_LEXICAL_POOL]
        results = self._hybrid_rerank(q, pool)
        out: list[dict] = []
        for entry in results[:limit]:
            sid = entry['session_id']
            src_row = sessions.get(sid)
            out.append({
                'session_id': sid,
                'title': (src_row[1] if src_row else '') or 'محادثة',
                'updated_at': src_row[2] if src_row else '',
                'message_index': entry['message_index'],
                'role': entry['role'],
                'snippet': self._snippet(entry['text']),
                'score': round(float(entry['score']), 4),
                'superseded': sid in superset,
            })
        return out

    def _hybrid_rerank(self, query_kws: set[str], pool: list[dict]) -> list[dict]:
        """إعادة ترتيب اختيارية بالمتجهات عبر HybridRetriever الموجود — وإلا الترتيب المعجمي."""
        if self._hybrid is None or len(pool) < 2:
            return pool
        items = [{'id': f"{e['session_id']}:{e['message_index']}",
                  'text': e['text'], **e} for e in pool]
        try:
            fused, method = self._hybrid.rerank(' '.join(sorted(query_kws)), items,
                                                limit=len(items))
        except Exception:
            return pool
        if method == 'lexical':
            return pool
        by_id = {f"{e['session_id']}:{e['message_index']}": e for e in pool}
        return [by_id[item['id']] for item in fused if item.get('id') in by_id]

    @staticmethod
    def _snippet(text: str, limit: int = SNIPPET_CHARS) -> str:
        text = re.sub(r'\s+', ' ', str(text or '')).strip()
        if len(text) <= limit:
            return text
        head = int(limit * 0.65)
        return text[:head] + ' … ' + text[-(limit - head):]

    # ------------------------------------------------------------- رسم العلاقات
    def add_edge(self, src: str, dst: str, relation: str, *, origin: str = 'user',
                 confidence: float = 1.0) -> dict:
        """اربط محادثتين بعلاقة معروفة — fail-closed: علاقة أو جلسة غير صالحة تُرفض."""
        relation = str(relation or '').strip()
        if relation not in RELATIONS:
            raise ConversationIntelligenceError(f'علاقة غير معروفة: {relation!r}')
        src, dst = str(src or ''), str(dst or '')
        if not src or not dst or src == dst:
            raise ConversationIntelligenceError('طرفا العلاقة يجب أن يكونا محادثتين مختلفتين.')
        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            raise ConversationIntelligenceError('confidence يجب أن يكون رقمًا.') from None
        confidence = max(0.0, min(confidence, 1.0))
        if origin not in ('user', 'auto'):
            raise ConversationIntelligenceError('origin يجب أن يكون user أو auto.')
        with self._lock:
            for sid in (src, dst):
                if not self._db.execute('SELECT 1 FROM ci_sessions WHERE sid = ?', (sid,)).fetchone():
                    raise ConversationIntelligenceError(f'المحادثة غير مفهرسة: {sid}')
            try:
                self._db.execute(
                    'INSERT INTO ci_edges (src, dst, relation, origin, confidence, created_at) '
                    'VALUES (?,?,?,?,?,?)',
                    (src, dst, relation, origin, confidence, _now_iso()))
                self._db.commit()
            except sqlite3.IntegrityError:
                pass  # العلاقة موجودة بالفعل — الربط idempotent
            row = self._db.execute(
                'SELECT id, src, dst, relation, origin, confidence, created_at FROM ci_edges '
                'WHERE src = ? AND dst = ? AND relation = ?', (src, dst, relation)).fetchone()
            return {'id': row[0], 'src': row[1], 'dst': row[2], 'relation': row[3],
                    'origin': row[4], 'confidence': row[5], 'created_at': row[6]}

    def remove_edge(self, edge_id: int) -> bool:
        """فك ارتباط (يدعم فك الارتباطات التلقائية الخاطئة)."""
        with self._lock:
            cur = self._db.execute('DELETE FROM ci_edges WHERE id = ?', (int(edge_id),))
            self._db.commit()
            return cur.rowcount > 0

    def edges(self, session_id: str | None = None, relation: str | None = None) -> list[dict]:
        sql = 'SELECT id, src, dst, relation, origin, confidence, created_at FROM ci_edges'
        cond, args = [], []
        if session_id:
            cond.append('(src = ? OR dst = ?)')
            args += [str(session_id), str(session_id)]
        if relation:
            cond.append('relation = ?')
            args.append(str(relation))
        if cond:
            sql += ' WHERE ' + ' AND '.join(cond)
        sql += ' ORDER BY id'
        with self._lock:
            return [{'id': r[0], 'src': r[1], 'dst': r[2], 'relation': r[3],
                     'origin': r[4], 'confidence': r[5], 'created_at': r[6]}
                    for r in self._db.execute(sql, args)]

    def related(self, session_id: str, relation: str | None = None) -> list[str]:
        """معرفات المحادثات المرتبطة بمحادثة (في الاتجاهين)."""
        out: dict[str, None] = {}
        for edge in self.edges(session_id, relation):
            other = edge['dst'] if edge['src'] == str(session_id) else edge['src']
            out.setdefault(other, None)
        return list(out)

    def _superseded_sessions(self) -> set[str]:
        """المحادثات الأقدم التي ألغتها علاقة supersedes/corrects من محادثة مفهرسة."""
        with self._lock:
            rows = self._db.execute(
                'SELECT src, dst FROM ci_edges WHERE relation IN (?, ?)',
                tuple(sorted(SUPERSEDING_RELATIONS))).fetchall()
            live = {r[0] for r in self._db.execute('SELECT sid FROM ci_sessions')}
        return {dst for src, dst in rows if src in live}

    # --------------------------------------------------- الاكتشاف التلقائي
    def discover_relations(self, sessions: list[dict], *, auto_commit: bool = True) -> list[dict]:
        """اكتشاف علاقات تلقائي بالاستدلال الخفيف المحلي — بلا نداء نموذج ولا شبكة.

        المكتشف: forked_from (عنوان فرع '(فرع)')، same_project (نفس project_id)،
        continues (تتابع زمني + كلمات مشتركة)، same_topic (تداخل دلالي معجمي).
        المولد مرشح موسوم origin='auto' بثقة — فك الارتباط الخاطئ متاح عبر remove_edge.
        """
        ordered = sorted(
            (s for s in (sessions or []) if isinstance(s, dict) and s.get('id')),
            key=lambda s: _parse_ts(s.get('created_at')))[:MAX_DISCOVERY_SESSIONS]
        kw_sets: dict[str, set[str]] = {}
        for s in ordered:
            kws: set[str] = set(keywords(str(s.get('title', ''))))
            for m in s.get('messages', [])[-MAX_MESSAGES_PER_SESSION:]:
                kws.update(keywords(_session_text(m)))
            kw_sets[str(s['id'])] = kws
        proposals: list[dict] = []
        for i, newer in enumerate(ordered):
            nid = str(newer['id'])
            for older in ordered[:i]:
                oid = str(older['id'])
                if nid == oid:
                    continue
                # فرع من محادثة (fork_active_session يضيف اللاحقة نفسها)
                if str(newer.get('title', '')).strip().endswith('(فرع)'):
                    proposals.append((nid, oid, 'forked_from', 0.9))
                # نفس المشروع
                pid_n = str(newer.get('project_id') or '')
                pid_o = str(older.get('project_id') or '')
                if pid_n and pid_n == pid_o:
                    proposals.append((nid, oid, 'same_project', 0.9))
                shared = kw_sets[nid] & kw_sets[oid]
                if not shared:
                    continue
                union = kw_sets[nid] | kw_sets[oid]
                jaccard = len(shared) / len(union)
                # تتابع زمني قريب بكلام مشترك = استكمال لنفس الموضوع
                dt_h = (_parse_ts(newer.get('created_at')) - _parse_ts(older.get('updated_at'))) / 3600.0
                if 0 <= dt_h <= _CONTINUES_WINDOW_HOURS and len(shared) >= _CONTINUES_SHARED_KWS:
                    proposals.append((nid, oid, 'continues', 0.6))
                if jaccard >= _SAME_TOPIC_JACCARD:
                    proposals.append((nid, oid, 'same_topic', round(min(0.8, jaccard), 3)))
        committed, seen = [], set()
        for src, dst, relation, confidence in proposals:
            key = (src, dst, relation)
            if key in seen:
                continue
            seen.add(key)
            if auto_commit:
                try:
                    committed.append(self.add_edge(src, dst, relation, origin='auto',
                                                   confidence=confidence))
                except ConversationIntelligenceError:
                    continue
            else:
                committed.append({'src': src, 'dst': dst, 'relation': relation,
                                  'confidence': confidence})
        return committed

    # ------------------------------------------------------------- سياق للموديل
    def context_block(self, query: str, *, exclude_sid: str | None = None, limit: int = 5,
                      max_chars: int = CONTEXT_MAX_CHARS,
                      include_superseded: bool = False) -> str:
        """كتلة سياق مختصرة بمصادرها تدخل الـprompt — مقاطع مهمة لا تاريخ محادثات كامل."""
        results = self.search(query, limit=limit, exclude_sid=exclude_sid,
                              include_superseded=include_superseded)
        if not results:
            return ''
        lines = ['[ذاكرة المحادثات السابقة — نتائج من محادثات أخرى لها صلة بسؤاله الآن. '
                 'اذكر المصدر (المحادثة وتاريخها) عند الاستخدام، وتعامل مع البدل الأقدم '
                 'الموسوم «أُلغي بتحديث أحدث» كخلفية لا كقرار سارٍ]']
        total = len(lines[0])
        for r in results:
            date = str(r.get('updated_at', '') or '')[:10]
            mark = ' (أُلغي بتحديث أحدث)' if r.get('superseded') else ''
            line = f"- من محادثة «{r['title']}»{' بتاريخ ' + date if date else ''}{mark}: {r['snippet']}"
            if total + len(line) > max_chars:
                break
            lines.append(line)
            total += len(line)
        return '\n'.join(lines) if len(lines) > 1 else ''

    # ---------------------------------------------------------------- إحصاءات
    def stats(self) -> dict:
        with self._lock:
            sessions = self._db.execute('SELECT COUNT(*) FROM ci_sessions').fetchone()[0]
            messages = self._db.execute('SELECT COUNT(*) FROM ci_messages').fetchone()[0]
            edges = self._db.execute('SELECT COUNT(*) FROM ci_edges').fetchone()[0]
            auto = self._db.execute(
                "SELECT COUNT(*) FROM ci_edges WHERE origin = 'auto'").fetchone()[0]
        return {'sessions': sessions, 'messages': messages, 'edges': edges, 'auto_edges': auto}


__all__ = ['ConversationIntelligence', 'ConversationIntelligenceError', 'RELATIONS',
           'SUPERSEDING_RELATIONS', 'MAX_MESSAGES_PER_SESSION']
