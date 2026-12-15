# -*- coding: utf-8 -*-
"""الذكاء الإبداعي (النظام 33): توليد أفكار نصي بتنويع استراتيجيات — قابل للاختبار.

تنفيذ صغير كما يطلب التدقيق: ست استراتيجيات تنويع حتمية تعمل محليًا بلا
نموذج وبلا شبكة، وأي توليد بالنموذج يتم عبر مولّد يحقنه المستدعي
(prompt -> list[str]) — وعدّادا model_calls/model_errors يعكسان الحقيقة.

قاعدة الصدق: الأفكار المحلية قوالب تفكير صريحة لا ادعاء عبقرية؛ الأفكار
القادمة من نموذج تُوسَم بمصدرها؛ فشل المولّد يرجع إلى القوالب المحلية
ويُعلَن في model_errors ولا يُخفى.
"""
from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

FEATURE_ID = "LOKY-033"
FEATURE_NAME = "الذكاء الإبداعي"

MAX_TOPIC_CHARS = 200
MAX_IDEA_CHARS = 4000
MAX_PER_STRATEGY = 10
MAX_STORED_IDEAS = 5_000
MAX_STORE_BYTES = 4 * 1024 * 1024

# استراتيجيات التنويع: كل واحدة زاوية مختلفة فعليًا لا إعادة صياغة.
STRATEGIES: dict[str, str] = {
    "inversion": "اقلب الافتراض",
    "combination": "اجمع مجالين بعيدين",
    "scaling": "كبّرها أو صغّرها",
    "transfer": "انقلها إلى سياق آخر",
    "elimination": "احذف الجوهر واستبدله",
    "perspective": "انظر بعين مستخدم مختلف",
}

_TEMPLATES: dict[str, list[str]] = {
    "inversion": [
        "لو عكسنا الافتراض الأساسي في «{topic}» — إيه أول تجربة صغيرة تثبت أن العكس ممكن؟",
        "صمّم «{topic}» بحيث يفشل بأقل ضرر: إيه أرخص خطوة لاختبار هذا الفشل؟",
    ],
    "combination": [
        "ادمج «{topic}» مع مجال بعيد عنه تمامًا (رياضة، مطبخ، موسيقى) — إيه أول منتج يطلع؟",
        "إيه عادة من مجال آخر لو نقلتها لـ«{topic}» هتغير نتيجته؟",
    ],
    "scaling": [
        "لو صغّرنا «{topic}» لأصغر نسخة تُنجز في 10 دقائق — شكلها إيه؟",
        "لو كبّرنا «{topic}» ×100 مستخدم — أول حاجة تنكسر إيه؟",
    ],
    "transfer": [
        "أين نجح حل شبيه بـ«{topic}» في سياق مختلف؟ انقله حرفيًا واختبره.",
        "لو استُخدم «{topic}» في مكان غير المتوقع له — إيه أول استخدام جديد؟",
    ],
    "elimination": [
        "احذف أهم ميزة في «{topic}» — إيه البديل الذي يعوّضها؟",
        "إيه الخطوة في «{topic}» اللي لو حذفناها يبقى الشغل أسرع بلا ضرر؟",
    ],
    "perspective": [
        "أعمى مستخدم جديد لـ«{topic}» من الصفر: أول سؤال هيسأله إيه؟",
        "أكثر مستخدم انزعاجًا من «{topic}» — إيه أصغر تغيير يرضيه؟",
    ],
}

_VALID_SOURCES = {"manual", "local", "model"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class IdeaLab:
    """مختبر أفكار محلي: توليد بستراتيجيات متنوعة + سجل أفكار صادق."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._lock = threading.RLock()

    def _load(self) -> dict:
        if self.path.is_symlink():
            raise ValueError("ملف سجل الأفكار لا يجوز أن يكون رابطًا رمزيًا.")
        if not self.path.exists():
            return {"next_id": 1, "ideas": []}
        if self.path.stat().st_size > MAX_STORE_BYTES:
            raise ValueError("ملف سجل الأفكار تجاوز حد الحجم الآمن.")
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise ValueError("ملف سجل الأفكار تالف؛ لم يتم استبداله تلقائيًا.") from exc
        if not isinstance(data, dict) or not isinstance(data.get("ideas"), list):
            raise ValueError("بنية سجل الأفكار غير صالحة.")
        ideas = [item for item in data["ideas"] if isinstance(item, dict)]
        if len(ideas) > MAX_STORED_IDEAS:
            raise ValueError("عدد الأفكار المحفوظة تجاوز الحد الآمن.")
        valid = []
        highest_id = 0
        seen_ids = set()
        for item in ideas:
            try:
                item_id = int(item.get("id"))
                topic = item.get("topic")
                strategy = item.get("strategy")
                text_value = item.get("text")
                status = item.get("status")
                source = item.get("source")
                created_at = item.get("created_at")
                if (
                    item_id < 1 or item_id in seen_ids
                    or not isinstance(topic, str) or not topic.strip() or len(topic) > MAX_TOPIC_CHARS
                    or strategy not in STRATEGIES
                    or not isinstance(text_value, str) or not text_value.strip() or len(text_value) > MAX_IDEA_CHARS
                    or status not in {"raw", "selected", "rejected"}
                    or source not in _VALID_SOURCES
                    or not isinstance(created_at, str) or not created_at
                ):
                    raise ValueError("invalid idea record")
            except Exception as exc:
                raise ValueError("سجل الأفكار يحتوي على عنصر غير صالح؛ لم يتم إسقاطه أو استبداله.") from exc
            cleaned = dict(item)
            cleaned["id"] = item_id
            seen_ids.add(item_id)
            highest_id = max(highest_id, item_id)
            valid.append(cleaned)
        try:
            next_id = int(data.get("next_id", 1))
        except (TypeError, ValueError):
            next_id = 1
        return {"next_id": max(1, next_id, highest_id + 1), "ideas": valid}

    def _save(self, data: dict) -> None:
        if len(data.get("ideas", [])) > MAX_STORED_IDEAS:
            raise ValueError("تم بلوغ حد سجل الأفكار؛ احذف أو أرشف أفكارًا قديمة أولًا.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.parent.is_symlink() or self.path.is_symlink():
            raise ValueError("مسار سجل الأفكار لا يجوز أن يحتوي رابطًا رمزيًا.")
        encoded = json.dumps(data, ensure_ascii=False, indent=2)
        if len(encoded.encode("utf-8")) > MAX_STORE_BYTES:
            raise ValueError("سجل الأفكار تجاوز حد الحجم الآمن.")
        tmp = self.path.with_name(f".{self.path.name}.{uuid.uuid4().hex}.tmp")
        try:
            with tmp.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, self.path)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    @staticmethod
    def _prompt(topic: str, strategy: str, count: int) -> str:
        name = STRATEGIES[strategy]
        return (
            f"استخدم استراتيجية «{name}» لتوليد {count} أفكار ملموسة حول: {topic}. "
            "أعد قائمة نصية فقط، فكرة في سطر، بلا مقدمات."
        )

    def generate(self, topic, *, strategies=None, per_strategy=2, generator=None) -> dict:
        clean_topic = str(topic or "").strip()
        if not clean_topic:
            raise ValueError("موضوع الفكرة لا يكون فارغًا.")
        if len(clean_topic) > MAX_TOPIC_CHARS:
            raise ValueError(f"الموضوع لا يتجاوز {MAX_TOPIC_CHARS} حرفًا.")
        if not isinstance(per_strategy, int) or isinstance(per_strategy, bool):
            raise ValueError("per_strategy يجب أن يكون عددًا صحيحًا.")
        per = per_strategy
        if not 1 <= per <= MAX_PER_STRATEGY:
            raise ValueError(f"per_strategy يجب أن يكون بين 1 و{MAX_PER_STRATEGY}.")
        wanted = list(STRATEGIES) if strategies is None else list(strategies)
        if any(not isinstance(item, str) for item in wanted):
            raise ValueError("أسماء الاستراتيجيات يجب أن تكون نصوصًا.")
        if len(wanted) > len(STRATEGIES) or len(set(wanted)) != len(wanted):
            raise ValueError("اختر كل استراتيجية مرة واحدة كحد أقصى.")
        unknown = [s for s in wanted if s not in STRATEGIES]
        if unknown:
            raise ValueError(f"استراتيجيات غير معروفة: {', '.join(map(str, unknown))}.")

        # Generate outside the storage lock; only the bounded read-modify-write
        # phase is serialized. Model output is accepted as strings only.
        pending: list[dict] = []
        model_calls = 0
        model_errors = 0
        for strategy in wanted:
            ideas: list[str] = []
            source = "local"
            if generator is not None:
                model_calls += 1
                try:
                    raw = generator(self._prompt(clean_topic, strategy, per))
                    if isinstance(raw, (list, tuple)):
                        ideas = [
                            value.strip()[:MAX_IDEA_CHARS]
                            for value in list(raw)[:per]
                            if isinstance(value, str) and value.strip()
                        ]
                        if not ideas:
                            model_errors += 1
                    else:
                        model_errors += 1
                except Exception:
                    model_errors += 1
                if ideas:
                    source = "model"
            if not ideas:
                ideas = [template.format(topic=clean_topic) for template in _TEMPLATES[strategy]]
            for idea_text in ideas[:per]:
                pending.append({
                    "topic": clean_topic,
                    "strategy": strategy,
                    "text": idea_text[:MAX_IDEA_CHARS],
                    "status": "raw",
                    "source": source,
                    "created_at": _now(),
                })

        with self._lock:
            data = self._load()
            if len(data["ideas"]) + len(pending) > MAX_STORED_IDEAS:
                raise ValueError("تم بلوغ حد سجل الأفكار؛ احذف أو أرشف أفكارًا قديمة أولًا.")
            recorded = []
            for item in pending:
                record = {"id": data["next_id"], **item}
                data["next_id"] += 1
                data["ideas"].append(record)
                recorded.append(record)
            self._save(data)
        return {
            "topic": clean_topic,
            "count": len(recorded),
            "model_calls": model_calls,
            "model_errors": model_errors,
            "ideas": recorded,
        }

    def record(self, topic, strategy, text, *, source="manual") -> dict:
        clean_topic = str(topic or "").strip()
        if not clean_topic:
            raise ValueError("موضوع الفكرة لا يكون فارغًا.")
        if len(clean_topic) > MAX_TOPIC_CHARS:
            raise ValueError(f"الموضوع لا يتجاوز {MAX_TOPIC_CHARS} حرفًا.")
        if not isinstance(strategy, str) or strategy not in STRATEGIES:
            raise ValueError(f"استراتيجية غير معروفة: {strategy}")
        clean_text = str(text or "").strip()
        if not clean_text:
            raise ValueError("نص الفكرة لا يكون فارغًا.")
        if len(clean_text) > MAX_IDEA_CHARS:
            raise ValueError(f"نص الفكرة لا يتجاوز {MAX_IDEA_CHARS} حرفًا.")
        if not isinstance(source, str) or source not in _VALID_SOURCES:
            raise ValueError(f"المصدر يكون أحد: {', '.join(sorted(_VALID_SOURCES))}")
        with self._lock:
            data = self._load()
            if len(data["ideas"]) >= MAX_STORED_IDEAS:
                raise ValueError("تم بلوغ حد سجل الأفكار؛ احذف أو أرشف أفكارًا قديمة أولًا.")
            record_item = {
                "id": data["next_id"],
                "topic": clean_topic,
                "strategy": strategy,
                "text": clean_text,
                "status": "raw",
                "source": source,
                "created_at": _now(),
            }
            data["next_id"] += 1
            data["ideas"].append(record_item)
            self._save(data)
            return record_item

    def list_ideas(self, *, topic=None, strategy=None, status=None) -> list[dict]:
        if strategy is not None and (not isinstance(strategy, str) or strategy not in STRATEGIES):
            raise ValueError(f"استراتيجية غير معروفة: {strategy}")
        if status is not None and status not in {"raw", "selected", "rejected"}:
            raise ValueError("الحالة تكون: raw أو selected أو rejected.")
        result = []
        with self._lock:
            ideas = self._load()["ideas"]
        for idea in ideas:
            if topic is not None and idea.get("topic") != topic:
                continue
            if strategy is not None and idea.get("strategy") != strategy:
                continue
            if status is not None and idea.get("status") != status:
                continue
            result.append(idea)
        return result

    def decide(self, idea_id, decision) -> dict | None:
        if decision not in {"raw", "selected", "rejected"}:
            raise ValueError("القرار يكون: raw أو selected أو rejected.")
        if isinstance(idea_id, bool) or not isinstance(idea_id, (int, str)):
            raise ValueError("معرّف الفكرة غير صالح.")
        try:
            wanted_id = int(idea_id)
        except (TypeError, ValueError) as exc:
            raise ValueError("معرّف الفكرة غير صالح.") from exc
        with self._lock:
            data = self._load()
            for idea in data["ideas"]:
                if idea.get("id") == wanted_id:
                    idea["status"] = decision
                    idea["decided_at"] = _now()
                    self._save(data)
                    return dict(idea)
        return None

    def stats(self) -> dict:
        with self._lock:
            ideas = self._load()["ideas"]
        by_strategy = {name: 0 for name in STRATEGIES}
        selected = 0
        from_model = 0
        for idea in ideas:
            if idea.get("strategy") in by_strategy:
                by_strategy[idea["strategy"]] += 1
            if idea.get("status") == "selected":
                selected += 1
            if idea.get("source") == "model":
                from_model += 1
        return {
            "total": len(ideas),
            "by_strategy": by_strategy,
            "selected": selected,
            "ideas_from_model": from_model,
        }
