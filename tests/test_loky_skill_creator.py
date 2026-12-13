from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE_PATH = ROOT / "modules" / "core"
if str(CORE_PATH) not in sys.path:
    sys.path.insert(0, str(CORE_PATH))

from loky_skill_creator import (
    SkillAuthoringError,
    create_skill_draft,
    package_skill_draft,
    publish_skill_draft,
    update_skill_evals,
    validate_skill_draft,
)


def make_draft(root: Path, *, evals=None):
    return create_skill_draft(
        root,
        name="invoice-review",
        description="Use this skill to review invoices and summarize totals.",
        instructions=(
            "1. Read the supplied invoice.\n"
            "2. Extract supplier, date and line items.\n"
            "3. Verify arithmetic and cite the source page.\n"
            "4. State uncertainty rather than invent missing details."
        ),
        license_name="Internal",
        evals=evals,
    )


def sample_evals():
    return {
        "skill_name": "invoice-review",
        "evals": [
            {
                "id": 1,
                "prompt": "Review the attached invoice and summarize the total.",
                "expected_output": "A grounded summary with supplier, date, subtotal and total.",
                "files": [],
                "expectations": [
                    "The supplier name is copied from the document.",
                    "The total is verified from the listed amounts.",
                ],
            },
            {
                "id": 2,
                "prompt": "Find any mismatch between line items and the printed total.",
                "expected_output": "A calculation with the source values and any mismatch.",
                "files": [],
                "expectations": [
                    "The calculation is shown.",
                    "Any mismatch is explicitly identified.",
                ],
            },
        ],
    }


def test_create_skill_draft_is_inert_and_not_installed(tmp_path):
    result = make_draft(tmp_path)
    draft = Path(result["draft_path"])
    assert result["state"] == "draft"
    assert result["installed"] is False
    assert (draft / "SKILL.md").is_file()
    assert not (tmp_path / "invoice-review" / "SKILL.md").exists()
    assert result["instructions_are_untrusted"] is True


def test_skill_creator_generates_registry_compatible_frontmatter(tmp_path):
    make_draft(tmp_path)
    result = validate_skill_draft(tmp_path, "invoice-review")
    assert result["name"] == "invoice-review"
    assert result["publishable"] is True
    assert result["installed"] is False


def test_skill_evaluations_validate_and_are_written_atomically(tmp_path):
    make_draft(tmp_path)
    result = update_skill_evals(tmp_path, "invoice-review", sample_evals())
    assert result["eval_count"] == 2
    validation = validate_skill_draft(tmp_path, "invoice-review")
    assert validation["evaluation_ready"] is True
    payload = json.loads((Path(result["path"])).read_text(encoding="utf-8"))
    assert payload["skill_name"] == "invoice-review"
    assert len(payload["evals"]) == 2


def test_eval_schema_rejects_duplicate_ids_and_path_traversal(tmp_path):
    make_draft(tmp_path)
    duplicate = sample_evals()
    duplicate["evals"][1]["id"] = duplicate["evals"][0]["id"]
    with pytest.raises(SkillAuthoringError, match="لا تتكرر"):
        update_skill_evals(tmp_path, "invoice-review", duplicate)

    traversal = sample_evals()
    traversal["evals"][0]["files"] = ["../../secret.txt"]
    with pytest.raises(SkillAuthoringError, match="غير آمن"):
        update_skill_evals(tmp_path, "invoice-review", traversal)


def test_eval_file_references_must_exist_inside_the_skill(tmp_path):
    make_draft(tmp_path)
    data = sample_evals()
    data["evals"][0]["files"] = ["evals/files/missing.pdf"]
    with pytest.raises(SkillAuthoringError, match="غير موجود"):
        update_skill_evals(tmp_path, "invoice-review", data)


def test_publishing_requires_explicit_confirmation(tmp_path):
    make_draft(tmp_path)
    with pytest.raises(SkillAuthoringError, match="تأكيدًا صريحًا"):
        publish_skill_draft(tmp_path, "invoice-review")
    result = publish_skill_draft(tmp_path, "invoice-review", confirm=True)
    assert result["installed"] is True
    assert (tmp_path / "invoice-review" / "SKILL.md").is_file()
    assert not (tmp_path / ".drafts" / "invoice-review").exists()


def test_publishing_refreshes_skill_registry(tmp_path):
    make_draft(tmp_path)
    from loky_skills import SkillRegistry

    registry = SkillRegistry(user_roots=[tmp_path])
    assert registry.list_skills() == []
    publish_skill_draft(
        tmp_path, "invoice-review", confirm=True, skill_registry=registry
    )
    assert registry.list_skills()[0]["name"] == "invoice-review"


def test_packaging_validates_and_excludes_evaluation_files(tmp_path):
    make_draft(tmp_path, evals=sample_evals())
    output = tmp_path / "packages"
    result = package_skill_draft(tmp_path, "invoice-review", output)
    package = Path(result["package_path"])
    assert package.is_file()
    assert result["evals_included"] is False
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
    assert "invoice-review/SKILL.md" in names
    assert not any(name.startswith("invoice-review/evals/") for name in names)


def test_skill_packager_rejects_symlinks_and_secret_files(tmp_path):
    make_draft(tmp_path)
    draft = Path(tmp_path / ".drafts" / "invoice-review")
    secret = draft / ".env"
    secret.write_text("PRIVATE=value", encoding="utf-8")
    with pytest.raises(SkillAuthoringError, match="حساس"):
        package_skill_draft(tmp_path, "invoice-review", tmp_path / "packages")


def test_draft_creator_rejects_invalid_metadata_and_existing_name(tmp_path):
    with pytest.raises(SkillAuthoringError):
        create_skill_draft(
            tmp_path,
            name="../unsafe",
            description="unsafe",
            instructions="do something",
        )
    make_draft(tmp_path)
    with pytest.raises(SkillAuthoringError, match="بالفعل"):
        make_draft(tmp_path)



def test_binary_reference_assets_are_bounded_and_require_manual_review(tmp_path):
    make_draft(tmp_path)
    draft = tmp_path / ".drafts" / "invoice-review"
    references = draft / "references"
    references.mkdir()
    sample = references / "sample.pdf"
    sample.write_bytes(b"%PDF-1.7\n% VEIO fixture\n")

    validation = validate_skill_draft(tmp_path, "invoice-review")
    assert validation["publishable"] is True
    assert validation["opaque_reference_count"] == 1
    assert validation["requires_manual_review"] is True
    assert validation["opaque_reference_files"] == ["references/sample.pdf"]

    with pytest.raises(SkillAuthoringError, match="مراجعة بشرية"):
        publish_skill_draft(tmp_path, "invoice-review", confirm=True)

    package = package_skill_draft(tmp_path, "invoice-review", tmp_path / "packages")
    with zipfile.ZipFile(package["package_path"]) as archive:
        assert "invoice-review/references/sample.pdf" in archive.namelist()
