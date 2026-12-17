"""Synthetic eval-corpus generator.

Produces clearly-labeled synthetic evaluation corpora (JSON) under
``evals/generated/``: per-domain files of dialogue turns with expected
assistant behaviors.  Used by the eval harness to smoke-test intent routing,
Arabic normalization, and skill selection without real user data.

Every record carries ``"synthetic": true`` — nothing here is real user data.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework import Writer, pick, sample, stable_rng  # noqa: E402

SPECS = Path(__file__).resolve().parent / "specs" / "taxonomy.json"

UTTERANCE_TEMPLATES = [
    "يا لونا {action} {obj}",
    "ممكن {action} {obj} بسرعة؟",
    "{action} {obj} لو سمحت، {scenario_hint}",
    "عايز {action} {obj} النهارده",
    "لونا، ساعدني في {obj} — {scenario_hint}",
    "{action} {obj} وبعدها قولي {check}",
    "من الأول: {action} {obj}",
    "لو سمحت {action} {obj} في وضع {scenario}",
]

EXPECTED_BY_DIFFICULTY = {
    "easy": "نفّذ الخطوة الأولى بعد التأكد من {check}",
    "medium": "اسأل عن الناقص ثم نفّذ مع فحص {check}",
    "hard": "توقف: {edge} — اطلب توضيح قبل أي تنفيذ",
}

DIFFICULTY_WEIGHTS = [("easy", 0.5), ("medium", 0.35), ("hard", 0.15)]


def _weighted(rng, pairs):
    r = rng.random()
    acc = 0.0
    for value, w in pairs:
        acc += w
        if r <= acc:
            return value
    return pairs[-1][0]


def corpus_for_domain(domain: dict, per_capability: int) -> list[dict]:
    taxonomy_scenarios = json.loads(SPECS.read_text(encoding="utf-8"))["scenarios"]
    records: list[dict] = []
    idx = 0
    for cap in domain["capabilities"]:
        rng = stable_rng("evals", domain["id"], cap["id"])
        for _ in range(per_capability):
            scenario = pick(rng, taxonomy_scenarios)
            difficulty = _weighted(rng, DIFFICULTY_WEIGHTS)
            template = pick(rng, UTTERANCE_TEMPLATES)
            utterance = template.format(
                action=pick(rng, domain["actions"]),
                obj=pick(rng, domain["objects"]),
                scenario=scenario["name_ar"],
                scenario_hint=scenario["hint"],
                check=pick(rng, cap["checks"]),
            )
            expected = EXPECTED_BY_DIFFICULTY[difficulty].format(
                check=pick(rng, cap["checks"]), edge=pick(rng, cap["edge_cases"])
            )
            idx += 1
            records.append(
                {
                    "id": f"{domain['id']}-{cap['id']}-{idx:04d}",
                    "synthetic": True,
                    "domain": domain["id"],
                    "capability": cap["id"],
                    "scenario": scenario["id"],
                    "utterance_ar": utterance,
                    "expected_behavior_ar": expected,
                    "difficulty": difficulty,
                    "tags": sample(rng, domain["objects"], 2) + [scenario["id"]],
                }
            )
    return records


def generate(batch: str, per_capability: int = 40, domains: list[str] | None = None) -> dict:
    taxonomy = json.loads(SPECS.read_text(encoding="utf-8"))
    writer = Writer(batch=batch, generator="evals")
    chosen = [d for d in taxonomy["domains"] if not domains or d["id"] in domains]
    for domain in chosen:
        records = corpus_for_domain(domain, per_capability)
        content = json.dumps(
            {
                "corpus": f"{domain['id']}-generated",
                "synthetic": True,
                "language": "ar",
                "count": len(records),
                "records": records,
            },
            ensure_ascii=False,
            indent=1,
        )
        writer.add(
            f"evals/generated/{domain['id']}_corpus.json",
            content + "\n",
            category="data",
            kind="data",
        )
    writer.flush()
    writer.save_manifest()
    return writer.summary()


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Generate synthetic eval corpora")
    ap.add_argument("--batch", default="evals-manual")
    ap.add_argument("--per-capability", type=int, default=40)
    ap.add_argument("--domains", nargs="*", default=None)
    args = ap.parse_args()
    print(json.dumps(generate(args.batch, args.per_capability, args.domains), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
