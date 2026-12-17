"""Multi-turn conversation transcript generator.

Emits synthetic, clearly-labeled multi-turn dialogue transcripts under
``evals/generated/transcripts/`` for testing LUNA's conversation state
handling: follow-ups, corrections, confirmations, and topic switches in
Egyptian/MSA Arabic.

Each transcript is a JSON object with turns (user/assistant), per-turn
metadata (intent, capability, scenario), and the synthetic flag.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework import Writer, pick, sample, stable_rng  # noqa: E402

SPECS = Path(__file__).resolve().parent / "specs" / "taxonomy.json"

OPENING_TEMPLATES = [
    "يا لونا، {action} {obj}",
    "ممكن مساعدة في {obj}؟ {scenario_hint}",
    "لونا {action} {obj} من فضلك",
    "عندي موضوع {obj} — نبدأ إزاي؟",
]

FOLLOWUP_TEMPLATES = [
    "طيب وزود {obj} تاني",
    "طب عدّل اللي فات: {check}",
    "إيه رأيك لو غيرنا الأسلوب؟",
    "استنى، قبل ما تكمّل — {check}؟",
    "تمام، كمّل",
    "مش مقنع، وريني تاني",
]

ASSISTANT_ACKS = [
    "تمام، سجلته.",
    "تم — أأكد القليل ده قبل التنفيذ؟",
    "خلاص، اتعمل. الخطوة الجاية: {next}",
    "واضح. هبدأ بـ: {next}",
]

CLOSERS = [
    "خلصنا. لو عايز تعديل قولي.",
    "تم الإغلاق. الملخص محفوظ.",
    "كده تمام. تحت أمرك في أي وقت.",
]


def render_transcript(domain: dict, cap: dict, scenario: dict, rng, idx: int) -> dict:
    turns: list[dict] = []
    turn_id = 0

    def add(role: str, text: str, intent: str | None = None) -> None:
        nonlocal turn_id
        turn_id += 1
        turn: dict = {"id": f"t{turn_id:02d}", "role": role, "text": text}
        if intent:
            turn["intent"] = intent
        turns.append(turn)

    add(
        "user",
        pick(rng, OPENING_TEMPLATES).format(
            action=pick(rng, domain["actions"]),
            obj=pick(rng, domain["objects"]),
            scenario_hint=scenario["hint"],
        ),
        intent=f"{domain['id']}.{cap['id']}",
    )
    add(
        "assistant",
        pick(rng, ASSISTANT_ACKS).format(next=cap["steps"][0].strip()),
    )
    followups = sample(rng, FOLLOWUP_TEMPLATES, rng.randint(2, 4))
    for fu in followups:
        add("user", fu.format(check=pick(rng, cap["checks"]), obj=pick(rng, domain["objects"])))
        add(
            "assistant",
            pick(rng, ASSISTANT_ACKS).format(next=pick(rng, cap["steps"]).strip()),
        )
    add("user", "خلاص كده تمام، شكرا")
    add("assistant", pick(rng, CLOSERS))

    return {
        "id": f"{domain['id']}-{cap['id']}-{scenario['id']}-{idx:04d}",
        "synthetic": True,
        "language": "ar",
        "domain": domain["id"],
        "capability": cap["id"],
        "scenario": scenario["id"],
        "turns": turns,
    }


def generate(batch: str, per_scenario: int = 25, domains: list[str] | None = None) -> dict:
    taxonomy = json.loads(SPECS.read_text(encoding="utf-8"))
    writer = Writer(batch=batch, generator="transcripts")
    chosen = [d for d in taxonomy["domains"] if not domains or d["id"] in domains]
    for domain in chosen:
        transcripts: list[dict] = []
        idx = 0
        for cap in domain["capabilities"]:
            for scenario in taxonomy["scenarios"]:
                for _ in range(per_scenario):
                    rng = stable_rng("transcript", domain["id"], cap["id"], scenario["id"], idx)
                    idx += 1
                    transcripts.append(render_transcript(domain, cap, scenario, rng, idx))
        content = json.dumps(
            {
                "corpus": f"{domain['id']}-transcripts",
                "synthetic": True,
                "language": "ar",
                "count": len(transcripts),
                "transcripts": transcripts,
            },
            ensure_ascii=False,
            indent=1,
        )
        writer.add(
            f"evals/generated/transcripts/{domain['id']}_transcripts.json",
            content + "\n",
            category="data",
            kind="data",
        )
    writer.flush()
    writer.save_manifest()
    return writer.summary()


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Generate synthetic conversation transcripts")
    ap.add_argument("--batch", default="transcripts-manual")
    ap.add_argument("--per-scenario", type=int, default=25)
    ap.add_argument("--domains", nargs="*", default=None)
    args = ap.parse_args()
    print(json.dumps(generate(args.batch, args.per_scenario, args.domains), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
