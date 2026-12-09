from __future__ import annotations

import io
import json
import stat
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_extensions import ExtensionError, ExtensionManager  # noqa: E402
from loky_skills import SkillRegistry  # noqa: E402


def _skill_zip(*, extra_files=None, malicious_path=False, symlink=False):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "repo-main/skills/demo-skill/SKILL.md",
            "---\nname: demo-skill\ndescription: A safe example skill for VEIO.\n---\n\n"
            "Use this guidance for a focused task.\n",
        )
        archive.writestr(
            "repo-main/skills/demo-skill/scripts/example.py",
            "raise RuntimeError('This script must remain inert')\n",
        )
        if extra_files:
            for name, value in extra_files.items():
                archive.writestr(name, value)
        if malicious_path:
            archive.writestr("repo-main/skills/demo-skill/../../escape.txt", "outside")
        if symlink:
            info = zipfile.ZipInfo("repo-main/skills/demo-skill/scripts/link.py")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, "target.py")
    return buffer.getvalue()


class _FakeResponse:
    def __init__(self, payload, url, status=200):
        self.content = payload
        self.url = url
        self.status_code = status
        self.headers = {"Content-Length": str(len(payload))}

    def iter_content(self, chunk_size=65536):
        yield self.content


class _FakeSession:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return _FakeResponse(self.payload, url)


class _FakeHub:
    def __init__(self):
        self.reload_count = 0

    def reload_custom_config(self):
        self.reload_count += 1


def _manager(tmp_path, payload=None, env=None):
    root = tmp_path / "user-skills"
    registry = SkillRegistry(user_roots=[root])
    session = _FakeSession(payload or _skill_zip())
    hub = _FakeHub()
    manager = ExtensionManager(
        skills_root=root,
        skill_registry=registry,
        integrations_path=tmp_path / "integrations.json",
        integration_hub=hub,
        env=env or {},
        http_session=session,
    )
    return manager, registry, hub, session


def test_github_source_requires_trusted_https_github_origin():
    with pytest.raises(ExtensionError):
        ExtensionManager._parse_github_source("http://github.com/acme/skills")
    with pytest.raises(ExtensionError):
        ExtensionManager._parse_github_source("https://evil.example/acme/skills")
    with pytest.raises(ExtensionError):
        ExtensionManager._parse_github_source("https://user:pass@github.com/acme/skills")
    assert ExtensionManager._parse_github_source(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    ) == ("acme", "skills", "main", "skills/demo-skill")


def test_preview_and_install_skill_without_executing_scripts(tmp_path):
    manager, registry, _, session = _manager(tmp_path)
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    assert preview.name == "demo-skill"
    assert preview.audit["status"] == "completed"
    assert any(path == "scripts/example.py" for path, _ in preview.files)
    assert len(session.calls) == 1

    result = manager.install_skill_preview(preview)
    installed = tmp_path / "user-skills" / "demo-skill"
    assert result["name"] == "demo-skill"
    assert (installed / "SKILL.md").is_file()
    assert (installed / "scripts" / "example.py").is_file()
    assert "demo-skill" in {row["name"] for row in registry.list_skills()}
    assert json.loads((installed / ".veio-extension.json").read_text(encoding="utf-8"))["repository"] == "acme/skills"


def test_install_never_overwrites_existing_user_skill(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    manager.install_skill_preview(preview)
    preview_again = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    with pytest.raises(ExtensionError, match="مثبتة بالفعل|موجود بالفعل"):
        manager.install_skill_preview(preview_again)


def test_uninstall_only_removes_user_installed_skill(tmp_path):
    manager, registry, _, _ = _manager(tmp_path)
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    manager.install_skill_preview(preview)
    assert manager.uninstall_skill("demo-skill") is True
    registry.refresh()
    assert "demo-skill" not in {row["name"] for row in registry.list_skills()}


def test_zip_path_traversal_is_rejected(tmp_path):
    manager, _, _, _ = _manager(tmp_path, _skill_zip(malicious_path=True))
    with pytest.raises(ExtensionError, match="مسار|خارج"):
        manager.preview_skill_from_github(
            "https://github.com/acme/skills/tree/main/skills/demo-skill"
        )


def test_zip_symlink_is_rejected(tmp_path):
    manager, _, _, _ = _manager(tmp_path, _skill_zip(symlink=True))
    with pytest.raises(ExtensionError, match="رمزي"):
        manager.preview_skill_from_github(
            "https://github.com/acme/skills/tree/main/skills/demo-skill"
        )


def test_repo_with_multiple_skills_requires_explicit_subfolder(tmp_path):
    payload = _skill_zip(extra_files={
        "repo-main/skills/other-skill/SKILL.md":
            "---\nname: other-skill\ndescription: Another skill.\n---\n\nInstructions.\n"
    })
    manager, _, _, _ = _manager(tmp_path, payload)
    with pytest.raises(ExtensionError, match="أكثر من مهارة"):
        manager.preview_skill_from_github("https://github.com/acme/skills/tree/main")
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    assert preview.name == "demo-skill"


def test_mcp_server_add_remove_preserves_other_integrations_and_secrets(tmp_path):
    manager, _, hub, _ = _manager(tmp_path, env={})
    path = tmp_path / "integrations.json"
    path.write_text(json.dumps({"agents": [{"name": "helper", "card_url": "https://example.com/.well-known/agent-card.json"}],
                                "custom": {"keep": True}}), encoding="utf-8")
    manager.add_mcp_server(
        name="my_docs",
        label="My Docs",
        url="https://mcp.example.com/mcp",
        key_env="MY_DOCS_TOKEN",
        key_header="Authorization",
        key_prefix="Bearer ",
    )
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["agents"][0]["name"] == "helper"
    assert saved["custom"]["keep"] is True
    assert saved["servers"][0]["key_env"] == "MY_DOCS_TOKEN"
    assert "MY_DOCS_SECRET_VALUE" not in path.read_text(encoding="utf-8")
    assert manager.list_mcp_servers()[0]["configured"] is False
    assert hub.reload_count == 1
    manager.remove_mcp_server("my_docs")
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["servers"] == []
    assert saved["agents"][0]["name"] == "helper"
    assert hub.reload_count == 2


def test_mcp_server_validation_rejects_remote_http_and_reserved_headers(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    with pytest.raises(ExtensionError):
        manager.add_mcp_server("my_docs", "http://remote.example.com/mcp")
    with pytest.raises(ExtensionError):
        manager.add_mcp_server(
            "my_docs", "https://mcp.example.com/mcp", key_header="Host"
        )
    with pytest.raises(ExtensionError):
        manager.add_mcp_server("context7", "https://mcp.example.com/mcp")


def test_mcp_server_configuration_does_not_connect_on_add(tmp_path):
    manager, _, hub, session = _manager(tmp_path)
    manager.add_mcp_server("my_docs", "https://mcp.example.com/mcp")
    assert hub.reload_count == 1
    assert session.calls == []


def test_integration_hub_reload_refreshes_custom_mcp_definitions(tmp_path):
    from luna_integrations import IntegrationHub

    config = tmp_path / "integrations.json"
    config.write_text(
        json.dumps({
            "servers": [{
                "name": "my_docs",
                "label": "My Docs",
                "url": "https://mcp.example.com/mcp",
                "key_env": "",
                "key_header": "Authorization",
                "key_prefix": "Bearer ",
            }],
            "agents": [],
        }),
        encoding="utf-8",
    )
    hub = IntegrationHub(custom_path=config)
    try:
        assert "my_docs" in hub.specs
        assert "context7" in hub.specs
        config.write_text(json.dumps({"servers": [], "agents": []}), encoding="utf-8")
        hub.reload_custom_config()
        assert "my_docs" not in hub.specs
        assert "context7" in hub.specs
    finally:
        hub.close()
