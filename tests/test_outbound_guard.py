from modules.foundation.outbound_guard import find_outbound_secrets


def test_detects_common_provider_and_platform_credentials():
    cases = (
        ("sk-" + "a" * 28, "openai_or_compatible_key"),
        ("gsk_" + "b" * 28, "groq_key"),
        ("AIza" + "C" * 35, "google_api_key"),
        ("AKIA" + "A" * 16, "aws_access_key"),
        ("ghp_" + "D" * 36, "github_token"),
        ("xoxb-" + "E" * 24, "slack_token"),
        ("Bearer " + "F" * 28, "bearer_token"),
        ("-----BEGIN PRIVATE KEY-----", "private_key"),
    )
    for value, expected in cases:
        assert expected in find_outbound_secrets({"message": value})


def test_detects_nested_secrets_without_returning_secret_values():
    secret = "secret_value_1234567890"
    result = find_outbound_secrets({
        "payload": [{"content": {"access_token": secret}}],
    })
    assert "credential_field" in result
    assert secret not in str(result)


def test_ignores_placeholders_environment_names_and_normal_text():
    payload = {
        "api_key": "YOUR_API_KEY",
        "token_env": "$LUNA_API_TOKEN",
        "description": "Please search for an Egyptian restaurant near the museum.",
        "redacted": "[REDACTED]",
    }
    assert find_outbound_secrets(payload) == ()


def test_detects_private_key_and_assignment_patterns():
    assert "private_key" in find_outbound_secrets("-----BEGIN RSA PRIVATE KEY-----")
    assert "credential_assignment" in find_outbound_secrets(
        "client_secret=abcdefghijklmnop1234"
    )


def test_cyclic_payload_terminates_without_leaking_values():
    payload = {"message": "hello"}
    payload["self"] = payload
    assert find_outbound_secrets(payload) == ()


def test_oversized_text_fails_closed():
    assert "scan_limit_exceeded" in find_outbound_secrets("x" * 128_001)


def test_unknown_uppercase_credential_values_are_not_treated_as_placeholders():
    assert "credential_field" in find_outbound_secrets(
        {"token": "UPPERCASESECRET123456"}
    )


def test_outbound_guard_fails_closed_when_mapping_key_cannot_be_stringified():
    class UnsafeKey:
        def __str__(self):
            raise RuntimeError("not stringifiable")

    assert "scan_limit_exceeded" in find_outbound_secrets({UnsafeKey(): "safe"})


def test_outbound_guard_scans_byte_payloads_for_credentials():
    secret = "ghp_" + "X" * 24
    result = find_outbound_secrets({"blob": ("token=" + secret).encode("utf-8")})
    assert "credential_assignment" in result
    assert secret not in repr(result)


def test_outbound_guard_still_ignores_placeholder_assignments():
    assert find_outbound_secrets("api_key=YOUR_API_KEY") == ()



def test_outbound_guard_detects_credential_tokens_in_mapping_keys():
    secret = "ghp_" + "Z" * 24
    assert "github_token" in find_outbound_secrets({secret: "ordinary value"})


def test_outbound_guard_fails_closed_on_unsupported_object_values():
    class HiddenPayload:
        def __init__(self):
            self.api_key = "not serialized"

    assert "scan_limit_exceeded" in find_outbound_secrets({"body": HiddenPayload()})


def test_outbound_guard_scans_credential_at_end_of_long_mapping_key():
    secret = "ghp_" + "Y" * 24
    key = ("ordinary_" * 20) + secret
    assert "github_token" in find_outbound_secrets({key: "value"})
