# -*- coding: utf-8 -*-
"""اختبارات CAP-speaker_recognition — تمييز المتحدثين (بلا resemblyzer ولا شبكة)."""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VOICE = REPO / "modules" / "voice"
for p in (str(REPO), str(VOICE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import luna_speaker_recognition as srp  # noqa: E402


def vec(values):
    return [float(v) for v in values]


def unit(dim=8, index=0):
    out = [0.0] * dim
    out[index % dim] = 1.0
    return out


def fresh_identifier(tmp_path):
    return srp.SpeakerIdentifier(
        embedder_loader=lambda: object(),
        store=srp.SpeakerProfileStore(tmp_path / "profiles"),
    )


def test_feature_identity():
    assert srp.FEATURE_ID == "CAP-speaker_recognition"
    assert srp.FEATURE_NAME == "تمييز المتحدثين"
    assert "CAP-speaker_recognition" in (srp.__doc__ or "")


def test_cosine_similarity_properties():
    a = unit(index=0)
    assert srp.cosine_similarity(a, a) == 1.0
    assert srp.cosine_similarity(a, unit(index=1)) == 0.0
    assert abs(srp.cosine_similarity(a, [-x for x in a]) + 1.0) < 1e-9
    assert srp.cosine_similarity([], []) == 0.0
    assert srp.cosine_similarity([1.0, 2.0], [1.0, 2.0, 3.0]) == 0.0
    assert srp.cosine_similarity([0.0, 0.0], a) == 0.0


def test_normalize_and_average_embeddings():
    assert srp.normalize_embedding([3.0, 4.0]) == vec([0.6, 0.8])
    assert srp.normalize_embedding([]) == []
    avg = srp.average_embedding([[2.0, 0.0], [0.0, 2.0]])
    assert abs(avg[0] - 0.7071) < 1e-3 and abs(avg[1] - 0.7071) < 1e-3
    try:
        srp.average_embedding([[1.0, 0.0], [1.0, 0.0, 0.0]])
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_enroll_requires_explicit_consent(tmp_path):
    ident = fresh_identifier(tmp_path)
    out = ident.enroll("أبونوب", [unit() for _ in range(3)], consent=False)
    assert out["state"] == srp.STATE_CONSENT_REQUIRED
    assert ident.list_profiles() == {}


def test_enroll_requires_minimum_samples(tmp_path):
    ident = fresh_identifier(tmp_path)
    out = ident.enroll("أبونوب", [unit(index=0)], consent=True)
    assert out["state"] == "error_not_enough_samples"
    assert out["required"] == 3 and out["received"] == 1


def test_enroll_rejects_invalid_name_and_mismatched_dimensions(tmp_path):
    ident = fresh_identifier(tmp_path)
    assert ident.enroll("   ", [unit() for _ in range(3)], consent=True)["state"] == "error_invalid_name"
    out = ident.enroll("أبونوب", [unit(8), unit(16), unit(8)], consent=True)
    assert out["state"] == "error_dimension_mismatch"


def test_enroll_persists_profile_locally(tmp_path):
    ident = fresh_identifier(tmp_path)
    out = ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    assert out["state"] == "enrolled" and out["total_samples"] == 3
    assert list(ident.list_profiles()) == ["أبونوب"]
    assert (tmp_path / "profiles" / "speaker_profiles.json").is_file()


def test_enroll_again_accumulates_samples(tmp_path):
    ident = fresh_identifier(tmp_path)
    ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    out = ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    assert out["updated_existing"] is True and out["total_samples"] == 6
    short = ident.enroll("أبونوب", [unit(index=0) for _ in range(2)], consent=True)
    assert short["state"] == "error_not_enough_samples"


def test_identify_matches_closest_speaker(tmp_path):
    ident = fresh_identifier(tmp_path)
    ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    ident.enroll("سارة", [unit(index=1) for _ in range(3)], consent=True)
    out = ident.identify(unit(index=1))
    assert out["state"] == srp.STATE_MATCH and out["match"] == "سارة"
    assert out["similarity"] == 1.0


def test_identify_unknown_speaker_is_honest(tmp_path):
    ident = fresh_identifier(tmp_path)
    ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    out = ident.identify(unit(index=1))
    assert out["state"] == srp.STATE_UNKNOWN and out["match"] is None


def test_identify_respects_threshold(tmp_path):
    ident = srp.SpeakerIdentifier(
        embedder_loader=lambda: object(),
        store=srp.SpeakerProfileStore(tmp_path / "p"),
        threshold=0.99)
    ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    near = unit(index=0)
    near[0] = 0.85
    near[1] = 0.3
    out = ident.identify(near)
    assert out["state"] == srp.STATE_UNKNOWN


def test_identify_without_deps_is_honest(tmp_path):
    def raising():
        raise ImportError("missing")
    ident = srp.SpeakerIdentifier(
        embedder_loader=raising,
        store=srp.SpeakerProfileStore(tmp_path / "p"))
    out = ident.identify(unit())
    assert out["state"] == srp.STATE_NEEDS_SETUP
    assert out["setup_guide"] == srp.SETUP_GUIDE


def test_identify_rejects_invalid_embedding(tmp_path):
    ident = fresh_identifier(tmp_path)
    assert ident.identify([])["state"] == "error_invalid_embedding"


def test_verify_known_and_unknown(tmp_path):
    ident = fresh_identifier(tmp_path)
    ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    assert ident.verify("أبونوب", unit(index=0))["verified"] is True
    assert ident.verify("أبونوب", unit(index=1))["verified"] is False
    assert ident.verify("غريب", unit(index=0))["state"] == srp.STATE_UNKNOWN


def test_remove_profile_deletes_permanently(tmp_path):
    ident = fresh_identifier(tmp_path)
    ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    out = ident.remove("أبونوب")
    assert out["state"] == "removed"
    assert ident.list_profiles() == {}
    assert ident.verify("أبونوب", unit(index=0))["verified"] is False
    assert ident.remove("أبونوب")["state"] == "error_not_found"


def test_store_survives_recreation_and_corrupt_file(tmp_path):
    store = srp.SpeakerProfileStore(tmp_path / "p")
    ident = srp.SpeakerIdentifier(lambda: object(), store=store)
    ident.enroll("أبونوب", [unit(index=0) for _ in range(3)], consent=True)
    ident2 = srp.SpeakerIdentifier(lambda: object(), store=srp.SpeakerProfileStore(tmp_path / "p"))
    assert list(ident2.list_profiles()) == ["أبونوب"]
    store.file.write_text("{corrupt", encoding="utf-8")
    assert srp.SpeakerProfileStore(tmp_path / "p").load() == {}


def test_build_identifier_from_env_uses_default_threshold(tmp_path):
    ident = srp.build_identifier_from_env(store=srp.SpeakerProfileStore(tmp_path / "env"))
    assert ident.threshold == srp.DEFAULT_THRESHOLD
    assert srp.FEATURE_ID == "CAP-speaker_recognition"
