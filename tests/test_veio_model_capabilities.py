# -*- coding: utf-8 -*-
"""اختبارات المرحلة 13: سجل القدرات على مستوى النموذج بمستويات إثبات صادقة."""
import pytest

from modules.core.features.veio_model_capabilities import (
    EVIDENCE_ADAPTER,
    EVIDENCE_DOCUMENTED,
    EVIDENCE_INHERITED,
    capability_note,
    capability_report,
    capabilities_for,
    supports,
)
from modules.core.providers.provider_registry import PROVIDER_REGISTRY, RuntimeCapabilities


def test_unknown_model_inherits_provider_defaults_honestly():
    info = capabilities_for('gemini', 'some-unknown-model')
    defaults = {k: bool(getattr(PROVIDER_REGISTRY['gemini'].capabilities, k)) for k in info['capabilities']}
    assert info['capabilities'] == defaults
    assert info['evidence'] == EVIDENCE_INHERITED
    assert 'لم تُتحقق' in info['note']


def test_default_model_used_when_model_missing():
    info = capabilities_for('groq')
    assert info['model'] == PROVIDER_REGISTRY['groq'].default_model
    assert info['evidence'] == EVIDENCE_DOCUMENTED


def test_model_record_overrides_provider_defaults():
    info = capabilities_for('groq', 'openai/gpt-oss-20b')
    provider_streaming = bool(getattr(PROVIDER_REGISTRY['groq'].capabilities, 'streaming'))
    assert info['capabilities']['streaming'] == provider_streaming
    assert info['capabilities']['native_tool_calls'] is False
    assert info['context_window'] == 131072
    assert 'tool_use_failed' in info['note']


def test_record_never_grants_capability_beyond_provider_adapter():
    for record_key in (('ollama', 'llama3.2'),):
        info = capabilities_for(*record_key)
        defaults = {k: bool(getattr(PROVIDER_REGISTRY[record_key[0]].capabilities, k))
                    for k in info['capabilities']}
        for name, value in info['capabilities'].items():
            if value and not defaults.get(name):
                pytest.fail(f'{record_key}: سجل النموذج منح قدرة لا ينفذها محول المزود: {name}')


def test_unknown_capability_is_never_supported():
    assert supports('gemini', 'any-model', 'telepathy') is False


def test_supports_matches_resolved_capabilities():
    assert supports('groq', 'openai/gpt-oss-20b', 'native_tool_calls') is False
    assert supports('gemini', 'gemini-3.8-flash', 'image_input') is bool(
        getattr(PROVIDER_REGISTRY['gemini'].capabilities, 'image_input'))


def test_unknown_provider_is_rejected_by_existing_registry():
    with pytest.raises(ValueError):
        capabilities_for('no-such-provider')


def test_capability_note_distinguishes_evidence_levels():
    inherited = capability_note('openai', 'gpt-4o-mini-x')
    documented = capability_note('groq', 'openai/gpt-oss-20b')
    assert 'افتراض موروث' in inherited
    assert 'موثق من المزود' in documented
    assert '✓' in documented and '✗' in documented


def test_capability_report_covers_every_registered_provider():
    rows = capability_report()
    assert {row['provider_id'] for row in rows} == set(PROVIDER_REGISTRY)
    for row in rows:
        assert row['evidence'] in {EVIDENCE_INHERITED, EVIDENCE_DOCUMENTED,
                                   'verified_protocol_adapter'}
        assert set(row['capabilities']) == set(RuntimeCapabilities().__dict__)
        assert set(row['unsupported']) == {name for name, on in row['capabilities'].items() if not on}


def test_note_never_claims_unverified_as_verified():
    for row in capability_report():
        if row['evidence'] == EVIDENCE_INHERITED:
            assert 'متحقق' not in row['note']


def test_deepseek_flash_has_adapter_verified_capabilities():
    info = capabilities_for("deepseek", "deepseek-flash")
    assert info["evidence"] == EVIDENCE_ADAPTER
    assert info["context_window"] == 1_048_576
    for feature in ("image_input", "native_tool_calls", "streaming", "structured_output"):
        assert info["capabilities"][feature] is True


def test_deepseek_pro_does_not_inherit_flash_image_support():
    info = capabilities_for("deepseek", "deepseek-v4-pro")
    assert info["evidence"] == EVIDENCE_DOCUMENTED
    assert info["context_window"] == 1_048_576
    assert info["capabilities"]["image_input"] is False
    assert info["capabilities"]["native_tool_calls"] is True
    assert info["capabilities"]["streaming"] is True
    assert info["capabilities"]["structured_output"] is True
