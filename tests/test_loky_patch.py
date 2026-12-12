from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_patch import (  # noqa: E402
    PatchError,
    apply_hunks,
    apply_project_patch,
    parse_unified_patch,
)


def _patch(path="src/app.py"):
    return (
        f"--- a/{path}\n"
        f"+++ b/{path}\n"
        "@@ -1,3 +1,3 @@\n"
        " def greet():\n"
        '-    return "hello"\n'
        '+    return "welcome"\n'
        " print(greet())\n"
    )


def test_patch_updates_exact_context_and_keeps_a_backup(tmp_path):
    target = tmp_path / "src" / "app.py"
    target.parent.mkdir()
    target.write_text('def greet():\n    return "hello"\nprint(greet())\n', encoding="utf-8")
    approvals = []

    result = apply_project_patch(
        tmp_path,
        "src/app.py",
        _patch(),
        authorize=lambda: approvals.append("approved"),
    )

    assert approvals == ["approved"]
    assert result["changed"] is True
    assert result["hunks"] == 1
    assert result["path"] == "src/app.py"
    assert target.read_text(encoding="utf-8") == (
        'def greet():\n    return "welcome"\nprint(greet())\n'
    )
    backup = tmp_path / result["backup"]
    assert backup.is_file()
    assert backup.read_text(encoding="utf-8") == (
        'def greet():\n    return "hello"\nprint(greet())\n'
    )


def test_patch_rejects_context_drift_without_asking_for_write_permission(tmp_path):
    target = tmp_path / "src" / "app.py"
    target.parent.mkdir()
    target.write_text("def greet():\n    return 'changed'\nprint(greet())\n", encoding="utf-8")
    approvals = []

    with pytest.raises(PatchError, match="اختلف سياق الملف"):
        apply_project_patch(
            tmp_path, "src/app.py", _patch(),
            authorize=lambda: approvals.append("approved"),
        )

    assert approvals == []
    assert ".loky_backups" not in {p.name for p in tmp_path.iterdir()}


@pytest.mark.parametrize("path", [
    "../outside.py",
    "../../.env",
    "/tmp/outside.py",
    r"C:\Windows\win.ini",
    ".env",
    "logs/private.py",
    ".git/config",
    "memory.json",
    "src/data.db",
])
def test_patch_rejects_unsafe_target_paths(tmp_path, path):
    with pytest.raises(PatchError):
        parse_unified_patch(_patch())
        apply_project_patch(
            tmp_path, path, _patch(path="src/app.py"),
            authorize=lambda: pytest.fail("authorization must not run"),
        )


def test_patch_rejects_path_mismatch_and_multi_file_diffs(tmp_path):
    target = tmp_path / "src" / "app.py"
    target.parent.mkdir()
    target.write_text("def greet():\n    return 'hello'\nprint(greet())\n", encoding="utf-8")

    with pytest.raises(PatchError, match="لا يطابق"):
        apply_project_patch(
            tmp_path, "src/app.py", _patch(path="src/other.py"),
            authorize=lambda: pytest.fail("authorization must not run"),
        )

    multi = _patch() + (
        "--- a/src/other.py\n+++ b/src/other.py\n"
        "@@ -1 +1 @@\n-old\n+new\n"
    )
    with pytest.raises(PatchError, match="متعدد الملفات"):
        parse_unified_patch(multi)


def test_patch_rejects_malformed_hunk_counts(tmp_path):
    bad = (
        "--- a/src/app.py\n+++ b/src/app.py\n"
        "@@ -1,2 +1,3 @@\n"
        " line one\n-line two\n+line three\n"
    )
    with pytest.raises(PatchError, match="أعداد أسطر"):
        parse_unified_patch(bad)


def test_patch_applies_multiple_hunks_and_preserves_crlf(tmp_path):
    target = tmp_path / "src" / "app.py"
    target.parent.mkdir()
    original = "one\r\ntwo\r\nthree\r\nfour\r\nfive\r\n"
    target.write_bytes(original.encode("utf-8"))
    patch = (
        "--- a/src/app.py\n+++ b/src/app.py\n"
        "@@ -1,2 +1,2 @@\n"
        " one\n-two\n+TWO\n"
        "@@ -4,2 +4,2 @@\n"
        " four\n-five\n+FIVE\n"
    )
    result = apply_project_patch(
        tmp_path, "src/app.py", patch,
        authorize=lambda: None,
    )
    assert result["changed"] is True
    assert target.read_bytes() == b"one\r\nTWO\r\nthree\r\nfour\r\nFIVE\r\n"


def test_identical_patch_is_a_noop_and_does_not_consume_permission(tmp_path):
    target = tmp_path / "src" / "app.py"
    target.parent.mkdir()
    target.write_text('def greet():\n    return "welcome"\nprint(greet())\n', encoding="utf-8")
    approvals = []
    result = apply_project_patch(
        tmp_path, "src/app.py", _patch(),
        authorize=lambda: approvals.append(True),
    )
    assert result["changed"] is False
    assert approvals == []
    assert not (tmp_path / ".loky_backups").exists()


def test_permission_denial_leaves_file_and_backup_untouched(tmp_path):
    target = tmp_path / "src" / "app.py"
    target.parent.mkdir()
    original = 'def greet():\n    return "hello"\nprint(greet())\n'
    target.write_text(original, encoding="utf-8")

    with pytest.raises(PermissionError):
        apply_project_patch(
            tmp_path, "src/app.py", _patch(),
            authorize=lambda: (_ for _ in ()).throw(PermissionError("denied")),
        )

    assert target.read_text(encoding="utf-8") == original
    assert not (tmp_path / ".loky_backups").exists()


def test_patch_preserves_a_file_without_a_final_newline():
    original = "one\ntwo\nthree"
    patch = (
        "--- a/src/app.py\n+++ b/src/app.py\n"
        "@@ -1,3 +1,3 @@\n"
        " one\n-two\n+TWO\n"
        " three\n"
        r"\ No newline at end of file" + "\n"
    )
    _path, hunks = parse_unified_patch(patch)
    assert apply_hunks(original, hunks) == "one\nTWO\nthree"


def test_symlink_target_is_rejected(tmp_path):
    external = tmp_path.parent / (tmp_path.name + "-external.py")
    external.write_text("secret = True\n", encoding="utf-8")
    link = tmp_path / "linked.py"
    try:
        link.symlink_to(external)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation is unavailable on this Windows runner.")

    with pytest.raises(PatchError, match="روابط"):
        apply_project_patch(
            tmp_path, "linked.py", _patch(path="linked.py"),
            authorize=lambda: pytest.fail("authorization must not run"),
        )


def test_main_registers_patch_tool_with_the_existing_fs_write_gate():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    # أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة)؛
    # مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
    source += '\n' + (ROOT / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
    assert "_AGENT_APPLY_PROJECT_PATCH_DESCRIPTION" in source
    assert "_require_agent_tool_permission(" in source
    assert "'apply_project_patch'" in source
    assert "permission='fs_write'" in source
    assert "backup" in source
