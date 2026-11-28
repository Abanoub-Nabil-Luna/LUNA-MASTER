
import json
import os
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
LEARNING_PATH = BASE_DIR / "learning_data.json"


def load_data():
    default = {
        "experiences": [],
        "suggestions": []
    }

    try:
        with open(LEARNING_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, dict):
            return default

        data.setdefault("experiences", [])
        data.setdefault("suggestions", [])

        return data

    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def save_data(data):
    temp_path = LEARNING_PATH.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    os.replace(temp_path, LEARNING_PATH)


def record_experience(task, outcome, lesson="", category="general"):
    """يسجل نتيجة تجربة ليستفيد منها LOK لاحقاً."""

    data = load_data()

    experience = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "category": str(category)[:50],
        "task": str(task)[:500],
        "outcome": str(outcome)[:100],
        "lesson": str(lesson)[:500]
    }

    data["experiences"].append(experience)

    # الاحتفاظ بآخر 500 تجربة فقط
    data["experiences"] = data["experiences"][-500:]

    save_data(data)


def get_learning_context(limit=8):
    """يعيد أهم التجارب الأخيرة لإضافتها إلى سياق الذكاء الاصطناعي."""

    data = load_data()
    experiences = data["experiences"][-limit:]

    if not experiences:
        return "لا توجد تجارب سابقة مسجلة."

    lines = []

    for item in experiences:
        lines.append(
            f"- المهمة: {item.get('task', '')}\n"
            f"  النتيجة: {item.get('outcome', '')}\n"
            f"  الدرس: {item.get('lesson', '')}"
        )

    return "\n".join(lines)


def suggest_improvement(title, reason, proposed_change):
    """يحفظ اقتراحاً ينتظر موافقة المستخدم."""

    data = load_data()

    for item in data["suggestions"]:
        if (
            item.get("title") == title
            and item.get("status") == "pending"
        ):
            return "هذا الاقتراح موجود بالفعل وينتظر الموافقة."

    suggestion = {
        "id": len(data["suggestions"]) + 1,
        "date": datetime.now().isoformat(timespec="seconds"),
        "title": str(title)[:150],
        "reason": str(reason)[:500],
        "proposed_change": str(proposed_change)[:1000],
        "status": "pending"
    }

    data["suggestions"].append(suggestion)
    save_data(data)

    return "تم تسجيل الاقتراح وينتظر موافقتك."


def get_pending_suggestions():
    data = load_data()

    pending = [
        item for item in data["suggestions"]
        if item.get("status") == "pending"
    ]

    if not pending:
        return "لا توجد اقتراحات تنتظر موافقتك."

    return "\n\n".join(
        f"رقم: {item['id']}\n"
        f"الاقتراح: {item['title']}\n"
        f"السبب: {item['reason']}\n"
        f"التغيير المقترح: {item['proposed_change']}"
        for item in pending
    )


def review_suggestion(suggestion_id, approved):
    """يسجل قرار المستخدم ولا ينفذ التعديل تلقائياً."""

    data = load_data()

    for item in data["suggestions"]:
        if item.get("id") == suggestion_id:
            if item.get("status") != "pending":
                return "تمت مراجعة هذا الاقتراح من قبل."

            item["status"] = (
                "approved" if approved else "rejected"
            )

            item["reviewed_at"] = datetime.now().isoformat(
                timespec="seconds"
            )

            save_data(data)

            return (
                "تمت الموافقة على الاقتراح."
                if approved
                else "تم رفض الاقتراح."
            )

    return "لم يتم العثور على هذا الاقتراح."
