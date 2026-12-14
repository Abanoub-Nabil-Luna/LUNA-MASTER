# -*- coding: utf-8 -*-
"""اختبارات ذكاء المحادثات (المرحلة 1): فهرس عام + علاقات + استرجاع عابر بمصادر."""
from __future__ import annotations

from pathlib import Path

import pytest

from modules.core.features.veio_conversation_intelligence import (
    ConversationIntelligence,
    ConversationIntelligenceError,
    RELATIONS,
)


def _session(sid, title, turns, created='2026-12-01T10:00:00', updated=None,
             project_id=None):
    return {'id': sid, 'title': title, 'created_at': created,
            'updated_at': updated or created, 'project_id': project_id,
            'messages': [{'sender': sender, 'message': text} for sender, text in turns]}


def _store(tmp_path: Path, embedder=None) -> ConversationIntelligence:
    return ConversationIntelligence(tmp_path / 'ci.sqlite3', embedder=embedder)


# --- الفهرس العام -------------------------------------------------------------------------

def test_reindex_counts_sessions_and_messages(tmp_path):
    ci = _store(tmp_path)
    stats = ci.reindex([
        _session('s1', 'قرار قاعدة البيانات',
                 [('أنت', 'قررنا استخدام SQLite لتخزين ذاكرة المحادثات المحلية'),
                  ('LOKY', 'تم: SQLite مع WAL للذاكرة المحلية')]),
        _session('s2', 'خطة المتصفح',
                 [('أنت', 'المتصفح يحتاج Playwright للتحكم التفاعلي في الصفحات')]),
    ])
    assert stats['indexed'] == 2
    assert stats['messages'] == 3
    assert ci.stats()['sessions'] == 2


def test_search_finds_across_conversations_with_source(tmp_path):
    ci = _store(tmp_path)
    ci.reindex([
        _session('s1', 'قرار قاعدة البيانات',
                 [('أنت', 'قررنا استخدام SQLite لتخزين ذاكرة المحادثات المحلية')]),
        _session('s2', 'موضوع مختلف تماما',
                 [('أنت', 'المتصفح يحتاج Playwright للتحكم في الصفحات')]),
    ])
    results = ci.search('إيه قرارنا في تخزين ذاكرة المحادثات؟', exclude_sid='s2')
    assert results, 'لا بد أن يُسترجع القرار من المحادثة الأخرى'
    top = results[0]
    assert top['session_id'] == 's1'
    assert top['title'] == 'قرار قاعدة البيانات'
    assert top['updated_at'] == '2026-12-01T10:00:00'
    assert 'SQLite' in top['snippet']
    assert top['message_index'] == 0


def test_search_excludes_current_session_and_unrelated_query(tmp_path):
    ci = _store(tmp_path)
    ci.reindex([
        _session('s1', 'قرار قاعدة البيانات',
                 [('أنت', 'قررنا استخدام SQLite لتخزين ذاكرة المحادثات المحلية')]),
        _session('s2', 'موضوع مختلف تماما',
                 [('أنت', 'وصفة الماكرونة بالبشاميل خطوة بخطوة')]),
    ])
    assert ci.search('SQLite ذاكرة التخزين', exclude_sid='s1') == []
    assert ci.search('وصفة البشاميل', exclude_sid='s1')[0]['session_id'] == 's2'
    assert ci.search('كلمة لا وجود لها في أي فهرس إطلاقا xyzzy') == []


def test_reindex_is_incremental_and_prunes_deleted_sessions(tmp_path):
    ci = _store(tmp_path)
    s1 = _session('s1', 'محادثة أولى', [('أنت', 'نص ثابت لا يتغير بين المزامنتين')])
    ci.reindex([s1])
    again = ci.reindex([s1])
    assert again['indexed'] == 0 and again['skipped'] == 1
    # حذف المحادثة من الواجهة يجب أن يقلّعها من الفهرس والعلاقات
    stats = ci.reindex([])
    assert stats['pruned'] == 1
    assert ci.stats() == {'sessions': 0, 'messages': 0, 'edges': 0, 'auto_edges': 0}


def test_remove_session_cleans_edges(tmp_path):
    ci = _store(tmp_path)
    ci.reindex([
        _session('a', 'محادثة أ', [('أنت', 'كلام مشترك هنا عن التخزين والذاكرة')]),
        _session('b', 'محادثة ب', [('أنت', 'كلام مشترك هنا عن التخزين والذاكرة')]),
    ])
    ci.add_edge('a', 'b', 'related_to')
    assert ci.remove_session('a')
    assert ci.edges() == []


# --- رسم العلاقات -------------------------------------------------------------------------

def _two_sessions():
    return [
        _session('a', 'تصميم المزامنة', [('أنت', 'خطة مزامنة البيانات بين المحادثات')]),
        _session('b', 'تنفيذ المزامنة', [('أنت', 'بدأ تنفيذ خطة مزامنة البيانات عمليا')]),
    ]


def test_add_edge_validates_relation_and_sessions(tmp_path):
    ci = _store(tmp_path)
    with pytest.raises(ConversationIntelligenceError):
        ci.add_edge('a', 'b', 'حاجة-مش-موجودة')
    with pytest.raises(ConversationIntelligenceError):
        ci.add_edge('a', 'a', 'related_to')
    with pytest.raises(ConversationIntelligenceError):
        ci.add_edge('a', 'b', 'related_to')  # قبل الفهرسة: fail-closed
    ci.reindex(_two_sessions())
    edge = ci.add_edge('a', 'b', 'related_to')
    assert edge['relation'] == 'related_to' and edge['origin'] == 'user'
    assert ci.related('a') == ['b'] and ci.related('b') == ['a']


def test_add_edge_is_idempotent_and_removable(tmp_path):
    ci = _store(tmp_path)
    ci.reindex(_two_sessions())
    first = ci.add_edge('a', 'b', 'same_topic')
    second = ci.add_edge('a', 'b', 'same_topic')
    assert first['id'] == second['id']
    assert ci.remove_edge(first['id'])
    assert ci.edges() == []


def test_all_ten_relation_types_accepted(tmp_path):
    ci = _store(tmp_path)
    sessions = _two_sessions()
    sessions += [
        _session(f'x{i}', f'محادثة {i}', [('أنت', f'نص {i}')]) for i in range(9)
    ]
    ci.reindex(sessions)
    ids = ['a', 'b'] + [f'x{i}' for i in range(9)]
    for i, relation in enumerate(sorted(RELATIONS)):
        ci.add_edge(ids[i], ids[i + 1], relation)
    assert len(ci.edges()) == 10


# --- الاكتشاف التلقائي --------------------------------------------------------------------

def test_discover_forked_from_title_suffix(tmp_path):
    ci = _store(tmp_path)
    sessions = _two_sessions()
    sessions[1] = _session('b', 'تصميم المزامنة (فرع)', sessions[1]['messages'])
    ci.reindex(sessions)
    edges = ci.discover_relations(sessions)
    assert any(e['relation'] == 'forked_from' and e['src'] == 'b' and e['dst'] == 'a'
               for e in edges)
    assert all(e['origin'] == 'auto' for e in ci.edges(relation='forked_from'))


def test_discover_same_topic_by_keyword_overlap(tmp_path):
    ci = _store(tmp_path)
    sessions = [
        _session('a', 'تصميم نظام الذاكرة المحلية',
                 [('أنت', 'نظام الذاكرة المحلية يعتمد على الفهرسة والاسترجاع المعجمي')]),
        _session('b', 'تحسين استرجاع الذاكرة المحلية',
                 [('أنت', 'تحسين استرجاع الذاكرة المحلية يحتاج فهرسة أسرع')]),
    ]
    ci.reindex(sessions)
    edges = ci.discover_relations(sessions)
    assert any(e['relation'] == 'same_topic' for e in edges)


def test_discover_continues_by_recency_and_shared_keywords(tmp_path):
    ci = _store(tmp_path)
    sessions = [
        _session('a', 'خطة الهجرة للواجهة الجديدة',
                 [('أنت', 'خطة الهجرة للواجهة الجديدة تبدأ بمكوّن القائمة الجانبية')]),
        _session('b', 'متابعة خطة الهجرة للواجهة الجديدة',
                 [('أنت', 'متابعة خطة الهجرة للواجهة الجديدة: القائمة الجانبية تمت'),
                  ('LOKY', 'تم')],
                 created='2026-12-01T20:00:00', updated='2026-12-01T20:30:00'),
    ]
    ci.reindex(sessions)
    edges = ci.discover_relations(sessions)
    assert any(e['relation'] == 'continues' for e in edges)


def test_discover_same_project(tmp_path):
    ci = _store(tmp_path)
    sessions = [
        _session('a', 'مشروع التقرير — الاجتماع', [('أنت', 'اجتماع افتتاحي للتقرير الشهري')],
                 project_id='p1'),
        _session('b', 'مشروع التقرير — الكتابة', [('أنت', 'كتابة مسودة التقرير الشهري')],
                 created='2026-12-05T10:00:00', project_id='p1'),
    ]
    ci.reindex(sessions)
    edges = ci.discover_relations(sessions)
    assert any(e['relation'] == 'same_project' for e in edges)


def test_discover_without_commit_returns_proposals_only(tmp_path):
    ci = _store(tmp_path)
    sessions = _two_sessions()
    sessions[1] = _session('b', 'تصميم المزامنة (فرع)', sessions[1]['messages'])
    proposals = ci.discover_relations(sessions, auto_commit=False)
    assert proposals and 'id' not in proposals[0]
    assert ci.edges() == []


# --- أحدث القرار يفوز (supersedes / corrects) ---------------------------------------------

def test_superseded_session_dropped_from_default_search(tmp_path):
    ci = _store(tmp_path)
    ci.reindex([
        _session('old', 'قرار المزود القديم',
                 [('أنت', 'قررنا اعتماد Groq مزودًا افتراضيًا للنظام')]),
        _session('new', 'تحديث قرار المزود',
                 [('أنت', 'تحديث: اعتمدنا Gemini مزودًا افتراضيًا بدل القرار القديم للنظام')],
                 created='2026-12-10T10:00:00'),
    ])
    ci.add_edge('new', 'old', 'supersedes')
    results = ci.search('ما هو المزود الافتراضي للنظام؟')
    assert all(r['session_id'] != 'old' for r in results)
    kept = ci.search('ما هو المزود الافتراضي للنظام؟', include_superseded=True)
    old = next(r for r in kept if r['session_id'] == 'old')
    assert old['superseded'] is True


def test_corrects_also_suppresses_old_source_in_context_block(tmp_path):
    ci = _store(tmp_path)
    ci.reindex([
        _session('old', 'قرار التخزين الأول',
                 [('أنت', 'قرار التخزين: ملفات JSON للذاكرة المحلية')]),
        _session('new', 'تصحيح قرار التخزين',
                 [('أنت', 'تصحيح قرار التخزين: SQLite للذاكرة المحلية بدل JSON')],
                 created='2026-12-11T10:00:00'),
    ])
    ci.add_edge('new', 'old', 'corrects')
    block = ci.context_block('إيه قرار التخزين للذاكرة المحلية؟')
    assert 'قرار التخزين الأول' not in block
    assert 'تصحيح قرار التخزين' in block


# --- كتلة السياق --------------------------------------------------------------------------

def test_context_block_includes_source_and_respects_budget(tmp_path):
    ci = _store(tmp_path)
    ci.reindex([
        _session('s1', 'قرار قاعدة البيانات',
                 [('أنت', 'قررنا استخدام SQLite لتخزين ذاكرة المحادثات المحلية مع WAL')]),
        _session('s2', 'موضوع مختلف تماما',
                 [('أنت', 'المتصفح يحتاج Playwright للتحكم في الصفحات')]),
    ])
    block = ci.context_block('إيه قرارنا في تخزين ذاكرة المحادثات؟', exclude_sid='s2')
    assert block.startswith('[ذاكرة المحادثات السابقة')
    assert 'من محادثة «قرار قاعدة البيانات»' in block
    assert '2026-12-01' in block
    short = ci.context_block('إيه قرارنا في تخزين ذاكرة المحادثات؟', exclude_sid='s2',
                             max_chars=120)
    assert len(short) <= 120


def test_context_block_empty_when_nothing_relevant(tmp_path):
    ci = _store(tmp_path)
    ci.reindex([_session('s1', 'موضوع غير مرتبط', [('أنت', 'وصفة كيك بسيطة بالكاكاو')])])
    assert ci.context_block('برمجة نظام توزيع مهام موزعة') == ''


# --- الاستمرارية --------------------------------------------------------------------------

def test_edges_and_index_persist_across_reopen(tmp_path):
    path = tmp_path / 'ci.sqlite3'
    ci = ConversationIntelligence(path)
    ci.reindex(_two_sessions())
    ci.add_edge('a', 'b', 'references')
    del ci
    reopened = ConversationIntelligence(path)
    assert reopened.stats()['sessions'] == 2
    assert reopened.related('a') == ['b']


def test_failing_embedder_falls_back_to_lexical(tmp_path):
    class BrokenEmbedder:
        def embed(self, texts):
            raise RuntimeError('network down')

    ci = _store(tmp_path, embedder=BrokenEmbedder())
    ci.reindex([
        _session('s1', 'قرار قاعدة البيانات',
                 [('أنت', 'قررنا استخدام SQLite لتخزين ذاكرة المحادثات المحلية')]),
        _session('s2', 'موضوع مختلف تماما',
                 [('أنت', 'المتصفح يحتاج Playwright للتحكم في الصفحات')]),
    ])
    results = ci.search('قرار تخزين ذاكرة المحادثات', exclude_sid='s2')
    assert results and results[0]['session_id'] == 's1'
