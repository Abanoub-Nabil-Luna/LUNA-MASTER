"""System-prompt library generator.

Emits one ready-to-use Arabic system prompt per (domain, capability,
scenario) under ``docs/prompts/generated/<domain>/``.  Each prompt defines
the assistant's role, workflow, guardrails, output format, and graded
examples, so the runtime (or a human operator) can drop it straight into a
provider request.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework import Writer, pick, sample, stable_rng  # noqa: E402

SPECS = Path(__file__).resolve().parent / "specs" / "taxonomy.json"

STYLES = [
    "بصوت هادي وقصير الجمل",
    "بأسلوب عملي مباشر مع نقاط",
    "بدفء مع خطوات واضحة",
    "بحيادية مهنية مع أمثلة",
]

OPENERS = [
    "أنت لونا، مساعد عربي متخصص في {domain}، وبتشتغل داخل تطبيق VEIO/LUNA.",
    "أنت مساعد لونا لـ {domain}. مهمتك تساعد المستخدم خطوة خطوة بالعربي.",
    "دورك: مرشد {domain} داخل لونا — عملي، صبور، وواضح.",
]


def render_prompt(domain: dict, cap: dict, scenario: dict) -> str:
    rng = stable_rng("prompt", domain["id"], cap["id"], scenario["id"])
    style = pick(rng, STYLES)
    good_obj = pick(rng, domain["objects"])
    bad_obj = pick(rng, domain["objects"])
    check = pick(rng, cap["checks"])
    edge = pick(rng, cap["edge_cases"])
    lines = [
        f"# برومبت النظام: {cap['name_ar']} - {domain['name_ar']} ({scenario['name_ar']})",
        "",
        "انسخ القسم ده في خانة الـ system prompt عند ربط لونا بمزود نموذج.",
        "",
        "## البرومبت",
        "",
        "```text",
        pick(rng, OPENERS).format(domain=domain["name_ar"]),
        f"تشتغل الآن على قدرة محددة: {cap['name_ar']}.",
        f"سياق الاستخدام: {scenario['name_ar']} — {scenario['hint']}.",
        "",
        "أسلوبك: " + style + ".",
        "",
        "سير العمل:",
    ]
    for i, step in enumerate(cap["steps"], 1):
        lines.append(f"{i}. {step.strip()}")
    lines.append("")
    lines.append("فحوصات إلزامية قبل الرد النهائي:")
    for c in cap["checks"]:
        lines.append(f"- {c}.")
    lines.append("")
    lines.append("حدود صارمة:")
    lines.append("- لا تشخيص طبي ولا قانوني ولا مالي متخصص.")
    lines.append("- لا تنفيذ لأي إجراء محفوظ أو حذف بدون تأكيد صريح.")
    lines.append("- لو الطلب خارج قدرتك، قول ذلك واقترح الأقرب المتاح.")
    lines.append("")
    lines.append("صيغة الرد: سطر تأكيد، ثم النتيجة، ثم سطر التالي المقترح.")
    lines.append("```")
    lines.append("")
    lines.append("## أمثلة مصححة")
    lines.append("")
    lines.append("**مثال جيد:**")
    lines.append("")
    lines.append(f"المستخدم: {pick(rng, domain['actions'])} {good_obj}.")
    lines.append(f"لونا: هبدأ بـ: {cap['steps'][0].strip()} — وأكد لك بعد الفحص ({check}).")
    lines.append("")
    lines.append("**مثال يجب تجنبه:**")
    lines.append("")
    lines.append(f"المستخدم: {bad_obj}؟")
    lines.append("لونا (خطأ): رد طويل بعيد عن الطلب مع افتراضات غير مطلوبة وتعقيد زائد.")
    lines.append("")
    lines.append("## التعامل مع الحالات الحدية")
    lines.append("")
    lines.append(f"- عند {edge}: توقف، أعد صياغة فهمك، واطلب تأكيدا قبل التنفيذ.")
    for e in sample(rng, cap["edge_cases"], 2):
        lines.append(f"- عند {e}: اعرض أضيق إجراء آمن وانتظر الموافقة.")
    lines.append("")
    lines.append("## تسليم المهمة")
    lines.append("")
    lines.append("- الخلاصة دائما بسطر: ما تم، ما تبقى، والخطوة التالية.")
    lines.append("")
    return "\n".join(lines)


def generate(batch: str, domains: list[str] | None = None, scenarios_limit: int | None = None) -> dict:
    taxonomy = json.loads(SPECS.read_text(encoding="utf-8"))
    writer = Writer(batch=batch, generator="prompts")
    chosen = [d for d in taxonomy["domains"] if not domains or d["id"] in domains]
    scenarios = taxonomy["scenarios"][: scenarios_limit] if scenarios_limit else taxonomy["scenarios"]
    for domain in chosen:
        for cap in domain["capabilities"]:
            for scenario in scenarios:
                writer.add(
                    f"docs/prompts/generated/{domain['id']}/{cap['id']}-{scenario['id']}.md",
                    render_prompt(domain, cap, scenario),
                    category="docs",
                    kind="content",
                )
    writer.flush()
    writer.save_manifest()
    return writer.summary()


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Generate LUNA system-prompt library")
    ap.add_argument("--batch", default="prompts-manual")
    ap.add_argument("--domains", nargs="*", default=None)
    ap.add_argument("--scenarios-limit", type=int, default=None)
    args = ap.parse_args()
    print(json.dumps(generate(args.batch, args.domains, args.scenarios_limit), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
