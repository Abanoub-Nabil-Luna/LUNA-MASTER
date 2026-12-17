"""One-shot restore: re-inserts render_skill_md (lost in the skills patch)."""

from pathlib import Path

P = Path(__file__).resolve().parent / "gen_skills.py"
t = P.read_text(encoding="utf-8")

FUNC = '''def render_skill_md(domain: dict, cap: dict, scenario: dict, focus: dict | None = None) -> str:
    rng = stable_rng("skill", domain["id"], cap["id"], scenario["id"], focus["id"] if focus else "")
    name = skill_slug(domain, cap, scenario, focus)
    focus_desc = f"، مع بؤرة {focus['name_ar']} ({focus['hint']})" if focus else ""
    topic = f"{cap['name_ar']} - {domain['name_ar']} ({scenario['name_ar']})"
    desc_ar = (
        f"مهارة {cap['name_ar']} في سياق {domain['name_ar']}، مظبوطة على "
        f"{scenario['name_ar']}: {scenario['hint']}{focus_desc}. استخدمها لما ياتي طلب متعلق بـ "
        f"{domain['name_ar']} و{'/'.join(sample(rng, cap['checks'], 2))}."
    )
    lines: list[str] = []
    lines.append("---")
    lines.append(f"name: {name}")
    lines.append(f"description: {desc_ar}")
    lines.append("license: MIT")
    lines.append("metadata:")
    lines.append("  category: generated")
    lines.append(f"  domain: {domain['id']}")
    lines.append(f"  capability: {cap['id']}")
    lines.append(f"  scenario: {scenario['id']}")
    if focus:
        lines.append(f"  focus: {focus['id']}")
    lines.append("  language: ar")
    lines.append("  generator: scripts/generators/gen_skills.py")
    lines.append("---")
    lines.append("")
    lines.append(f"# {cap['name_ar']} - {domain['name_ar']}")
    lines.append("")
    lines.append(f"**السيناريو:** {scenario['name_ar']} - {scenario['hint']}")
    if focus:
        lines.append(f"**البؤرة:** {focus['name_ar']} - {focus['hint']}")
    lines.append("")
    lines.append(pick(rng, OPENERS).format(topic=topic))
    lines.append("")
    lines.append("## لما تستخدم الـ skill ده")
    lines.append("")
    for obj in sample(rng, domain["objects"], 4):
        lines.append(f"- طلب فيه {obj} و{'/'.join(sample(rng, cap['checks'], 1))}.")
    lines.append(f"- سؤال عن {cap['name_ar']} في وضع {scenario['name_ar']}.")
    lines.append("")
    lines.append("## سير العمل")
    lines.append("")
    for i, step in enumerate(cap["steps"], 1):
        lines.append(f"{i}. {step.strip()}")
    if focus:
        for i, step in enumerate(focus["steps"], len(cap["steps"]) + 1):
            lines.append(f"{i}. {step.strip()}")
    lines.append("")
    lines.append("## فحوصات الجودة قبل ما تقول خلاص")
    lines.append("")
    for c in cap["checks"]:
        lines.append(f"- {c}.")
    lines.append(f"- المحادثة اتعالج بأسلوب مناسب: {pick(rng, MOODS)}")
    lines.append("")
    lines.append("## حدود صريحة")
    lines.append("")
    lines.append("- متديش نصيحة طبية أو قانونية أو مالية متخصصة؛ جوّه الحدود العامة.")
    lines.append("- متشيلش حماية أو بيانات من غير تأكيد صريح.")
    lines.append("- لو النظام مش قادر ينفذ، قول السبب باختصار واقترح بديل.")
    lines.append("")
    lines.append("## مفردات المجال")
    lines.append("")
    lines.append("اللفظ في المجال ده: " + "، ".join(domain["objects"]) + ".")
    lines.append("الأفعال الشائعة: " + "، ".join(domain["actions"]) + ".")
    lines.append("")
    lines.append("## الخلاصة")
    lines.append("")
    lines.append(pick(rng, CLOSERS))
    lines.append("")
    return "\\n".join(lines)'''

anchor = "def render_checklist("
assert anchor in t and "def render_skill_md" not in t
t = t.replace(anchor, FUNC + "\n\n\n" + anchor, 1)
P.write_text(t, encoding="utf-8")

import ast

ast.parse(t)
print("render_skill_md restored, syntax OK")
