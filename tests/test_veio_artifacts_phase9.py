# -*- coding: utf-8 -*-
"""اختبارات المرحلة 9: مقارنة/استعادة/تصدير/معاينة آمنة للمخرجات."""
import json

import pytest

from modules.core.features.veio_artifact_workspace import (
    ArtifactWorkspaceStore,
    sanitize_preview,
)


@pytest.fixture()
def store(tmp_path):
    return ArtifactWorkspaceStore(tmp_path / 'artifacts')


@pytest.fixture()
def artifact(store):
    return store.create_artifact('تقرير', kind='markdown', content='سطر أول\nسطر ثانٍ')


def test_versions_appended_and_restorable(store, artifact):
    store.update_artifact(artifact['id'], 'سطر أول معدل\nسطر ثانٍ\nسطر ثالث',
                          expected_version=1, note='تحديث')
    restored = store.restore_version(artifact['id'], 1, expected_version=2)
    assert restored['current_version'] == 3
    final = store.get_artifact(artifact['id'], include_content=True)
    assert 'سطر أول\nسطر ثانٍ' in final['content']


def test_compare_versions_reports_added_removed(store, artifact):
    store.update_artifact(artifact['id'], 'سطر أول معدل\nسطر ثانٍ\nإضافة جديدة',
                          expected_version=1)
    result = store.compare_versions(artifact['id'], 1, 2)
    assert result['identical'] is False
    assert result['changed'] is True
    assert result['added_lines'] >= 1
    assert result['removed_lines'] >= 1


def test_compare_identical_versions(store, artifact):
    result = store.compare_versions(artifact['id'], 1, 1)
    assert result['identical'] is True
    assert result['changed'] is False


def test_export_creates_real_file_and_refuses_overwrite(store, artifact, tmp_path):
    target = tmp_path / 'exported' / 'report.md'
    result = store.export_artifact(artifact['id'], target)
    assert target.exists()
    assert target.read_text(encoding='utf-8').startswith('سطر أول')
    assert result['bytes'] > 0
    with pytest.raises(Exception, match='موجود بالفعل'):
        store.export_artifact(artifact['id'], target)


def test_export_with_overwrite_flag_replaces(store, artifact, tmp_path):
    target = tmp_path / 'report.md'
    target.write_text('قديم', encoding='utf-8')
    store.export_artifact(artifact['id'], target, overwrite=True)
    assert 'سطر أول' in target.read_text(encoding='utf-8')


def test_export_specific_version(store, artifact, tmp_path):
    store.update_artifact(artifact['id'], 'نسخة جديدة كليًا', expected_version=1)
    target = tmp_path / 'v1.md'
    result = store.export_artifact(artifact['id'], target, version=1)
    assert result['version'] == 1
    assert 'سطر أول' in target.read_text(encoding='utf-8')


# ------------------------------------------------------------ المعاينة الآمنة
def test_sanitize_strips_scripts_and_iframes():
    dirty = '<p>مرحبا</p><script>alert(1)</script><iframe src="evil"></iframe>'
    clean = sanitize_preview(dirty, 'html')
    assert '<script' not in clean and 'alert' not in clean
    assert '<iframe' not in clean
    assert 'مرحبا' in clean


def test_sanitize_strips_event_handlers_and_js_urls():
    dirty = '<img src="x" onerror="alert(1)"><a href="javascript:evil()">رابط</a>'
    clean = sanitize_preview(dirty, 'html')
    assert 'onerror' not in clean
    assert 'javascript:' not in clean


def test_sanitize_svg_is_inert():
    dirty = '<svg><script>alert(1)</script><rect onload="evil()" width="10"/></svg>'
    clean = sanitize_preview(dirty, 'svg')
    assert '<script' not in clean and 'alert' not in clean
    assert 'onload' not in clean
    assert '<rect' in clean and '<svg' in clean


def test_non_html_kinds_are_escaped_text():
    raw = '<b>ليس HTML</b> & <script>'
    clean = sanitize_preview(raw, 'markdown')
    assert '<script>' not in clean
    assert '&lt;script&gt;' in clean


# ------------------------------------------------------------ أدوات الوكيل
def _build_tools(tmp_path, artifact):
    from loky_agent_loop import Tool as ToolAgentTool
    from modules.core.features.veio_project_workspace import ProjectWorkspaceStore
    from modules.services.workspace_agent_tools import build_workspace_tools

    class FakeGate:
        def require(self, *_args, **_kwargs):
            return None

    project_store = ProjectWorkspaceStore(tmp_path / 'projects')
    store = ArtifactWorkspaceStore(tmp_path / 'artifacts')
    tools = build_workspace_tools(
        Tool=ToolAgentTool,
        project_store=project_store,
        artifact_store=store,
        gate=FakeGate(),
        describe_action=lambda name, desc: desc,
        active_session=lambda: {'id': 'session-1'},
        agent_link=lambda path, label: path,
        file_roots=lambda: [],
    )
    return {tool.name: tool for tool in tools}


def test_agent_tools_expose_compare_export_preview(tmp_path, artifact):
    tools = _build_tools(tmp_path, artifact)
    for name in ('compare_workspace_artifact_versions', 'export_workspace_artifact',
                 'preview_workspace_artifact', 'restore_workspace_artifact'):
        assert name in tools, name


def test_agent_preview_tool_returns_sanitized_content(tmp_path):
    from loky_agent_loop import Tool as ToolAgentTool
    from modules.core.features.veio_project_workspace import ProjectWorkspaceStore
    from modules.services.workspace_agent_tools import build_workspace_tools

    class FakeGate:
        def require(self, *_args, **_kwargs):
            return None

    store = ArtifactWorkspaceStore(tmp_path / 'artifacts2')
    html_artifact = store.create_artifact('صفحة', kind='html',
                                          content='<p>محتوى</p><script>evil()</script>')
    tools = build_workspace_tools(
        Tool=ToolAgentTool,
        project_store=ProjectWorkspaceStore(tmp_path / 'projects2'),
        artifact_store=store,
        gate=FakeGate(),
        describe_action=lambda name, desc: desc,
        active_session=lambda: {'id': 'session-1'},
        agent_link=lambda path, label: path,
        file_roots=lambda: [],
    )
    by_name = {tool.name: tool for tool in tools}
    raw = by_name['preview_workspace_artifact'].fn({'artifact_id': html_artifact['id']})
    data = json.loads(raw)
    assert 'evil' not in data['preview_html']
    assert 'محتوى' in data['preview_html']
    assert data['kind'] == 'html' and data['version'] == 1


def test_sanitize_strips_base_form_and_data_html_urls():
    dirty = '<base href="https://evil.com"><form action="steal"></form><a href="data:text/html,<script>evil()</script>">رابط</a>'
    clean = sanitize_preview(dirty, 'html')
    assert '<base' not in clean and '<form' not in clean
    assert 'data:text/html' not in clean and 'evil' not in clean.lower()


def test_export_refuses_system_paths_disk_root_and_store_root(tmp_path, monkeypatch):
    from pathlib import Path as _Path
    import pytest as _pytest
    from modules.core.features.veio_artifact_workspace import (
        ArtifactWorkspaceError, ArtifactWorkspaceStore, _ensure_safe_export_target,
    )

    store = ArtifactWorkspaceStore(tmp_path / 'store')
    art = store.create_artifact('مستند', kind='text', content='نص')

    def refused(path):
        with _pytest.raises(ArtifactWorkspaceError):
            store.export_artifact(art['id'], path)

    refused('/etc/evil')
    refused('/usr/bin/evil')
    refused('/var/lib/evil')
    refused('C:\\Windows\\System32\\evil.txt')
    refused('C:\\Windows\\evil.txt')
    refused('C:\\Program Files\\evil.txt')
    refused(str(tmp_path.drive + '\\'))
    refused('/')
    refused(str(tmp_path / 'store'))

    out = tmp_path / 'exports'
    out.mkdir(exist_ok=True)
    result = store.export_artifact(art['id'], out / 'out.txt')
    assert _Path(result['path']).exists()
