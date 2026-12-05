from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_computer_agent import ComputerAgent  # noqa: E402


def test_computer_agent_jsonl_log_redacts_inputs_and_secret_fields(tmp_path):
    agent = ComputerAgent(
        driver=object(),
        vision=lambda *_args, **_kwargs: "{}",
        confirm=lambda _prompt: True,
        log_dir=tmp_path,
    )
    secrets = {
        "typed_input": "PRIVATE_TYPED_INPUT_SHOULD_NOT_BE_LOGGED",
        "api_key": "api_key_super_secret_value",
        "access_token": "access_token_super_secret_value",
        "bearer": "bearer_super_secret_value",
        "url_token": "query_token_super_secret_value",
    }
    agent._log({
        "step": 1,
        "action": {
            "action": "type",
            "text": secrets["typed_input"],
            "api_key": secrets["api_key"],
        },
        "context": {
            "access_token": secrets["access_token"],
        },
        "result": (
            f"Authorization: Bearer {secrets['bearer']} "
            f"https://service.invalid/?access_token={secrets['url_token']}"
        ),
    })

    lines = list(tmp_path.glob("agent_*.jsonl"))
    assert len(lines) == 1
    serialized = lines[0].read_text(encoding="utf-8").strip()
    row = json.loads(serialized)

    for secret in secrets.values():
        assert secret not in serialized
    assert row["action"]["text"].startswith("[redacted typed input:")
    assert row["action"]["api_key"] == "[redacted]"
    assert row["context"]["access_token"] == "[redacted]"
    assert "Authorization: [redacted]" in row["result"]
