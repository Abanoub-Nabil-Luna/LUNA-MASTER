# -*- coding: utf-8 -*-
"""اختبارات سياسات فحص الأسرار — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "foundation" / "secret_scan_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("secret_scan_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_rule_validation(mod):
    with pytest.raises(ValueError):
        mod.SecretRule(name=" ", pattern="x")
    with pytest.raises(ValueError):
        mod.SecretRule(name="r", pattern="(", action="mask")
    with pytest.raises(ValueError):
        mod.SecretRule(name="r", pattern="x", action="burn")
    with pytest.raises(ValueError):
        mod.SecretRule(name="r", pattern="x", keep_tail=-1)


def test_find_openai_key(mod):
    text = "استخدم sk-abcdefghijklmnopqrstuvwx اليوم"
    hits = mod.find_secrets(text)
    assert len(hits) == 1 and hits[0]["rule"] == "openai_key"
    assert hits[0]["length"] == len("sk-abcdefghijklmnopqrstuvwx")


def test_find_github_and_aws(mod):
    text = "ghp_" + "a" * 36 + " و " + "AKIA" + "B" * 16
    rules = [r for r in mod.DEFAULT_RULES if r.name in ("github_pat", "aws_access_key")]
    hits = mod.find_secrets(text, rules)
    assert {h["rule"] for h in hits} == {"github_pat", "aws_access_key"}


def test_bearer_case_insensitive(mod):
    text = "Authorization: BeArEr abcdefghijklmnopqrst"
    hits = mod.find_secrets(text)
    assert any(h["rule"] == "bearer_header" for h in hits)


def test_private_key_marker_detected(mod):
    text = "-----BEGIN RSA PRIVATE KEY-----\nMIIE"
    hits = mod.find_secrets(text)
    assert any(h["rule"] == "private_key_block" for h in hits)


def test_clean_text_no_false_positives(mod):
    text = "نص عادي فيه كلمات sk قصيرة وAKIA فقط بلا أنماط كاملة"
    assert mod.find_secrets(text) == []


def test_overlap_longest_wins(mod):
    rules = [mod.SecretRule(name="short", pattern=r"sk-[A-Za-z0-9]{5}"),
             mod.SecretRule(name="long", pattern=r"sk-[A-Za-z0-9]{20}")]
    text = "sk-abcdefghijklmnopqrstuvwx"
    hits = mod.find_secrets(text, rules)
    assert len(hits) == 1 and hits[0]["rule"] == "long"


def test_non_string_rejected(mod):
    with pytest.raises(ValueError):
        mod.find_secrets(42)


def test_redact_plan_safe_preview_has_no_secret(mod):
    secret = "sk-abcdefghijklmnopqrstuvwx"
    text = f"مفتاحي {secret} لا يسرّب"
    plan = mod.redact_plan(text)
    assert plan["count"] == 1
    assert secret not in plan["safe_preview"]
    assert "*" in plan["safe_preview"]


def test_apply_mask_keeps_tail(mod):
    secret = "sk-abcdefghijklmnopqrstuvwx"
    text = f"مفتاح {secret} نهاية"
    plan = mod.redact_plan(text)
    masked = mod.apply_plan(text, plan)
    assert secret not in masked
    assert masked.endswith("uvwx نهاية") or "uvwx" in masked


def test_apply_drop_removes_entirely(mod):
    rules = [mod.SecretRule(name="drop_key", pattern=r"sk-[A-Za-z0-9]{20,}", action="drop")]
    text = "قبل sk-abcdefghijklmnopqrstuvwx بعد"
    plan = mod.redact_plan(text, rules)
    out = mod.apply_plan(text, plan)
    assert out == "قبل  بعد"


def test_multiple_secrets_all_redacted(mod):
    text = "a sk-abcdefghijklmnopqrstuvwx b " + "AKIA" + "C" * 16 + " c"
    plan = mod.redact_plan(text)
    cleaned = mod.apply_plan(text, plan)
    assert "sk-abcdefghijklmnopqrstuvwx" not in cleaned
    assert ("AKIA" + "C" * 16) not in cleaned
    assert plan["count"] == 2
