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


def _skill_zip(*, extra_files=None, malicious_path=False, symlink=False, skill_body="Use this guidance for a focused task.\n"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "repo-main/skills/demo-skill/SKILL.md",
            "---\nname: demo-skill\ndescription: A safe example skill for VEIO.\n---\n\n"
            + skill_body,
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


def test_preview_and_install_skill_from_local_zip(tmp_path):
    manager, registry, _, _ = _manager(tmp_path)
    archive_path = tmp_path / "demo-skill.zip"
    archive_path.write_bytes(_skill_zip(extra_files={
        "repo-main/skills/demo-skill/references/guide.md": "Reference guidance.\n",
        "repo-main/skills/demo-skill/.env": "SECRET=must-not-import\n",
    }))

    preview = manager.preview_skill_from_archive(archive_path)
    assert preview.name == "demo-skill"
    assert preview.source_kind == "local"
    assert preview.owner == "local"
    assert {name for name, _ in preview.files} >= {
        "SKILL.md", "scripts/example.py", "references/guide.md"
    }
    assert ".env" not in {name for name, _ in preview.files}
    assert preview.audit["status"] == "completed"

    result = manager.install_skill_preview(preview)
    installed = tmp_path / "user-skills" / "demo-skill"
    assert result["name"] == "demo-skill"
    assert (installed / "SKILL.md").is_file()
    assert (installed / "scripts" / "example.py").is_file()
    assert "demo-skill" in {row["name"] for row in registry.list_skills()}
    row = next(item for item in manager.list_installed_skills() if item["name"] == "demo-skill")
    assert row["source_kind"] == "local"
    assert row["can_update"] is False
    with pytest.raises(ExtensionError, match="مستوردة من الجهاز"):
        manager.update_installed_skill("demo-skill")


def test_preview_and_install_skill_from_local_directory(tmp_path):
    manager, registry, _, _ = _manager(tmp_path)
    skill_dir = tmp_path / "local-research"
    (skill_dir / "references").mkdir(parents=True)
    (skill_dir / "scripts").mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: local-research\ndescription: A locally imported research skill.\n---\n\n"
        "Use this guidance for research tasks.\n",
        encoding="utf-8",
    )
    (skill_dir / "references" / "sources.md").write_text("Read source notes.\n", encoding="utf-8")
    (skill_dir / "scripts" / "helper.py").write_text(
        "raise RuntimeError('Must stay inert')\n", encoding="utf-8"
    )
    (skill_dir / "payload.exe").write_bytes(b"\x00\x01\x02")

    preview = manager.preview_skill_from_directory(skill_dir)
    assert preview.name == "local-research"
    assert preview.source_kind == "local"
    assert {name for name, _ in preview.files} == {
        "SKILL.md", "references/sources.md", "scripts/helper.py"
    }
    result = manager.install_skill_preview(preview)
    installed = tmp_path / "user-skills" / "local-research"
    assert result["name"] == "local-research"
    assert (installed / "references" / "sources.md").is_file()
    assert (installed / "scripts" / "helper.py").is_file()
    assert "local-research" in {row["name"] for row in registry.list_skills()}


def test_local_skill_zip_rejects_multiple_skills_and_traversal(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    multi_path = tmp_path / "multiple.zip"
    multi_path.write_bytes(_skill_zip(extra_files={
        "repo-main/skills/another-skill/SKILL.md":
            "---\nname: another-skill\ndescription: Another local skill.\n---\n\nInstructions.\n"
    }))
    with pytest.raises(ExtensionError, match="مهارة واحدة فقط"):
        manager.preview_skill_from_archive(multi_path)

    malicious_path = tmp_path / "malicious.zip"
    malicious_path.write_bytes(_skill_zip(malicious_path=True))
    with pytest.raises(ExtensionError, match="مسار|خارج"):
        manager.preview_skill_from_archive(malicious_path)


def _claude_plugins_repository_zip():
    base = _claude_plugin_zip()
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(base), "r") as source, zipfile.ZipFile(
        output, "w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        for info in source.infolist():
            name = info.filename
            if name.startswith("example-plugin/"):
                relative = name[len("example-plugin/"):]
                archive.writestr(
                    "repo-main/plugins/example-plugin/" + relative,
                    source.read(info),
                )
        archive.writestr(
            "repo-main/plugins/another-plugin/.claude-plugin/plugin.json",
            '{"name":"another-plugin","description":"A different plugin."}',
        )
    return output.getvalue()


def _claude_plugin_zip():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "example-plugin/.claude-plugin/plugin.json",
            json.dumps({
                "name": "example-plugin",
                "description": "A Claude Code plugin used for adapter tests.",
                "version": "2.1.0",
                "author": {"name": "Example Author"},
                "hooks": {"SessionStart": [{"hooks": []}]},
            }),
        )
        archive.writestr(
            "example-plugin/skills/example-skill/SKILL.md",
            "---\nname: example-skill\ndescription: A useful Claude skill.\n"
            "version: 1.0.0\nallowed-tools: [Read, Glob, Bash]\n---\n\n"
            "# Example skill\n\nUse this guidance for the task.\n",
        )
        archive.writestr(
            "example-plugin/skills/example-skill/references/guide.md",
            "Reference information.\n",
        )
        archive.writestr(
            "example-plugin/LICENSE.md",
            "Example Plugin License.\n",
        )
        archive.writestr(
            "example-plugin/commands/example-command.md",
            "---\ndescription: A user-invoked command.\n"
            "argument-hint: <target>\nallowed-tools: [Read, Bash]\n---\n\n"
            "# Example command\n\nHandle this request: $ARGUMENTS\n",
        )
        archive.writestr(
            "example-plugin/agents/reviewer.md",
            "---\nname: reviewer\ndescription: Review a change.\n"
            "tools: [Read, Grep]\nmodel: sonnet\n---\n\n"
            "# Reviewer\n\nReview the supplied change carefully.\n",
        )
        archive.writestr(
            "example-plugin/.mcp.json",
            json.dumps({
                "example-server": {
                    "type": "http",
                    "url": "https://mcp.example.test/api?api_key=do-not-display",
                    "headers": {"Authorization": "Bearer do-not-display"},
                    "env": {"API_TOKEN": "do-not-display"},
                }
            }),
        )
        archive.writestr(
            "example-plugin/hooks/hooks.json",
            json.dumps({
                "hooks": {
                    "PreToolUse": [{
                        "matcher": "Write",
                        "hooks": [{"type": "command", "command": "hooks/scripts/check.sh"}],
                    }]
                }
            }),
        )
        archive.writestr(
            "example-plugin/hooks/scripts/check.sh",
            "echo this hook must remain inert\n",
        )
    return buffer.getvalue()


def test_claude_plugin_preview_converts_skills_commands_and_agents_without_granting_tools(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    archive_path = tmp_path / "example-plugin.zip"
    archive_path.write_bytes(_claude_plugin_zip())

    preview = manager.preview_claude_plugin_from_archive(archive_path)
    assert preview.name == "example-plugin"
    assert preview.version == "2.1.0"
    assert preview.author == "Example Author"
    assert sum(item.source_kind == "claude_skill" for item in preview.skills) == 1
    assert preview.commands_converted == 1
    assert preview.agents_converted == 1
    assert {item.name for item in preview.skills} == {
        "example-plugin-skill-example-skill",
        "example-plugin-command-example-command",
        "example-plugin-agent-reviewer",
    }

    converted_skill = next(item for item in preview.skills if item.source_kind == "claude_skill")
    skill_files = dict(converted_skill.files)
    manifest = skill_files["SKILL.md"].decode("utf-8")
    assert "allowed-tools: Read Glob Bash" in manifest
    assert "\nversion:" not in manifest.split("---", 2)[1]
    assert "references/guide.md" in skill_files
    assert "license.md" in skill_files

    converted_command = next(item for item in preview.skills if item.source_kind == "claude_command")
    command_body = dict(converted_command.files)["SKILL.md"].decode("utf-8")
    assert "لا يتحول إلى أمر Slash قابل للتنفيذ" in command_body
    assert "$ARGUMENTS" in command_body

    converted_agent = next(item for item in preview.skills if item.source_kind == "claude_agent")
    agent_body = dict(converted_agent.files)["SKILL.md"].decode("utf-8")
    assert "لا ينشئ عملية Agent معزولة" in agent_body

    assert preview.hook_events == ("PreToolUse", "SessionStart")
    assert len(preview.mcp_servers) == 1
    server = preview.mcp_servers[0]
    assert server["endpoint"] == "https://mcp.example.test"
    assert server["environment_variables"] == ["API_TOKEN"]
    assert "do-not-display" not in json.dumps(preview.mcp_servers)
    assert any("Hooks" in item for item in preview.unsupported_components)
    assert any("MCP" in item for item in preview.unsupported_components)


def test_claude_plugin_with_commands_only_is_still_convertible(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "commands-only/.claude-plugin/plugin.json",
            '{"name":"commands-only","description":"Commands only plugin."}',
        )
        archive.writestr(
            "commands-only/commands/prepare.md",
            "---\ndescription: Prepare a task.\n---\n\n# Prepare\n\nPrepare the requested task.\n",
        )
    archive_path = tmp_path / "commands-only.zip"
    archive_path.write_bytes(buffer.getvalue())

    preview = manager.preview_claude_plugin_from_archive(archive_path)
    assert preview.name == "commands-only"
    assert preview.commands_converted == 1
    assert len(preview.skills) == 1
    assert preview.skills[0].source_kind == "claude_command"


def test_claude_plugin_can_be_previewed_directly_from_github_folder(tmp_path, monkeypatch):
    manager, _, _, _ = _manager(tmp_path)
    archive_bytes = _claude_plugins_repository_zip()
    monkeypatch.setattr(manager, "_default_branch", lambda owner, repository: "main")
    monkeypatch.setattr(manager, "_resolve_commit_sha", lambda owner, repository, revision: "a" * 40)
    monkeypatch.setattr(manager, "_download_archive", lambda owner, repository, revision: archive_bytes)

    source = "https://github.com/acme/plugins/tree/main/plugins/example-plugin"
    preview = manager.preview_claude_plugin_from_github(source)
    assert preview.name == "example-plugin"
    assert preview.source_url == source
    assert preview.revision == "main"
    assert preview.commit_sha == "a" * 40
    assert preview.commands_converted == 1
    assert preview.agents_converted == 1
    assert len(preview.skills) == 3

    installed = manager.install_claude_plugin_preview(preview)
    assert installed["installed_count"] == 3
    first_folder = tmp_path / "user-skills" / "example-plugin-skill-example-skill"
    metadata = json.loads((first_folder / ".veio-extension.json").read_text(encoding="utf-8"))
    assert metadata["source"] == source
    assert metadata["revision"] == "main"
    assert metadata["commit_sha"] == "a" * 40
    installed_row = next(
        item for item in manager.list_installed_skills()
        if item["name"] == "example-plugin-skill-example-skill"
    )
    assert installed_row["can_update"] is False

    with pytest.raises(ExtensionError, match="رابط مجلد الإضافة المحدد"):
        manager.preview_claude_plugin_from_github("https://github.com/acme/plugins")


def test_claude_plugin_folder_import_uses_same_safe_preview(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    root = tmp_path / "folder-plugin"
    (root / ".claude-plugin").mkdir(parents=True)
    (root / "skills" / "folder-skill").mkdir(parents=True)
    (root / ".claude-plugin" / "plugin.json").write_text(
        '{"name":"folder-plugin","description":"Folder import test."}',
        encoding="utf-8",
    )
    (root / "skills" / "folder-skill" / "SKILL.md").write_text(
        "---\nname: folder-skill\ndescription: Imported from a Claude plugin folder.\n---\n\n"
        "Use this guidance.\n",
        encoding="utf-8",
    )
    preview = manager.preview_claude_plugin_from_directory(root)
    assert preview.name == "folder-plugin"
    assert len(preview.skills) == 1
    assert preview.skills[0].name == "folder-plugin-skill-folder-skill"


def test_single_local_skill_manifest_can_be_previewed_and_installed(tmp_path):
    manager, registry, _, _ = _manager(tmp_path)
    folder = tmp_path / "downloads"
    folder.mkdir()
    manifest = folder / "SKILL.md"
    manifest.write_text(
        "---\nname: standalone-skill\ndescription: A directly selected local skill.\n---\n\n"
        "Instructions for VEIO.\n",
        encoding="utf-8",
    )
    preview = manager.preview_skill_from_manifest(manifest)
    assert preview.name == "standalone-skill"
    manager.install_skill_preview(preview)
    assert "standalone-skill" in {item["name"] for item in registry.list_skills()}


def test_claude_plugin_install_adds_guidance_only_and_keeps_hooks_and_mcp_inert(tmp_path):
    manager, registry, _, _ = _manager(tmp_path)
    archive_path = tmp_path / "example-plugin.zip"
    archive_path.write_bytes(_claude_plugin_zip())
    preview = manager.preview_claude_plugin_from_archive(archive_path)

    result = manager.install_claude_plugin_preview(preview)
    assert result["installed_count"] == 3
    assert set(result["skills"]) == {
        "example-plugin-skill-example-skill",
        "example-plugin-command-example-command",
        "example-plugin-agent-reviewer",
    }
    installed = {row["name"] for row in registry.list_skills()}
    assert set(result["skills"]) <= installed
    for name in result["skills"]:
        folder = tmp_path / "user-skills" / name
        metadata = json.loads((folder / ".veio-extension.json").read_text(encoding="utf-8"))
        assert metadata["repository"] == "claude-plugin/example-plugin"
        assert metadata["source_kind"].startswith("claude_")
        assert metadata["revision"] == "local"
        assert metadata["commit_sha"] is None
    assert (tmp_path / "user-skills" / "example-plugin-skill-example-skill" / "license.md").is_file()
    assert not (tmp_path / "user-skills" / "example-plugin" / "hooks").exists()
    assert "لم يتم تشغيل" in result["message"]


def test_claude_plugin_zip_rejects_symlink_and_multiple_plugin_manifests(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    symlink_buffer = io.BytesIO()
    with zipfile.ZipFile(symlink_buffer, "w") as archive:
        info = zipfile.ZipInfo("plugin/.claude-plugin/plugin.json")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, "target.json")
    symlink_path = tmp_path / "symlink-plugin.zip"
    symlink_path.write_bytes(symlink_buffer.getvalue())
    with pytest.raises(ExtensionError, match="رابطًا رمزيًا"):
        manager.preview_claude_plugin_from_archive(symlink_path)

    multi_buffer = io.BytesIO()
    with zipfile.ZipFile(multi_buffer, "w") as archive:
        archive.writestr("one/.claude-plugin/plugin.json", '{"name":"one"}')
        archive.writestr("two/.claude-plugin/plugin.json", '{"name":"two"}')
    multi_path = tmp_path / "multiple-plugins.zip"
    multi_path.write_bytes(multi_buffer.getvalue())
    with pytest.raises(ExtensionError, match="أكثر من Claude Plugin"):
        manager.preview_claude_plugin_from_archive(multi_path)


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


def test_skill_provenance_records_exact_commit_sha(tmp_path):
    class _RoutingSession:
        def __init__(self, commit_sha, archive_bytes):
            self.commit_sha = commit_sha
            self.archive_bytes = archive_bytes
            self.calls = []

        def get(self, url, **kwargs):
            self.calls.append((url, kwargs))
            if url.startswith("https://api.github.com/"):
                return _JsonResponse({"sha": self.commit_sha}, url)
            return _FakeResponse(self.archive_bytes, url)

    commit_sha = "b" * 40
    session = _RoutingSession(commit_sha, _skill_zip())
    manager, _, _, _ = _manager(tmp_path)
    manager.http_session = session

    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    assert preview.commit_sha == commit_sha
    assert "api.github.com" in session.calls[0][0]
    assert session.calls[1][0].endswith(f"/zip/{commit_sha}")

    manager.install_skill_preview(preview)
    installed = tmp_path / "user-skills" / "demo-skill"
    metadata = json.loads((installed / ".veio-extension.json").read_text(encoding="utf-8"))
    assert metadata["commit_sha"] == commit_sha


def test_preview_and_install_skill_without_executing_scripts(tmp_path):
    manager, registry, _, session = _manager(tmp_path)
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    assert preview.name == "demo-skill"
    assert preview.audit["status"] == "completed"
    assert any(path == "scripts/example.py" for path, _ in preview.files)
    assert preview.commit_sha is None
    assert len(session.calls) == 2
    assert "api.github.com" in session.calls[0][0]
    assert "codeload.github.com" in session.calls[1][0]

    result = manager.install_skill_preview(preview)
    installed = tmp_path / "user-skills" / "demo-skill"
    assert result["name"] == "demo-skill"
    assert (installed / "SKILL.md").is_file()
    assert (installed / "scripts" / "example.py").is_file()
    assert "demo-skill" in {row["name"] for row in registry.list_skills()}
    assert json.loads((installed / ".veio-extension.json").read_text(encoding="utf-8"))["repository"] == "acme/skills"


def test_nested_skill_install_preserves_repository_root_license_and_notice(tmp_path):
    license_text = "MIT License\nCopyright (c) Example\n"
    notice_text = "Upstream notices are retained.\n"
    manager, _, _, _ = _manager(
        tmp_path,
        _skill_zip(extra_files={
            "repo-main/LICENSE": license_text,
            "repo-main/NOTICE.txt": notice_text,
            "repo-main/README.md": "Repository README should not be copied into a nested skill.\n",
        }),
    )
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    preview_files = dict(preview.files)
    assert preview_files["LICENSE"].decode("utf-8") == license_text
    assert preview_files["NOTICE.txt"].decode("utf-8") == notice_text
    assert "README.md" not in preview_files

    manager.install_skill_preview(preview)
    installed = tmp_path / "user-skills" / "demo-skill"
    assert (installed / "LICENSE").read_text(encoding="utf-8") == license_text
    assert (installed / "NOTICE.txt").read_text(encoding="utf-8") == notice_text
    assert (installed / ".veio-extension.json").is_file()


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
    manager.set_skill_favorite("demo-skill", True)
    manager.set_skill_rating("demo-skill", 4)
    assert manager.uninstall_skill("demo-skill") is True
    registry.refresh()
    assert "demo-skill" not in {row["name"] for row in registry.list_skills()}
    assert manager.get_skill_preferences("demo-skill") == {"favorite": False, "rating": None}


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


def test_mcp_server_supports_oauth_pkce_configuration_without_persisting_secrets(tmp_path):
    manager, _, hub, _ = _manager(tmp_path, env={})
    path = tmp_path / "integrations.json"

    saved = manager.add_mcp_server(
        name="notion",
        label="Notion OAuth",
        url="https://mcp.notion.com/mcp",
        oauth_enabled=True,
        oauth_auth_method="none",
    )

    document = json.loads(path.read_text(encoding="utf-8"))
    row = document["servers"][0]
    assert saved["name"] == "notion"
    assert row["oauth_enabled"] is True
    assert row["oauth_auth_method"] == "none"
    assert row["oauth_client_id_env"] == ""
    assert row["oauth_client_secret_env"] == ""
    assert "secret value" not in path.read_text(encoding="utf-8")
    assert manager.list_mcp_servers()[0]["oauth_enabled"] is True
    assert manager.list_mcp_servers()[0]["oauth_session_saved"] is False

    manager.add_mcp_server(
        name="todoist",
        label="Todoist",
        url="https://ai.todoist.net/mcp",
        oauth_enabled=True,
        oauth_auth_method="none",
    )
    todoist = next(row for row in manager.list_mcp_servers() if row["name"] == "todoist")
    assert todoist["oauth_enabled"] is True
    assert todoist["oauth_client_id_env"] == ""
    assert todoist["configured"] is True
    assert todoist["oauth_session_saved"] is False
    assert hub.reload_count == 2


def test_mcp_server_oauth_configuration_rejects_mixed_or_incomplete_credentials(tmp_path):
    manager, _, _, _ = _manager(tmp_path)

    with pytest.raises(ExtensionError, match="OAuth أو مفتاح API"):
        manager.add_mcp_server(
            "mixed_oauth", "https://mcp.example.com/mcp",
            key_env="SERVICE_TOKEN", oauth_enabled=True,
        )

    with pytest.raises(ExtensionError, match="يتطلب متغير OAuth client ID"):
        manager.add_mcp_server(
            "orphan_secret", "https://mcp.example.com/mcp",
            oauth_enabled=True,
            oauth_client_secret_env="SERVICE_CLIENT_SECRET",
            oauth_auth_method="client_secret_post",
        )

    with pytest.raises(ExtensionError, match="تتطلب متغير client secret"):
        manager.add_mcp_server(
            "missing_secret", "https://mcp.example.com/mcp",
            oauth_enabled=True,
            oauth_client_id_env="SERVICE_CLIENT_ID",
            oauth_auth_method="client_secret_basic",
        )

    with pytest.raises(ExtensionError, match="لا يمكن استخدام Client Secret"):
        manager.add_mcp_server(
            "public_with_secret", "https://mcp.example.com/mcp",
            oauth_enabled=True,
            oauth_client_id_env="SERVICE_CLIENT_ID",
            oauth_client_secret_env="SERVICE_CLIENT_SECRET",
            oauth_auth_method="none",
        )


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


@pytest.mark.parametrize(
    ("name", "url", "key_env", "key_prefix"),
    [
        ("firecrawl", "https://mcp.firecrawl.dev/v2/mcp", "", "Bearer "),
        ("outlook_personal", "http://127.0.0.1:8000/mcp", "VEIO_OUTLOOK_MCP_HTTP_TOKEN", "Bearer "),
        ("supabase_local", "http://127.0.0.1:54321/mcp", "", "Bearer "),
        ("figma_desktop", "http://127.0.0.1:3845/mcp", "", "Bearer "),
        ("linear", "https://mcp.linear.app/mcp/readonly", "VEIO_LINEAR_READONLY_TOKEN", "Bearer "),
        ("atlassian", "https://mcp.atlassian.com/v2/mcp", "VEIO_ATLASSIAN_BASIC_TOKEN", "Basic "),
        ("discord_local", "http://127.0.0.1:8085/mcp", "", "Bearer "),
        ("telegram_local", "http://127.0.0.1:3002/mcp", "VEIO_TELEGRAM_HTTP_TOKEN", "Bearer "),
        ("n8n", "http://127.0.0.1:5678/mcp-server/http", "VEIO_N8N_MCP_TOKEN", "Bearer "),
    ],
)
def test_marketplace_mcp_templates_validate_and_save_without_network(
    tmp_path, name, url, key_env, key_prefix
):
    manager, _, hub, session = _manager(tmp_path, env={})
    saved = manager.add_mcp_server(
        name=name,
        label=name,
        url=url,
        key_env=key_env,
        key_prefix=key_prefix,
    )

    assert saved["name"] == name
    assert saved["key_prefix"] == key_prefix
    assert any(row["name"] == name and row["url"] == url for row in manager.list_mcp_servers())
    assert hub.reload_count == 1
    assert session.calls == []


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


class _JsonResponse:
    def __init__(self, payload, url, status=200):
        self.payload = payload
        self.url = url
        self.status_code = status
        self.headers = {}

    def json(self):
        return self.payload


class _ApiSession:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return _JsonResponse(self.payload, url)


class _ApiSequenceSession:
    def __init__(self, *payloads):
        self.payloads = list(payloads)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if not self.payloads:
            raise AssertionError("Unexpected extra API request in test.")
        return _JsonResponse(self.payloads.pop(0), url)


def test_skill_favorites_ratings_and_categories_persist_locally(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    manager.install_skill_preview(preview)

    assert manager.set_skill_favorite("demo-skill", True) is True
    assert manager.set_skill_rating("demo-skill", 5) == 5
    preferences = manager.get_skill_preferences("demo-skill")
    assert preferences == {"favorite": True, "rating": 5}

    rows = manager.list_installed_skills()
    row = next(item for item in rows if item["name"] == "demo-skill")
    assert row["favorite"] is True
    assert row["rating"] == 5
    assert row["category"] == "other"
    assert ExtensionManager._category_for_skill("python-helper", "Writes software code") == "development"

    # A fresh manager instance reads the same user preference file.
    second = ExtensionManager(
        skills_root=tmp_path / "user-skills",
        skill_registry=SkillRegistry(user_roots=[tmp_path / "user-skills"]),
        integrations_path=tmp_path / "integrations.json",
    )
    assert second.get_skill_preferences("demo-skill") == {"favorite": True, "rating": 5}


def test_skill_rating_rejects_values_outside_one_to_five(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    with pytest.raises(ExtensionError):
        manager.set_skill_rating("demo-skill", 0)
    with pytest.raises(ExtensionError):
        manager.set_skill_rating("demo-skill", 6)
    with pytest.raises(ExtensionError):
        manager.set_skill_rating("demo-skill", True)


def test_search_github_skill_repositories_returns_validated_repository_metadata(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    session = _ApiSession({
        "items": [{
            "full_name": "acme/awesome-skills",
            "html_url": "https://github.com/acme/awesome-skills",
            "description": "A collection of Agent Skills.",
            "stargazers_count": 1234,
            "default_branch": "main",
            "license": {"spdx_id": "MIT"},
            "updated_at": "2026-12-01T00:00:00Z",
        }]
    })
    manager.http_session = session
    results = manager.search_github_skill_repositories("design")
    assert len(results) == 1
    assert results[0]["full_name"] == "acme/awesome-skills"
    assert results[0]["stars"] == 1234
    assert results[0]["license"] == "MIT"
    assert "design" in session.calls[0][0]


def test_search_github_mcp_repositories_returns_validated_live_server_metadata(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    manager.http_session = _ApiSession({
        "items": [
            {
                "full_name": "acme/linear-mcp-server",
                "html_url": "https://github.com/acme/linear-mcp-server",
                "description": "A Linear Model Context Protocol MCP server.",
                "stargazers_count": 456,
                "default_branch": "main",
                "license": {"spdx_id": "MIT"},
                "updated_at": "2026-12-08T00:00:00Z",
                "archived": False,
            },
            {
                "full_name": "acme/old-mcp-server",
                "html_url": "https://github.com/acme/old-mcp-server",
                "description": "Archived server.",
                "stargazers_count": 9000,
                "default_branch": "main",
                "license": {"spdx_id": "MIT"},
                "archived": True,
            },
            {
                "full_name": "acme/random-tools",
                "html_url": "https://github.com/acme/random-tools",
                "description": "A random toolbox.",
                "stargazers_count": 20,
                "default_branch": "main",
                "license": {"spdx_id": "MIT"},
                "archived": False,
            },
        ]
    })
    rows = manager.search_github_mcp_repositories("linear")
    assert len(rows) == 1
    assert rows[0]["full_name"] == "acme/linear-mcp-server"
    assert rows[0]["stars"] == 456
    assert rows[0]["license"] == "MIT"
    assert "linear%20MCP%20server" in manager.http_session.calls[0][0]

    with pytest.raises(ExtensionError):
        manager.search_github_mcp_repositories("x\ninjection")


def test_repository_tree_discovery_returns_exact_skill_folder_urls(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    manager.http_session = _ApiSequenceSession(
        {"commit": {"tree": {"sha": "a" * 40}}},
        {
        "truncated": False,
        "tree": [
            {"path": "skills/design-review/SKILL.md", "type": "blob"},
            {"path": "skills/research-helper/SKILL.md", "type": "blob"},
            {"path": "README.md", "type": "blob"},
            {"path": "tools/not-a-skill.txt", "type": "blob"},
        ]
        },
    )
    rows = manager.list_repository_skills("https://github.com/acme/skills", revision="main")
    assert [item["name"] for item in rows] == ["design-review", "research-helper"]
    assert rows[0]["url"] == (
        "https://github.com/acme/skills/tree/main/skills/design-review"
    )
    assert len(manager.http_session.calls) == 2
    assert "a" * 40 in manager.http_session.calls[1][0]


def test_update_managed_skill_replaces_files_only_after_preview_and_audit(tmp_path):
    manager, registry, _, _ = _manager(tmp_path)
    source = "https://github.com/acme/skills/tree/main/skills/demo-skill"
    first = manager.preview_skill_from_github(source)
    manager.install_skill_preview(first)

    manager.http_session = _FakeSession(
        _skill_zip(skill_body="Updated guidance from the reviewed upstream revision.\n")
    )
    result = manager.update_installed_skill("demo-skill")
    installed = tmp_path / "user-skills" / "demo-skill"
    assert result["updated"] is True
    assert "Updated guidance" in (installed / "SKILL.md").read_text(encoding="utf-8")
    assert ".veio-extension.json" in [path.name for path in installed.iterdir()]
    assert "demo-skill" in {item["name"] for item in registry.list_skills()}


def test_update_refuses_skills_not_managed_by_veio(tmp_path):
    manager, registry, _, _ = _manager(tmp_path)
    user_root = tmp_path / "user-skills"
    folder = user_root / "manual-skill"
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        "---\nname: manual-skill\ndescription: Installed manually.\n---\n\nInstructions.\n",
        encoding="utf-8",
    )
    registry.refresh()
    with pytest.raises(ExtensionError, match="لم يثبتها|ليست ضمن"):
        manager.update_installed_skill("manual-skill")


def test_update_returns_without_replacing_when_upstream_files_are_unchanged(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    manager.install_skill_preview(preview)
    result = manager.update_installed_skill("demo-skill")
    assert result["updated"] is False
    assert "محدثة بالفعل" in result["message"]


def test_catalog_search_rejects_control_characters_and_oversized_queries(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    with pytest.raises(ExtensionError):
        manager.search_github_skill_repositories("x" * 81)
    with pytest.raises(ExtensionError):
        manager.search_github_skill_repositories("design\ninjection")


def test_update_restores_previous_skill_when_atomic_swap_fails(tmp_path, monkeypatch):
    import loky_extensions as extension_module

    manager, _, _, _ = _manager(tmp_path)
    preview = manager.preview_skill_from_github(
        "https://github.com/acme/skills/tree/main/skills/demo-skill"
    )
    manager.install_skill_preview(preview)
    installed = tmp_path / "user-skills" / "demo-skill"
    original_text = (installed / "SKILL.md").read_text(encoding="utf-8")

    manager.http_session = _FakeSession(
        _skill_zip(skill_body="A newer version that must not replace the current skill.\\n")
    )
    original_replace = extension_module.os.replace
    replace_calls = {"count": 0}

    def fail_second_replace(source, destination):
        replace_calls["count"] += 1
        if replace_calls["count"] == 2:
            raise OSError("simulated second-stage replacement failure")
        return original_replace(source, destination)

    monkeypatch.setattr(extension_module.os, "replace", fail_second_replace)
    with pytest.raises(ExtensionError, match="فشل تحديث"):
        manager.update_installed_skill("demo-skill")

    assert (installed / "SKILL.md").read_text(encoding="utf-8") == original_text
    assert (installed / ".veio-extension.json").is_file()
    assert replace_calls["count"] == 3


def test_marketplace_directory_sources_have_explicit_kind_license_and_github_url():
    sources = ExtensionManager.catalog_sources()
    by_kind = {row["kind"]: row for row in sources}

    expected = {
        "skills", "mcp", "reference", "communication", "learning",
        "google_workspace", "obsidian", "actual_budget", "home_assistant", "mealie",
        "github_native", "firecrawl", "outlook", "supabase_local", "slack", "atlassian",
        "discord", "telegram", "trello", "whatsapp",
        "todoist", "microsoft365", "spotify", "n8n", "health_connect",
        "personal_finance_skills", "everyday_agent_skills",
        "travel_planner",
    }
    assert expected <= set(by_kind)
    assert len(by_kind) == len(sources)

    for row in sources:
        assert row["name"].strip()
        assert row["description"].strip()
        assert row["license"].strip()
        assert row["url"].startswith("https://github.com/")

    assert "Gmail" in by_kind["google_workspace"]["description"]
    assert "read-only" in by_kind["actual_budget"]["description"]
    assert "Local REST API" in by_kind["obsidian"]["description"]
    assert by_kind["home_assistant"]["license"] == "AGPL-3.0"
    assert "STDIO" in by_kind["mealie"]["description"]
    assert "GITHUB_TOKEN" in by_kind["github_native"]["description"]
    assert "Streamable HTTP" in by_kind["firecrawl"]["description"]
    assert "Python 3.10+" in by_kind["outlook"]["description"]
    assert "54321/mcp" in by_kind["supabase_local"]["description"]
    assert "ست مهارات" in by_kind["slack"]["description"]
    assert "OAuth" in by_kind["atlassian"]["description"]
    assert "DISCORD_TOKEN" in by_kind["discord"]["description"]
    assert "read-only" in by_kind["telegram"]["description"]
    assert "OAuth 2.0" in by_kind["trello"]["description"]
    assert "عدم وجود مصادقة مدمجة" in by_kind["whatsapp"]["description"]
    assert by_kind["todoist"]["url"] == "https://github.com/todoist/todoist-mcp"
    assert "Streamable HTTP" in by_kind["todoist"]["description"]
    assert by_kind["microsoft365"]["license"] == "MIT"
    assert "OneDrive" in by_kind["microsoft365"]["description"]
    assert "read-only" in by_kind["microsoft365"]["description"]
    assert by_kind["spotify"]["license"] == "MIT"
    assert "PKCE" in by_kind["spotify"]["description"]
    assert by_kind["n8n"]["url"] == "https://github.com/n8n-io/n8n"
    assert "Instance-level MCP" in by_kind["n8n"]["description"]
    assert by_kind["health_connect"]["license"] == "MIT"
    assert "SQLite" in by_kind["health_connect"]["description"]
    assert "HTTPS" in by_kind["health_connect"]["description"]
    assert by_kind["health_connect"]["url"] == "https://github.com/PaysanCorrezien/healthquery"
    assert by_kind["personal_finance_skills"]["license"] == "MIT"
    assert by_kind["personal_finance_skills"]["url"] == "https://github.com/openaccountant/skills"
    assert "Wilson" in by_kind["personal_finance_skills"]["description"]
    assert by_kind["everyday_agent_skills"]["license"] == "MIT"
    assert by_kind["everyday_agent_skills"]["url"] == "https://github.com/Cutseven/community-agent-skills"
    assert by_kind["travel_planner"]["license"] == "MIT"
    assert by_kind["travel_planner"]["url"] == "https://github.com/skywain/trip-planner-skill"
    assert "لا تحجز أو تدفع" in by_kind["travel_planner"]["description"]
    assert "لا يتم تثبيت سكربتات" in by_kind["everyday_agent_skills"]["description"]



def test_manager_skill_authoring_workflow_keeps_draft_inert_until_publish(tmp_path):
    manager, registry, _, _ = _manager(tmp_path)
    created = manager.create_skill_draft(
        "invoice-review",
        "Review invoices and verify the arithmetic.",
        "Read the invoice, extract the supplier and date, verify the totals, and report sources.",
        "Internal",
        "Windows 10/11",
    )
    assert created["installed"] is False
    assert registry.list_skills() == []

    validation = manager.validate_skill_draft("invoice-review")
    assert validation["publishable"] is True
    assert validation["installed"] is False

    with pytest.raises(ExtensionError, match="تأكيدًا صريحًا"):
        manager.publish_skill_draft("invoice-review")

    published = manager.publish_skill_draft("invoice-review", True)
    assert published["installed"] is True
    assert {row["name"] for row in registry.list_skills()} == {"invoice-review"}


def test_manager_skill_authoring_evals_package_and_never_overwrites_package(tmp_path):
    manager, _registry, _, _ = _manager(tmp_path)
    manager.create_skill_draft(
        "meeting-summary",
        "Summarize meeting notes with actions and owners.",
        "Extract the main decisions, actions, owners, and due dates. Do not invent missing details.",
    )
    evals = {
        "skill_name": "meeting-summary",
        "evals": [
            {
                "id": 1,
                "prompt": "Summarize this meeting note.",
                "expected_output": "A concise summary with decisions and action owners.",
                "files": [],
                "expectations": ["All named owners are preserved."],
            },
            {
                "id": 2,
                "prompt": "List action items and due dates.",
                "expected_output": "A table of actions, owners, and due dates.",
                "files": [],
                "expectations": ["Missing due dates are stated as missing."],
            },
        ],
    }
    saved = manager.update_skill_draft_evals("meeting-summary", evals)
    assert saved["eval_count"] == 2
    assert manager.validate_skill_draft("meeting-summary")["evaluation_ready"] is True

    output = tmp_path / "packages"
    package = manager.package_skill_draft("meeting-summary", output)
    assert Path(package["package_path"]).is_file()
    with zipfile.ZipFile(package["package_path"]) as archive:
        assert "meeting-summary/SKILL.md" in archive.namelist()
        assert not any("evals/" in name for name in archive.namelist())

    with pytest.raises(ExtensionError, match="موجود بالفعل"):
        manager.package_skill_draft("meeting-summary", output)



def test_builtin_skill_categories_are_read_from_skill_metadata(tmp_path):
    builtin_root = tmp_path / "builtin-skills"
    user_root = tmp_path / "user-skills"
    expected = {
        "wellness-helper": "wellness",
        "finance-helper": "finance",
        "inbox-helper": "communication",
        "trip-helper": "travel",
        "shopping-helper": "shopping",
        "life-admin-helper": "productivity",
    }
    for name, category in expected.items():
        folder = builtin_root / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(
            "---\n"
            f"name: {name}\n"
            "description: A generic helper used to test skill categories.\n"
            "metadata:\n"
            f"  category: {category}\n"
            "---\n\n"
            "Instructions.\n",
            encoding="utf-8",
        )

    registry = SkillRegistry(builtin_roots=[builtin_root], user_roots=[user_root])
    manager = ExtensionManager(
        skills_root=user_root,
        skill_registry=registry,
        integrations_path=tmp_path / "integrations.json",
        integration_hub=_FakeHub(),
        env={},
        http_session=_FakeSession(_skill_zip()),
    )
    rows = {item["name"]: item for item in manager.list_installed_skills()}

    assert {name: rows[name]["category"] for name in expected} == expected
    assert all(rows[name]["managed_by_veio"] is False for name in expected)


def test_skill_category_fallback_covers_wellness_finance_and_communication():
    assert ExtensionManager._category_for_skill("sleep-helper", "Sleep routine guidance") == "wellness"
    assert ExtensionManager._category_for_skill("budget-helper", "Personal finance and savings") == "finance"
    assert ExtensionManager._category_for_skill("inbox-helper", "Email triage and messaging") == "communication"


# --- ربط سجل الاتصالات الدائم بدورة حياة OAuth الفعلية -----------------------------

class _OAuthFakeMcpClient:
    def __init__(self, tools=None):
        self._tools = tools if tools is not None else [
            {"name": "search", "description": "Search"},
            {"name": "read", "description": "Read"},
        ]

    def list_tools(self):
        return list(self._tools)


class _OAuthLifecycleHub(_FakeHub):
    def __init__(self):
        super().__init__()
        self.client = _OAuthFakeMcpClient()
        self.cleared = []

    def mcp(self, name):
        if name != "test_oauth":
            raise KeyError(name)
        return self.client

    def clear_oauth_credentials(self, name):
        self.cleared.append(name)
        return True

    def oauth_status(self, name):
        return {"client_configured": True, "session_saved": name not in self.cleared}


def _oauth_manager(tmp_path):
    from modules.integration.veio_connectors import ConnectionManager

    root = tmp_path / "user-skills"
    registry = SkillRegistry(user_roots=[root])
    hub = _OAuthLifecycleHub()
    connections = ConnectionManager(store_path=tmp_path / "connections.json")
    manager = ExtensionManager(
        skills_root=root,
        skill_registry=registry,
        integrations_path=tmp_path / "integrations.json",
        integration_hub=hub,
        connection_manager=connections,
        env={},
        http_session=_FakeSession(_skill_zip()),
    )
    manager.add_mcp_server(
        name="test_oauth",
        label="Test OAuth",
        url="https://mcp.example.com/mcp",
        oauth_enabled=True,
        oauth_scope="profile.read messages.read",
        oauth_auth_method="none",
    )
    return manager, hub, connections


def test_oauth_success_records_only_connection_metadata(tmp_path):
    manager, hub, connections = _oauth_manager(tmp_path)
    result = manager.connect_mcp_oauth("test_oauth")

    assert result["tool_count"] == 2
    row = connections.get("mcp", "test_oauth")
    assert row is not None
    assert row["scopes"] == ["profile.read", "messages.read"]
    assert row["token_ref"] == ""
    assert "access_token" not in repr(connections.list()).lower()


def test_oauth_disconnect_revokes_durable_connection_metadata(tmp_path):
    manager, hub, connections = _oauth_manager(tmp_path)
    manager.connect_mcp_oauth("test_oauth")

    assert manager.disconnect_mcp_oauth("test_oauth") is True
    assert hub.cleared == ["test_oauth"]
    assert connections.get("mcp", "test_oauth") is None
    assert connections.list("mcp")[0]["status"] == "revoked"


def test_oauth_connection_metadata_survives_manager_restart(tmp_path):
    from modules.integration.veio_connectors import ConnectionManager

    manager, hub, connections = _oauth_manager(tmp_path)
    manager.connect_mcp_oauth("test_oauth")
    restored = ConnectionManager(store_path=tmp_path / "connections.json")

    assert restored.get("mcp", "test_oauth")["scopes"] == [
        "profile.read", "messages.read"
    ]


def test_oauth_list_reconciliation_revokes_metadata_when_session_disappears(tmp_path):
    manager, hub, connections = _oauth_manager(tmp_path)
    manager.connect_mcp_oauth("test_oauth")
    manager.disconnect_mcp_oauth("test_oauth")

    row = connections.list("mcp")[0]
    assert row["status"] == "revoked"
    assert row["token_ref"] == ""


def test_oauth_failed_tools_list_does_not_create_connected_record(tmp_path):
    manager, hub, connections = _oauth_manager(tmp_path)
    hub.client.list_tools = lambda: (_ for _ in ()).throw(ConnectionError("offline"))

    with pytest.raises(ExtensionError, match="تعذر ربط خادم MCP"):
        manager.connect_mcp_oauth("test_oauth")

    assert connections.get("mcp", "test_oauth") is None
    assert connections.list("mcp") == []


def test_extension_manager_without_connection_manager_remains_backward_compatible(tmp_path):
    manager, _, _, _ = _manager(tmp_path)
    assert manager.connection_manager is None
    assert manager.add_mcp_server(
        "without_index", "https://mcp.example.com/mcp", oauth_enabled=True
    )["name"] == "without_index"
