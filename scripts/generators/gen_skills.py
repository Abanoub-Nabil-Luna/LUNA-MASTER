"""Agent Skills generator.

Produces LUNA agent skills in the repository's SKILL.md convention:

    skills/<slug>/SKILL.md               frontmatter + Arabic playbook
    skills/<slug>/reference/checklist.md pre-flight and quality checks
    skills/<slug>/reference/edge_cases.md what can go wrong and the safe move
    skills/<slug>/examples/session.md     a realistic annotated session

Content is assembled from the taxonomy spec (real domain vocabulary,
capability workflows, scenario hints) with deterministic variation, so every
skill is distinct, reviewable, and useful as a playbook.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework import Writer, pick, sample, stable_rng  # noqa: E402

SPECS = Path(__file__).resolve().parent / "specs" / "taxonomy.json"

OPENERS = [
    "استخدم الـ skill ده لما المستخدم يطلب {topic} بشكل مباشر أو غير مباشر.",
    "الـ skill ده مسؤول عن {topic}: من أول فهم الطلب لحد تأكيد النتيجة.",
    "بتعالج {topic} من غير افتراضات: اسأل اللي ناقص ونفّذ اللي متفق عليه.",
    "مصمم لـ {topic} في بيئة LUNA/VEIO مع احترام الخصوصية والحدود.",
]

CLOSERS = [
    "خلي آخر رسالة دايمًا تأكيد قصير بصرح فيها اللي اتعمل واللي مستني.",
    "لو حسيت إن الطلب خارج حدود الـ skill، قول بصراحة واقترح الأنسب.",
    "متخزنش أي بيانات حساسة إلا بعد إذن صريح لغرض محدد.",
    "الأرقام بتتحكى من السجلات، والتخمين بيتعلن كتخمين.",
]

MOODS = [
    "نبرة هادية ومباشرة، من غير مبالغة.",
    "أسلوب عملي: نقاط قصيرة وخطوة واضحة في الآخر.",
    "محايد ومطمئن، خصوصًا لو الموضوع محمّل.",
    "ودود لكن مركز: المستخدم عايز نتيجة مش كلام.",
]


FOCUSES = [
    {
        "id": "quick",
        "name_ar": "النسخة السريعة",
        "hint": "أقل خطوات ممكنة، نتيجة فورية، تأكيد مختصر",
        "steps": ["اجمع الحد الأدنى من المعلومات في سؤال واحد", "نفّذ المسار الافتراضي الآمن", "أكد بسطر واحد واعرض التخصيص كخيار لاحق"],
    },
    {
        "id": "detailed",
        "name_ar": "النسخة التفصيلية",
        "hint": "مراجعة كاملة، فحوصات موسعة، توثيق أعمق",
        "steps": ["راجع السياق التاريخي قبل التنفيذ", "طبّق كل فحوصات الجودة واحد واحد", "وثّق القرارات والبدائل المستبعدة", "اعرض ملخصا منظما قابل للمشاركة"],
    },
    {
        "id": "first_time",
        "name_ar": "أول مرة",
        "hint": "المستخدم جديد على الموضوع: شرح مبسط وخطوات موجهة",
        "steps": ["اشرح المصطلحات في سطرين قبل أي سؤال", "اقترح البداية الأسهل الممكنة", "تجنب الحمل الزمني: خطوة واحدة في الرسالة", "ذكّر أن التعديل ممكن في أي وقت"],
    },
]


def skill_slug(domain: dict, cap: dict, scenario: dict, focus: dict | None = None) -> str:
    base = f"{domain['name_en']}-{cap['id']}-{scenario['id']}"
    return f"{base}-{focus['id']}" if focus else base


def generate(batch: str, domains: list[str] | None = None, scenarios_limit: int | None = None, with_focuses: bool = False) -> dict:
    """Generate skills for every (domain, capability, scenario[, focus]) combo."""
    taxonomy = json.loads(SPECS.read_text(encoding="utf-8"))
    writer = Writer(batch=batch, generator="skills")
    chosen = [d for d in taxonomy["domains"] if not domains or d["id"] in domains]
    scenarios = taxonomy["scenarios"][: scenarios_limit] if scenarios_limit else taxonomy["scenarios"]
    for domain in chosen:
        for cap in domain["capabilities"]:
            for scenario in scenarios:
                variants = [(scenario, f) for f in FOCUSES] if with_focuses else [(scenario, None)]
                for scen, focus in variants:
                    slug = skill_slug(domain, cap, scen, focus)
                    base = f"skills/{slug}"
                    writer.add(f"{base}/SKILL.md", render_skill_md(domain, cap, scen, focus), category="skills", kind="content")
                    writer.add(f"{base}/reference/checklist.md", render_checklist(domain, cap, scen, focus), category="skills", kind="content")
                    writer.add(f"{base}/reference/edge_cases.md", render_edge_cases(domain, cap, scen, focus), category="skills", kind="content")
                    writer.add(f"{base}/examples/session.md", render_example(domain, cap, scen, focus), category="skills", kind="content")
    writer.flush()
    writer.save_manifest()
    return writer.summary()


def render_skill_md(domain: dict, cap: dict, scenario: dict, focus: dict | None = None) -> str:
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
    return "\n".join(lines)


def render_checklist(domain: dict, cap: dict, scenario: dict, focus: dict | None = None) -> str:
    rng = stable_rng("checklist", domain["id"], cap["id"], scenario["id"], focus["id"] if focus else "")
    title = f"{cap['name_ar']} ({scenario['name_ar']})"
    if focus:
        title = f"{cap['name_ar']} ({scenario['name_ar']} - {focus['name_ar']})"
    lines = [
        f"# قائمة فحص: {title}",
        "",
        "## قبل التنفيذ",
        "",
    ]
    for c in cap["checks"]:
        lines.append(f"- [ ] {c}")
    lines.append(f"- [ ] السياق مفهوم: {scenario['hint']}")
    if focus:
        lines.append(f"- [ ] البؤرة مراعات: {focus['hint']}")
    lines.append(f"- [ ] المفردات متطابقة مع مجال {domain['name_ar']}")
    lines.append("")
    lines.append("## أثناء التنفيذ")
    lines.append("")
    for step in cap["steps"][:3]:
        lines.append(f"- [ ] {step.strip()}")
    lines.append("- [ ] مفيش خطوة اتخطت في صمت.")
    lines.append("")
    lines.append("## بعد التنفيذ")
    lines.append("")
    lines.append("- [ ] تأكيد نهائي بسطر واحد أو اتنين.")
    lines.append("- [ ] أي تسجيل بيحترم إذن المستخدم.")
    lines.append("- [ ] الأخطاء اتوصفت بالظبط مش بتعميم.")
    lines.append("")
    lines.append("## اللي يخليك توقف")
    lines.append("")
    for e in sample(rng, cap["edge_cases"], 2):
        lines.append(f"- {e}: وقّف واسأل.")
    lines.append("")
    return "\n".join(lines)


def render_edge_cases(domain: dict, cap: dict, scenario: dict, focus: dict | None = None) -> str:
    rng = stable_rng("edge", domain["id"], cap["id"], scenario["id"], focus["id"] if focus else "")
    lines = [
        f"# الحالات الحدية: {cap['name_ar']} - {domain['name_ar']}",
        "",
        f"السياق: {scenario['name_ar']} - {scenario['hint']}",
        "",
    ]
    if focus:
        lines.append(f"البؤرة: {focus['name_ar']} - {focus['hint']}")
        lines.append("")
    for i, edge in enumerate(cap["edge_cases"], 1):
        lines.append(f"## حالة {i}: {edge}")
        lines.append("")
        lines.append("**التصرف الآمن:**")
        lines.append("")
        lines.append("1. وقف التنفيذ التلقائي.")
        lines.append("2. أعد صياغة فهمك للطلب في سطر وأكده.")
        lines.append("3. اقترح أضيق إجراء ممكن واطلب إذن.")
        lines.append("4. سجل اللي حصل بوضوح لو اتنفذ حاجة.")
        lines.append("")
    lines.append("## مبدأ عام")
    lines.append("")
    lines.append("الغلطة الصغيرة المعلومة أفضل من النجاح الكبير المتخيل: لو مش متأكد، اسأل.")
    lines.append("")
    return "\n".join(lines)


def render_example(domain: dict, cap: dict, scenario: dict, focus: dict | None = None) -> str:
    rng = stable_rng("example", domain["id"], cap["id"], scenario["id"], focus["id"] if focus else "")
    obj = pick(rng, domain["objects"])
    action = pick(rng, domain["actions"])
    check = pick(rng, cap["checks"])
    step1, step2 = cap["steps"][0], cap["steps"][-1]
    title = f"{cap['name_ar']} ({scenario['name_ar']})"
    if focus:
        title = f"{cap['name_ar']} ({scenario['name_ar']} - {focus['name_ar']})"
    lines = [
        f"# جلسة مثال: {title}",
        "",
        f"**المستخدم:** {action} {obj} بقى، {scenario['hint']}.",
        "",
        f"**LUNA:** تمام. {step1.strip()} — هبدأ بده.",
        "",
        f"**LUNA (بعد التنفيذ):** خلصت. الفحص الأساسي: {check}.",
        "",
        f"**المستخدم:** طيب ولو {pick(rng, cap['edge_cases'])}؟",
        "",
        "**LUNA:** هنا بوقف وأسأل قبل أي تنفيذ، وباقترح أضيق إجراء آمن،",
        "وبرجّعلك ملخص بكل اللي اتعمل.",
        "",
        f"**LUNA (الخلاصة):** {step2.strip()} — وده اللي خلي الرحلة كاملة.",
        "",
        "---",
        "",
        "ملاحظات تعليمية:",
        "",
        f"- الطلب اتلقى بسيناريو {scenario['name_ar']} فاتعامل معاه بسرعة أكتر.",
        f"- الفحص '{check}' هو اللي منع خطأ متكرر.",
        "- التأكيد الأخير كان قصير ومحدد، مش عمومية.",
        "",
    ]
    if focus:
        lines.extend([
            f"- بؤرة {focus['name_ar']}: {focus['hint']} غيّرت ترتيب الخطوات.",
            "",
        ])
    return "\n".join(lines)


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Generate LUNA agent skills")
    ap.add_argument("--batch", default="skills-manual")
    ap.add_argument("--domains", nargs="*", default=None)
    ap.add_argument("--scenarios-limit", type=int, default=None)
    ap.add_argument("--with-focuses", action="store_true")
    args = ap.parse_args()
    summary = generate(args.batch, args.domains, args.scenarios_limit, args.with_focuses)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
