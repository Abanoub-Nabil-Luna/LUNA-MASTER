from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_plugin_runtime import PluginValidationError, WasmPluginRuntime  # noqa: E402
from loky_plugin_signatures import (  # noqa: E402
    MAX_SIGSTORE_BUNDLE_BYTES,
    PluginSignatureError,
    PluginSignatureRuntimeUnavailable,
    SigstorePluginVerifier,
    SignedPluginPackageManager,
)


REPOSITORY = "example-org/veio-plugins"
WORKFLOW_NAME = "release"
WORKFLOW_PATH = ".github/workflows/release.yml"
WORKFLOW_REF = "refs/tags/v1.2.3"
BUNDLE_BYTES = b'{"mediaType":"application/vnd.dev.sigstore.bundle+json;version=0.3"}'


class _FakeBundle:
    received = None

    @classmethod
    def from_json(cls, raw):
        cls.received = raw
        return {"bundle": raw}


class _FakePolicy:
    @staticmethod
    def AllOf(children):
        return ("all-of", children)

    @staticmethod
    def OIDCIssuer(value):
        return ("issuer", value)

    @staticmethod
    def GitHubWorkflowTrigger(value):
        return ("trigger", value)

    @staticmethod
    def GitHubWorkflowRepository(value):
        return ("repository", value)

    @staticmethod
    def GitHubWorkflowName(value):
        return ("workflow", value)

    @staticmethod
    def GitHubWorkflowRef(value):
        return ("ref", value)

    @staticmethod
    def OIDCIssuerV2(value):
        return ("issuer-v2", value)

    @staticmethod
    def OIDCBuildSignerURI(value):
        return ("build-signer", value)

    @staticmethod
    def OIDCBuildConfigURI(value):
        return ("build-config", value)

    @staticmethod
    def OIDCBuildTrigger(value):
        return ("build-trigger", value)

    @staticmethod
    def OIDCSourceRepositoryURI(value):
        return ("source-repository", value)

    @staticmethod
    def OIDCSourceRepositoryRef(value):
        return ("source-ref", value)


class _FakeVerifier:
    instance = None
    failure = None

    @classmethod
    def production(cls, *, offline=False):
        assert offline is False
        cls.instance = cls()
        return cls.instance

    def verify_artifact(self, *, input_, bundle, policy):
        self.input = input_
        self.bundle = bundle
        self.policy = policy
        if self.failure:
            raise self.failure


def _fake_sigstore_api():
    _FakeVerifier.instance = None
    _FakeVerifier.failure = None
    _FakeBundle.received = None
    return SimpleNamespace(
        Bundle=_FakeBundle,
        Verifier=_FakeVerifier,
        policy=_FakePolicy,
    )


def _plugin_archive(*, extra=None, manifest_override=None, source=None):
    manifest = manifest_override or {
        "schema_version": 1,
        "id": "com.example.signed",
        "name": "Signed plugin",
        "version": "1.2.3",
        "api_version": "1",
        "description": "A signed test plugin.",
        "entrypoint": "plugin.py",
        "capabilities": [],
    }
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("veio-plugin.json", json.dumps(manifest))
        archive.writestr(
            "plugin.py",
            source or "def main(payload):\n    return {'echo': payload}\n",
        )
        if extra is not None:
            archive.writestr(extra[0], extra[1])
    return stream.getvalue()


class _AcceptingVerifier:
    def __init__(self):
        self.calls = []

    def verify(self, archive_bytes, bundle_bytes, **identity):
        self.calls.append((archive_bytes, bundle_bytes, identity))
        return {
            "verified": True,
            "method": "fake-sigstore",
            "archive_sha256": __import__("hashlib").sha256(archive_bytes).hexdigest(),
            **identity,
        }


def _write_inputs(tmp_path, archive_bytes):
    archive_path = tmp_path / "plugin.zip"
    bundle_path = tmp_path / "plugin.zip.sigstore.json"
    archive_path.write_bytes(archive_bytes)
    bundle_path.write_bytes(BUNDLE_BYTES)
    return archive_path, bundle_path


def test_sigstore_verifier_applies_exact_github_release_identity():
    verifier = SigstorePluginVerifier(sigstore_api=_fake_sigstore_api())
    artifact = b"the exact archive bytes"
    result = verifier.verify(
        artifact,
        BUNDLE_BYTES,
        repository=REPOSITORY,
        workflow_name=WORKFLOW_NAME,
        workflow_path=WORKFLOW_PATH,
        workflow_ref=WORKFLOW_REF,
    )

    call = _FakeVerifier.instance
    assert call.input == artifact
    assert call.bundle == {"bundle": BUNDLE_BYTES}
    assert call.policy == (
        "all-of",
        [
            ("issuer", "https://token.actions.githubusercontent.com"),
            ("trigger", "release"),
            ("repository", REPOSITORY),
            ("workflow", WORKFLOW_NAME),
            ("ref", WORKFLOW_REF),
            ("issuer-v2", "https://token.actions.githubusercontent.com"),
            ("build-signer", f"https://github.com/{REPOSITORY}/{WORKFLOW_PATH}@{WORKFLOW_REF}"),
            ("build-config", f"https://github.com/{REPOSITORY}/{WORKFLOW_PATH}@{WORKFLOW_REF}"),
            ("build-trigger", "release"),
            ("source-repository", f"https://github.com/{REPOSITORY}"),
            ("source-ref", WORKFLOW_REF),
        ],
    )
    assert result["verified"] is True
    assert result["method"] == "sigstore"
    assert result["archive_sha256"]


@pytest.mark.parametrize(
    ("repository", "workflow_name", "workflow_path", "workflow_ref"),
    [
        ("owner", WORKFLOW_NAME, WORKFLOW_PATH, WORKFLOW_REF),
        (REPOSITORY, "", WORKFLOW_PATH, WORKFLOW_REF),
        (REPOSITORY, WORKFLOW_NAME, "../release.yml", WORKFLOW_REF),
        (REPOSITORY, WORKFLOW_NAME, WORKFLOW_PATH, "refs/heads/main"),
        (REPOSITORY, WORKFLOW_NAME, WORKFLOW_PATH, "refs/tags/a..b"),
        (REPOSITORY, WORKFLOW_NAME, WORKFLOW_PATH, "refs/tags/*"),
    ],
)
def test_sigstore_verifier_rejects_unpinned_or_malformed_identity(
    repository, workflow_name, workflow_path, workflow_ref
):
    verifier = SigstorePluginVerifier(sigstore_api=_fake_sigstore_api())
    with pytest.raises(PluginSignatureError):
        verifier.verify(
            b"archive",
            BUNDLE_BYTES,
            repository=repository,
            workflow_name=workflow_name,
            workflow_path=workflow_path,
            workflow_ref=workflow_ref,
        )
    assert _FakeVerifier.instance is None


def test_sigstore_verification_failure_is_fail_closed_and_sanitized():
    verifier = SigstorePluginVerifier(sigstore_api=_fake_sigstore_api())
    _FakeVerifier.failure = RuntimeError("private verifier traceback")
    with pytest.raises(PluginSignatureError) as exc:
        verifier.verify(
            b"archive",
            BUNDLE_BYTES,
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
        )
    assert "private verifier traceback" not in str(exc.value)


def test_missing_or_incompatible_sigstore_api_fails_closed():
    verifier = SigstorePluginVerifier(sigstore_api={})
    with pytest.raises(PluginSignatureRuntimeUnavailable):
        verifier.verify(
            b"archive",
            BUNDLE_BYTES,
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
        )


def test_sigstore_bundle_size_is_bounded_before_parsing():
    verifier = SigstorePluginVerifier(sigstore_api=_fake_sigstore_api())
    with pytest.raises(PluginSignatureError):
        verifier.verify(
            b"archive",
            b"x" * (MAX_SIGSTORE_BUNDLE_BYTES + 1),
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
        )
    assert _FakeBundle.received is None


def test_signed_archive_preview_and_install_reuse_existing_runtime(tmp_path):
    archive = _plugin_archive()
    archive_path, bundle_path = _write_inputs(tmp_path, archive)
    signature_verifier = _AcceptingVerifier()
    runtime = WasmPluginRuntime(tmp_path / "installed")
    manager = SignedPluginPackageManager(
        runtime,
        signature_verifier=signature_verifier,
    )

    preview = manager.preview_signed_archive(
        archive_path,
        bundle_path,
        repository=REPOSITORY,
        workflow_name=WORKFLOW_NAME,
        workflow_path=WORKFLOW_PATH,
        workflow_ref=WORKFLOW_REF,
    )
    assert preview["id"] == "com.example.signed"
    assert preview["signature_verified"] is True
    assert preview["signature_verification"]["repository"] == REPOSITORY
    assert "def main" in preview["source_preview"]

    installed = manager.install_signed_archive(
        archive_path,
        bundle_path,
        repository=REPOSITORY,
        workflow_name=WORKFLOW_NAME,
        workflow_path=WORKFLOW_PATH,
        workflow_ref=WORKFLOW_REF,
        expected_source_sha256=preview["source_sha256"],
        expected_archive_sha256=preview["signature_verification"]["archive_sha256"],
    )
    assert installed["signature_verified"] is True
    assert installed["source_sha256"] == preview["source_sha256"]
    assert runtime.inspect_plugin("com.example.signed")["name"] == "Signed plugin"
    assert len(signature_verifier.calls) == 2


def test_signature_is_verified_before_zip_is_parsed(tmp_path):
    archive_path, bundle_path = _write_inputs(tmp_path, b"not a zip")
    signature_verifier = _AcceptingVerifier()
    manager = SignedPluginPackageManager(
        WasmPluginRuntime(tmp_path / "installed"),
        signature_verifier=signature_verifier,
    )

    with pytest.raises(PluginSignatureError, match="ZIP"):
        manager.preview_signed_archive(
            archive_path,
            bundle_path,
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
        )
    assert signature_verifier.calls


@pytest.mark.parametrize(
    "extra",
    [
        ("../outside.txt", "no"),
        ("folder/", ""),
        ("readme.txt", "extra"),
    ],
)
def test_signed_archive_rejects_any_unlisted_zip_entry(tmp_path, extra):
    archive_path, bundle_path = _write_inputs(
        tmp_path, _plugin_archive(extra=extra)
    )
    manager = SignedPluginPackageManager(
        WasmPluginRuntime(tmp_path / "installed"),
        signature_verifier=_AcceptingVerifier(),
    )
    with pytest.raises(PluginSignatureError, match="ملفي"):
        manager.preview_signed_archive(
            archive_path,
            bundle_path,
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
        )


def test_signed_archive_rejects_zip_symlink_entry(tmp_path):
    stream = io.BytesIO()
    manifest = {
        "schema_version": 1, "id": "com.example.signed", "name": "Signed",
        "version": "1.2.3", "api_version": "1", "description": "",
        "entrypoint": "plugin.py", "capabilities": [],
    }
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("veio-plugin.json", json.dumps(manifest))
        symlink = zipfile.ZipInfo("plugin.py")
        symlink.create_system = 3
        symlink.external_attr = (0o120777 << 16)
        archive.writestr(symlink, "target.py")

    archive_path, bundle_path = _write_inputs(tmp_path, stream.getvalue())
    manager = SignedPluginPackageManager(
        WasmPluginRuntime(tmp_path / "installed"),
        signature_verifier=_AcceptingVerifier(),
    )
    with pytest.raises(PluginSignatureError, match="نوع ملف"):
        manager.preview_signed_archive(
            archive_path,
            bundle_path,
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
        )


def test_manifest_contract_is_checked_by_existing_runtime(tmp_path):
    manifest = {
        "schema_version": 1, "id": "com.example.signed", "name": "Signed",
        "version": "1.2.3", "api_version": "1", "description": "",
        "entrypoint": "plugin.py", "capabilities": ["filesystem"],
    }
    archive_path, bundle_path = _write_inputs(
        tmp_path, _plugin_archive(manifest_override=manifest)
    )
    manager = SignedPluginPackageManager(
        WasmPluginRuntime(tmp_path / "installed"),
        signature_verifier=_AcceptingVerifier(),
    )
    with pytest.raises(PluginValidationError):
        manager.preview_signed_archive(
            archive_path,
            bundle_path,
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
        )


def test_install_rejects_changed_source_after_preview(tmp_path):
    archive_path, bundle_path = _write_inputs(tmp_path, _plugin_archive())
    manager = SignedPluginPackageManager(
        WasmPluginRuntime(tmp_path / "installed"),
        signature_verifier=_AcceptingVerifier(),
    )
    preview = manager.preview_signed_archive(
        archive_path,
        bundle_path,
        repository=REPOSITORY,
        workflow_name=WORKFLOW_NAME,
        workflow_path=WORKFLOW_PATH,
        workflow_ref=WORKFLOW_REF,
    )
    with pytest.raises(PluginSignatureError, match="تغير"):
        manager.install_signed_archive(
            archive_path,
            bundle_path,
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
            expected_source_sha256="0" * 64,
            expected_archive_sha256=preview["signature_verification"]["archive_sha256"],
        )
    assert not (tmp_path / "installed" / "com.example.signed").exists()



def test_install_rejects_changed_archive_even_when_plugin_source_matches(tmp_path):
    archive_path, bundle_path = _write_inputs(tmp_path, _plugin_archive())
    manager = SignedPluginPackageManager(
        WasmPluginRuntime(tmp_path / "installed"),
        signature_verifier=_AcceptingVerifier(),
    )
    preview = manager.preview_signed_archive(
        archive_path,
        bundle_path,
        repository=REPOSITORY,
        workflow_name=WORKFLOW_NAME,
        workflow_path=WORKFLOW_PATH,
        workflow_ref=WORKFLOW_REF,
    )
    changed_manifest = {
        "schema_version": 1, "id": "com.example.signed", "name": "Changed display name",
        "version": "1.2.3", "api_version": "1", "description": "Changed metadata",
        "entrypoint": "plugin.py", "capabilities": [],
    }
    archive_path.write_bytes(_plugin_archive(manifest_override=changed_manifest))
    with pytest.raises(PluginSignatureError, match="ZIP"):
        manager.install_signed_archive(
            archive_path,
            bundle_path,
            repository=REPOSITORY,
            workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH,
            workflow_ref=WORKFLOW_REF,
            expected_source_sha256=preview["source_sha256"],
            expected_archive_sha256=preview["signature_verification"]["archive_sha256"],
        )
    assert not (tmp_path / "installed" / "com.example.signed").exists()

def test_signed_archive_does_not_execute_plugin_code(tmp_path):
    archive_path, bundle_path = _write_inputs(
        tmp_path,
        _plugin_archive(source="raise RuntimeError('must not run during import')\n"),
    )
    runtime = WasmPluginRuntime(tmp_path / "installed")
    manager = SignedPluginPackageManager(
        runtime,
        signature_verifier=_AcceptingVerifier(),
    )
    preview = manager.preview_signed_archive(
        archive_path,
        bundle_path,
        repository=REPOSITORY,
        workflow_name=WORKFLOW_NAME,
        workflow_path=WORKFLOW_PATH,
        workflow_ref=WORKFLOW_REF,
    )
    assert "must not run" in preview["source_preview"]
    installed = manager.install_signed_archive(
        archive_path,
        bundle_path,
        repository=REPOSITORY,
        workflow_name=WORKFLOW_NAME,
        workflow_path=WORKFLOW_PATH,
        workflow_ref=WORKFLOW_REF,
        expected_source_sha256=preview["source_sha256"],
        expected_archive_sha256=preview["signature_verification"]["archive_sha256"],
    )
    assert installed["id"] == "com.example.signed"
