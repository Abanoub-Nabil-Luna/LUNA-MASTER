"""Encyclopedia/docs generator.

Writes reference articles under ``docs/encyclopedia/generated/<domain>/``:
one article per (domain, capability) plus domain overviews, in the project's
Arabic documentation style (short sections, practical guidance, pitfalls).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework import Writer, pick, sample, stable_rng  # noqa: E402

SPECS = Path(__file__).resolve().parent / "specs" / "taxonomy.json"

INTROS = [
    "المقال ده مرجع عملي لـ {topic}: مش نظري، كل قسم ينتهي بخطوة قابلة للتنفيذ.",
    "خلاصة خبرة الاستخدام في {topic} داخل LUNA: المفاهيم، الأوامر، والفخاخ.",
    "لو هتشتغل على {topic}، ابدأ من هنا: الأساسيات والحدود والفحوصات.",
]

PITFALL_INTROS = [
    "الأخطاء الشائعة في {topic} بتيجي من التسرع مش من صعوبة الموضوع.",
    "معظم مشاكل {topic} بتتكرر بنفس الشكل: دي أشهرها وطريقة تجنبها.",
]


def article_overview(domain: dict) -> str:
    rng = stable_rng("doc-overview", domain["id"])
    lines = [
        f"# مرجع {domain['name_ar']}",
        "",
        pick(rng, INTROS).format(topic=f"مجال {domain['name_ar']}"),
        "",
        "## المفاهيم الأساسية",
        "",
    ]
    for obj in domain["objects"]:
        lines.append(f"- **{obj}**: وحدة أساسية في المجال، بتظهر في معظم الطلبات.")
    lines.append("")
    lines.append("## القدرات المتاحة")
    lines.append("")
    for cap in domain["capabilities"]:
        lines.append(f"- [{cap['name_ar']}](./{cap['id']}.md): {' / '.join(cap['checks'][:2])}.")
    lines.append("")
    lines.append("## الأفعال والتراكيب الشائعة")
    lines.append("")
    lines.append("، ".join(domain["actions"]) + " — دي الأفعال اللي المستخدم بيكتبها فعلاً.")
    lines.append("")
    lines.append("## قبل ما تكمل")
    lines.append("")
    lines.append("اقرأ مقال كل قدرة قبل التنفيذ الأول، وراجع قائمة الحالات الحدية فيه.")
    lines.append("")
    return "\n".join(lines)


def article_capability(domain: dict, cap: dict) -> str:
    rng = stable_rng("doc-cap", domain["id"], cap["id"])
    lines = [
        f"# {cap['name_ar']} ({domain['name_ar']})",
        "",
        pick(rng, INTROS).format(topic=cap["name_ar"]),
        "",
        "## سير العمل المرجعي",
        "",
    ]
    for i, step in enumerate(cap["steps"], 1):
        lines.append(f"{i}. {step.strip()}")
    lines.append("")
    lines.append("## الفحوصات")
    lines.append("")
    for c in cap["checks"]:
        lines.append(f"- {c}: لو فشل، ارجع خطوة وحدة لورا مش من الأول.")
    lines.append("")
    lines.append("## الحالات الحدية")
    lines.append("")
    for e in cap["edge_cases"]:
        lines.append(f"- **{e}** — التصرف: وقف، أكد فهمك، واقترح أضيق إجراء.")
    lines.append("")
    lines.append("## مفردات المجال المرتبطة")
    lines.append("")
    lines.append("، ".join(sample(rng, domain["objects"], 5)) + ".")
    lines.append("")
    lines.append("## من غير مبالغة")
    lines.append("")
    lines.append(pick(rng, PITFALL_INTROS).format(topic=cap["name_ar"]))
    lines.append("")
    lines.append("1. تنفيذ من غير تأكيد لما الطلب يكون غامض.")
    lines.append("2. تعميم حالة خاصة على كل الحالات.")
    lines.append("3. تجاهل السياق الزمني (آخر مرة حصل فيها نفس الطلب).")
    lines.append("")
    return "\n".join(lines)


def article_scenario(domain: dict, scenario: dict) -> str:
    rng = stable_rng("doc-scenario", domain["id"], scenario["id"])
    lines = [
        f"# {domain['name_ar']} في وضع {scenario['name_ar']}",
        "",
        f"الدليل ده بيغطي كل قدرات {domain['name_ar']} كما تنطبق على {scenario['name_ar']}: {scenario['hint']}.",
        "",
        "## القاعدة الذهبية",
        "",
        pick(rng, INTROS).format(topic=f"{domain['name_ar']} في وضع {scenario['name_ar']}"),
        "",
        "## إيقاع العمل المقترح",
        "",
    ]
    for cap in domain["capabilities"]:
        first_step = cap["steps"][0].strip()
        lines.append(f"- **{cap['name_ar']}**: ابدأ بـ «{first_step}»، واختم بفحص «{cap['checks'][0]}».")
    lines.append("")
    lines.append("## أخطاء الوضع تحديدا")
    lines.append("")
    for cap in domain["capabilities"]:
        e = cap["edge_cases"][0]
        lines.append(f"- في {cap['name_ar']}: {e} — التصرف: تأكيد قبل تنفيذ.")
    lines.append("")
    lines.append("## مفردات ترشد المستخدم")
    lines.append("")
    lines.append("، ".join(sample(rng, domain["objects"], 5)) + ".")
    lines.append("")
    lines.append("## خلاصة الوضع")
    lines.append("")
    lines.append(f"في وضع {scenario['name_ar']}، السرعة والوضوح أهم من الشمول: خطوة، فحص، تأكيد.")
    lines.append("")
    return "\n".join(lines)


def generate(batch: str, domains: list[str] | None = None, with_scenarios: bool = False) -> dict:
    taxonomy = json.loads(SPECS.read_text(encoding="utf-8"))
    writer = Writer(batch=batch, generator="docs")
    chosen = [d for d in taxonomy["domains"] if not domains or d["id"] in domains]
    for domain in chosen:
        writer.add(
            f"docs/encyclopedia/generated/{domain['id']}/overview.md",
            article_overview(domain),
            category="docs",
            kind="content",
        )
        for cap in domain["capabilities"]:
            writer.add(
                f"docs/encyclopedia/generated/{domain['id']}/{cap['id']}.md",
                article_capability(domain, cap),
                category="docs",
                kind="content",
            )
        if with_scenarios:
            for scenario in taxonomy["scenarios"]:
                writer.add(
                    f"docs/encyclopedia/generated/{domain['id']}/scenario_{scenario['id']}.md",
                    article_scenario(domain, scenario),
                    category="docs",
                    kind="content",
                )
    writer.flush()
    writer.save_manifest()
    return writer.summary()


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Generate LUNA encyclopedia docs")
    ap.add_argument("--batch", default="docs-manual")
    ap.add_argument("--domains", nargs="*", default=None)
    ap.add_argument("--with-scenarios", action="store_true")
    args = ap.parse_args()
    print(json.dumps(generate(args.batch, args.domains, args.with_scenarios), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
