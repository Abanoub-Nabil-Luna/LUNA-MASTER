"""Guarded LoRA / QLoRA fine-tuning support (opt-in, optional dependencies)."""
from __future__ import annotations

import importlib.util
import json
import os
import re
from pathlib import Path
from typing import Any

from modules.foundation.secrets import SECRET_ASSIGNMENT_PATTERN, TOKEN_PATTERNS

# كشف الأسرار من المصدر المركزي: توكينات معروفة (بالعتبة الموحدة الأوسع)
# + تخصيصات key=value (أوسع من القائمة المحلية السابقة).
_SECRET_PATTERNS = tuple(p for _, p in TOKEN_PATTERNS) + (SECRET_ASSIGNMENT_PATTERN,)


class FineTuningError(RuntimeError):
    pass


def validate_dataset(path: str | Path, max_rows: int = 100_000) -> dict[str, Any]:
    file = Path(path).expanduser().resolve()
    if not file.is_file() or file.suffix.lower() != ".jsonl":
        raise FineTuningError("ملف التدريب يجب أن يكون JSONL موجودًا.")
    if file.stat().st_size > 100 * 1024 * 1024:
        raise FineTuningError("حجم بيانات التدريب تجاوز 100 ميجابايت.")
    rows, invalid, secret_hits = [], [], 0
    with file.open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if len(rows) >= max_rows:
                invalid.append(f"تجاوز الحد الأقصى {max_rows} مثالًا.")
                break
            if not line.strip(): continue
            try: item = json.loads(line)
            except ValueError:
                invalid.append(f"السطر {line_no}: JSON غير صالح."); continue
            if not isinstance(item, dict):
                invalid.append(f"السطر {line_no}: المثال يجب أن يكون كائن JSON."); continue
            prompt = str(item.get("instruction", item.get("prompt", ""))).strip()
            answer = str(item.get("output", item.get("completion", ""))).strip()
            if not prompt or not answer:
                invalid.append(f"السطر {line_no}: يلزم instruction/prompt و output/completion."); continue
            joined = prompt + "\n" + answer
            if any(p.search(joined) for p in _SECRET_PATTERNS):
                secret_hits += 1
                invalid.append(f"السطر {line_no}: أُوقف المثال لاحتمال احتوائه على سر أو مفتاح.")
                continue
            rows.append({"instruction": prompt[:12000], "output": answer[:12000]})
    return {"path": str(file), "valid_examples": len(rows), "invalid_count": len(invalid),
            "secret_like_examples": secret_hits, "errors": invalid[:80], "valid": len(rows) >= 10 and not secret_hits,
            "note": "يفضل استخدام بيانات كتبتها أو لديك حق استخدامها، وإزالة البيانات الشخصية قبل التدريب."}


def environment_report() -> dict[str, Any]:
    try:
        import psutil
        vm = psutil.virtual_memory()
        ram = {"total_gb": round(vm.total / 1024**3, 2), "available_gb": round(vm.available / 1024**3, 2)}
    except Exception:
        ram = {"total_gb": None, "available_gb": None}
    modules = {name: importlib.util.find_spec(name) is not None
               for name in ("torch", "transformers", "peft", "datasets", "bitsandbytes", "accelerate")}
    cuda = False
    if modules["torch"]:
        try:
            import torch
            cuda = bool(torch.cuda.is_available())
        except Exception: pass
    return {"ram": ram, "cpu_count": os.cpu_count() or 1, "cuda": cuda, "dependencies": modules,
            "lora_ready": all(modules[x] for x in ("torch", "transformers", "peft", "datasets", "accelerate")),
            "qlora_ready": cuda and all(modules[x] for x in ("torch", "transformers", "peft", "datasets", "bitsandbytes", "accelerate"))}


def prepare_run(dataset_path: str | Path, model_id: str, output_name: str,
                project_dir: str | Path, method: str = "lora", epochs: int = 1) -> dict[str, Any]:
    audit = validate_dataset(dataset_path)
    if not audit["valid"]:
        raise FineTuningError("ملف البيانات لم يجتز الفحص: " + "؛ ".join(audit["errors"][:5]))
    model_id = str(model_id or "").strip()
    if not model_id or len(model_id) > 200 or ".." in model_id:
        raise FineTuningError("معرّف النموذج غير صالح.")
    method = method.strip().lower()
    if method not in ("lora", "qlora"):
        raise FineTuningError("الطريقة المتاحة: lora أو qlora.")
    env = environment_report()
    if method == "qlora" and not env["qlora_ready"]:
        raise FineTuningError("QLoRA يحتاج CUDA وPyTorch وTransformers وPEFT وbitsandbytes وAccelerate. لن أبدأ تدريبًا غير مدعوم.")
    if method == "lora" and not env["lora_ready"]:
        raise FineTuningError("LoRA يحتاج تثبيت PyTorch وTransformers وPEFT وDatasets وAccelerate.")
    if env["ram"]["available_gb"] is not None and env["ram"]["available_gb"] < 6:
        raise FineTuningError("الذاكرة المتاحة أقل من 6GB. التدريب على الجهاز الحالي قد يسبب بطئًا شديدًا أو توقف النظام.")
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", output_name).strip("_")[:60] or "loky_adapter"
    root = (Path(project_dir).resolve() / "models" / "adapters").resolve()
    output = (root / safe).resolve()
    if root not in output.parents:
        raise FineTuningError("مسار الإخراج غير آمن.")
    if output.exists() and any(output.iterdir()):
        raise FineTuningError("مجلد الإخراج موجود وغير فارغ؛ اختر اسمًا جديدًا للحفاظ على المحولات السابقة.")
    return {"dataset": audit, "model_id": model_id, "method": method,
            "output_dir": str(output), "epochs": max(1, min(int(epochs), 5)),
            "environment": env, "will_download_model": True,
            "confirmation_required": True,
            "note": "هذه معاينة إعداد فقط. لن يبدأ أي تنزيل أو تدريب قبل استدعاء train_lora صراحةً."}


def train_lora(dataset_path: str | Path, model_id: str, output_dir: str | Path,
               method: str = "lora", epochs: int = 1) -> str:
    """Actually train a LoRA adapter. Call only after an explicit user confirmation."""
    env = environment_report()
    if method == "qlora" and not env["qlora_ready"]:
        raise FineTuningError("بيئة QLoRA غير جاهزة.")
    if method == "lora" and not env["lora_ready"]:
        raise FineTuningError("بيئة LoRA غير جاهزة.")
    audit = validate_dataset(dataset_path)
    if not audit["valid"]:
        raise FineTuningError("بيانات التدريب لم تجتز الفحص.")
    try:
        import torch
        from datasets import Dataset
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from transformers import (AutoModelForCausalLM, AutoTokenizer, DataCollatorForLanguageModeling,
                                  Trainer, TrainingArguments)
    except ImportError as exc:
        raise FineTuningError(f"اعتماديات التدريب ناقصة: {exc}") from None
    data = []
    with Path(dataset_path).open("r", encoding="utf-8") as stream:
        for line in stream:
            if line.strip(): data.append(json.loads(line))
    prompts = [str(x.get("instruction", x.get("prompt", ""))).strip() for x in data]
    answers = [str(x.get("output", x.get("completion", ""))).strip() for x in data]
    tokenizer = AutoTokenizer.from_pretrained(model_id, token=os.getenv("HF_TOKEN") or None)
    if tokenizer.pad_token is None: tokenizer.pad_token = tokenizer.eos_token
    model_kwargs = {"token": os.getenv("HF_TOKEN") or None}
    if method == "qlora":
        from transformers import BitsAndBytesConfig
        quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                   bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True)
        model_kwargs.update({"quantization_config": quant, "device_map": "auto"})
    model = AutoModelForCausalLM.from_pretrained(model_id, **model_kwargs)
    if method == "qlora": model = prepare_model_for_kbit_training(model)
    candidates = {"q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"}
    found = {name.split(".")[-1] for name, _ in model.named_modules() if name.split(".")[-1] in candidates}
    target_modules = sorted(found) or ["c_attn"]
    model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05,
                                             bias="none", task_type="CAUSAL_LM", target_modules=target_modules))
    def tokenize(item):
        prompt = "تعليمات:\n" + item["instruction"] + "\n\nالإجابة:\n"
        full = prompt + item["output"] + tokenizer.eos_token
        encoded = tokenizer(full, truncation=True, max_length=1024)
        prompt_tokens = tokenizer(prompt, truncation=True, max_length=1024)["input_ids"]
        labels = list(encoded["input_ids"])
        labels[:min(len(prompt_tokens), len(labels))] = [-100] * min(len(prompt_tokens), len(labels))
        encoded["labels"] = labels
        return encoded
    dataset = Dataset.from_list([{"instruction": p, "output": a} for p, a in zip(prompts, answers)])
    tokenized = dataset.map(tokenize, remove_columns=dataset.column_names)
    target = Path(output_dir).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    args = TrainingArguments(output_dir=str(target), num_train_epochs=max(1, min(int(epochs), 5)),
                             per_device_train_batch_size=1, gradient_accumulation_steps=8,
                             learning_rate=2e-4, logging_steps=5, save_strategy="epoch",
                             report_to=[], fp16=bool(env["cuda"]),
                             gradient_checkpointing=True, remove_unused_columns=False)
    trainer = Trainer(model=model, args=args, train_dataset=tokenized,
                      data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False))
    trainer.train()
    model.save_pretrained(target)
    tokenizer.save_pretrained(target)
    (target / "LOKY_ADAPTER_INFO.json").write_text(json.dumps({"base_model": model_id, "method": method,
         "examples": len(data), "epochs": epochs}, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(target)
