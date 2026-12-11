# -*- coding: utf-8 -*-
"""اختبارات loky_finetuning — LoRA/QLoRA (منطق التحضير والصدق فقط، بلا تدريب حقيقي)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import loky_finetuning as ft  # noqa: E402
import pytest  # noqa: E402


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    return path


def test_validate_dataset_accepts_valid_pairs(tmp_path):
    path = write_jsonl(tmp_path / "train.jsonl", [
        {"instruction": f"سؤال {i}", "output": f"جواب {i}"} for i in range(12)])
    out = ft.validate_dataset(path)
    assert out["valid"] is True
    assert out["valid_examples"] == 12 and out["invalid_count"] == 0
    assert out["secret_like_examples"] == 0


def test_validate_dataset_rejects_missing_file_or_wrong_suffix(tmp_path):
    with pytest.raises(ft.FineTuningError):
        ft.validate_dataset(tmp_path / "missing.jsonl")
    with pytest.raises(ft.FineTuningError):
        ft.validate_dataset(tmp_path / "train.csv")


def test_validate_dataset_reports_invalid_lines(tmp_path):
    path = tmp_path / "train.jsonl"
    rows = [{"instruction": f"سؤال {i}", "output": f"جواب {i}"} for i in range(10)]
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
                    + "\n{broken json\n" + json.dumps({"instruction": "", "output": "فارغ"}, ensure_ascii=False)
                    + "\n", encoding="utf-8")
    out = ft.validate_dataset(path)
    assert out["valid_examples"] == 10
    assert out["invalid_count"] == 2
    assert len(out["errors"]) == 2


def test_validate_dataset_stops_on_secret_like_content(tmp_path):
    path = write_jsonl(tmp_path / "train.jsonl", [
        {"instruction": f"سؤال {i}", "output": f"جواب {i}"} for i in range(10)]
        + [{"instruction": "مفتاحي", "output": "api_key = sk-abcdefghijklmnop1234"}])
    out = ft.validate_dataset(path)
    assert out["valid"] is False
    assert out["secret_like_examples"] == 1


def test_validate_dataset_accepts_prompt_completion_aliases(tmp_path):
    path = write_jsonl(tmp_path / "train.jsonl", [
        {"prompt": f"سؤال {i}", "completion": f"جواب {i}"} for i in range(10)])
    out = ft.validate_dataset(path)
    assert out["valid"] is True and out["valid_examples"] == 10


def test_environment_report_is_honest_without_heavy_deps():
    out = ft.environment_report()
    assert set(out["dependencies"]) == {"torch", "transformers", "peft", "datasets", "bitsandbytes", "accelerate"}
    assert out["lora_ready"] == all(out["dependencies"][x] for x in ("torch", "transformers", "peft", "datasets", "accelerate"))
    assert isinstance(out["cuda"], bool)


def test_prepare_run_is_honest_without_training_deps(tmp_path):
    path = write_jsonl(tmp_path / "train.jsonl", [
        {"instruction": f"سؤال {i}", "output": f"جواب {i}"} for i in range(12)])
    with pytest.raises(ft.FineTuningError) as exc:
        ft.prepare_run(path, "Qwen/Qwen2.5-0.5B", "luna_test", tmp_path, method="lora", epochs=1)
    assert "LoRA" in str(exc.value)


def test_prepare_run_rejects_bad_inputs(tmp_path):
    path = write_jsonl(tmp_path / "train.jsonl", [
        {"instruction": f"سؤال {i}", "output": f"جواب {i}"} for i in range(12)])
    with pytest.raises(ft.FineTuningError):
        ft.prepare_run(path, "Qwen/Qwen2.5-0.5B", "luna_test", tmp_path, method="full_finetune")
    with pytest.raises(ft.FineTuningError):
        ft.prepare_run(path, "", "luna_test", tmp_path)
    with pytest.raises(ft.FineTuningError):
        ft.prepare_run(path, "../etc/models", "luna_test", tmp_path)


def test_prepare_run_rejects_invalid_dataset(tmp_path):
    path = write_jsonl(tmp_path / "train.jsonl", [
        {"instruction": f"سؤال {i}", "output": f"جواب {i}"} for i in range(3)])
    with pytest.raises(ft.FineTuningError):
        ft.prepare_run(path, "Qwen/Qwen2.5-0.5B", "luna_test", tmp_path)


def test_train_lora_never_runs_without_explicit_ready_environment(tmp_path):
    path = write_jsonl(tmp_path / "train.jsonl", [
        {"instruction": f"سؤال {i}", "output": f"جواب {i}"} for i in range(12)])
    with pytest.raises(ft.FineTuningError):
        ft.train_lora(path, "Qwen/Qwen2.5-0.5B", tmp_path / "adapter", method="lora")
    assert not (tmp_path / "adapter").exists()
