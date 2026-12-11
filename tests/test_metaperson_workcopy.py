from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "modules" / "avatar3d" / "tools" / "blender" / "prepare-metaperson-workcopy.py"
SPEC = importlib.util.spec_from_file_location("prepare_metaperson_workcopy", SCRIPT)
assert SPEC and SPEC.loader
WORKCOPY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WORKCOPY)


def test_workcopy_requires_existing_fbx_and_blend_destination(tmp_path: Path):
    source = tmp_path / "MetaPerson.fbx"
    source.write_bytes(b"fbx")
    output = tmp_path / "LUNA.veio-work.blend"
    assert WORKCOPY._validate_paths(source, output) == (source.resolve(), output.resolve(), output.with_suffix(".blend.json").resolve())


def test_workcopy_refuses_to_overwrite_original_fbx(tmp_path: Path):
    source = tmp_path / "MetaPerson.fbx"
    source.write_bytes(b"fbx")
    try:
        WORKCOPY._validate_paths(source, source)
    except ValueError as error:
        assert "overwrite" in str(error)
    else:
        raise AssertionError("The source FBX must never be accepted as a work-copy destination.")


def test_workcopy_refuses_existing_destination_without_force(tmp_path: Path):
    source = tmp_path / "MetaPerson.fbx"
    source.write_bytes(b"fbx")
    output = tmp_path / "LUNA.veio-work.blend"
    output.write_bytes(b"existing")
    try:
        WORKCOPY._validate_paths(source, output)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Existing work copies must not be overwritten silently.")


def test_workcopy_allows_explicit_replace_of_work_copy_only(tmp_path: Path):
    source = tmp_path / "MetaPerson.fbx"
    source.write_bytes(b"fbx")
    output = tmp_path / "LUNA.veio-work.blend"
    output.write_bytes(b"existing")
    assert WORKCOPY._validate_paths(source, output, force=True) == (source.resolve(), output.resolve(), output.with_suffix(".blend.json").resolve())


def test_workcopy_rejects_non_fbx_sources_and_non_blend_destinations(tmp_path: Path):
    source = tmp_path / "MetaPerson.glb"
    source.write_bytes(b"glb")
    output = tmp_path / "LUNA-work.fbx"
    try:
        WORKCOPY._validate_paths(source, output)
    except ValueError:
        pass
    else:
        raise AssertionError("Only FBX source and BLEND destination are accepted.")
