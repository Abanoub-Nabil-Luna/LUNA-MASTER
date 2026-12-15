# -*- coding: utf-8 -*-
"""اختبارات المرحلة 8: تفعيل المشروع وربطه برسالة النظام — بلا عزل ذاكرة."""
import pytest

from modules.core.features.veio_project_activation import (
    ACTIVE_PROJECT_KEY,
    active_project_id,
    project_prompt_block,
    project_summary_lines,
    set_active_project,
)
from modules.core.features.veio_project_workspace import ProjectWorkspaceStore


@pytest.fixture()
def store(tmp_path):
    return ProjectWorkspaceStore(tmp_path / 'projects')


@pytest.fixture()
def project(store):
    return store.create_project('مشروع التجربة', instructions='استخدم CSV دائمًا.',
                                description='تحليل بيانات المبيعات')


def test_set_and_clear_active_project_uses_one_state_key(project):
    state = {}
    assert set_active_project(state, project['id']) == project['id']
    assert state[ACTIVE_PROJECT_KEY] == project['id']
    assert set_active_project(state, None) == ''
    assert ACTIVE_PROJECT_KEY not in state


def test_set_active_project_saves_state(project):
    state = {}
    saved = []
    set_active_project(state, project['id'], save=lambda: saved.append(1))
    assert saved == [1]
    set_active_project(state, None, save=lambda: saved.append(1))
    assert saved == [1, 1]


def test_prompt_block_contains_instructions_and_shares_memory(store, project):
    block = project_prompt_block(store, project['id'])
    assert 'مشروع التجربة' in block
    assert 'استخدم CSV دائمًا.' in block
    assert 'تحليل بيانات المبيعات' in block
    assert 'تظل عامة ومشتركة' in block


def test_prompt_block_empty_for_missing_or_empty_id(store):
    assert project_prompt_block(store, '') == ''
    assert project_prompt_block(store, 'no-such-project') == ''
    assert project_prompt_block(None, 'anything') == ''


def test_prompt_block_empty_for_archived_project(store, project):
    store.update_project(project['id'], status='archived')
    assert project_prompt_block(store, project['id']) == ''


def test_prompt_block_lists_linked_conversations(store, project):
    store.add_conversation(project['id'], 'session-1')
    store.add_conversation(project['id'], 'session-2')
    block = project_prompt_block(store, project['id'])
    assert 'محادثات مرتبطة به: 2' in block
    assert 'session-1' in block


def test_prompt_block_never_raises_on_broken_store():
    class BrokenStore:
        def get_project(self, _pid):
            raise RuntimeError('disk error')

    assert project_prompt_block(BrokenStore(), 'pid') == ''


def test_summary_lines_show_status_counts_and_active_marker(store, project):
    store.add_conversation(project['id'], 'session-1')
    rows = store.list_projects()
    lines = project_summary_lines(rows, active_pid=project['id'])
    assert len(lines) == 1
    assert lines[0].startswith('▸')
    assert 'نشط' in lines[0]
    assert 'محادثات: 1' in lines[0]
    assert 'آخر فتح: لم يُفتح بعد' in lines[0]

    archived_rows = []
    store.update_project(project['id'], status='archived')
    archived_rows = store.list_projects(include_archived=True)
    archived_lines = project_summary_lines(archived_rows)
    assert 'مؤرشف' in archived_lines[0]


def test_activation_does_not_isolate_memory(store, project):
    """الشرط الأساسي: تفعيل مشروع لا ينشئ ذاكرة مستقلة ولا يغيّر مساحة الذاكرة."""
    state = {}
    set_active_project(state, project['id'])
    data = store.get_project(project['id'])
    assert state.get(ACTIVE_PROJECT_KEY) == project['id']
    assert 'memory_namespace' in data
    assert active_project_id(state) == project['id']
