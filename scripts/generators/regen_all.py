# -*- coding: utf-8 -*-
"""إعادة توليد كل مخرجات دفعات التوسيع — بنفس أوامر الدفعات الأصلية بالترتيب.

المولدات حتمية (deterministic) — التشغيل ده يعيد إنتاج الملفات المولدة بالظبط:
skills + modules + docs + prompts + evals + transcripts + UI.
الاستخدام: python scripts/generators/regen_all.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

GEN = Path(__file__).resolve().parent
PY = sys.executable

STEPS = [
    # (وصف، أمر)
    ('smoke1 skills', 'gen_skills.py --batch smoke1 --domains productivity --scenarios-limit 2'),
    ('smoke1 modules', 'gen_modules.py --batch smoke1 --domains productivity'),
    ('smoke1 docs', 'gen_docs.py --batch smoke1 --domains productivity'),
    ('smoke1 evals', 'gen_evals.py --batch smoke1 --domains productivity --per-capability 5'),
    ('batch1 skills', 'gen_skills.py --batch batch1'),
    ('batch1 modules', 'gen_modules.py --batch batch1'),
    ('batch1 docs', 'gen_docs.py --batch batch1'),
    ('batch1 evals', 'gen_evals.py --batch batch1 --per-capability 40'),
    ('smoke2 skills', 'gen_skills.py --batch smoke2 --domains media --scenarios-limit 1 --with-focuses'),
    ('batch2 skills', 'gen_skills.py --batch batch2 --with-focuses'),
    ('batch2 prompts', 'gen_prompts.py --batch batch2'),
    ('batch2 docs', 'gen_docs.py --batch batch2 --with-scenarios'),
    ('batch3 evals', 'gen_evals.py --batch batch3 --per-capability 400'),
    ('batch4 evals', 'gen_evals.py --batch batch4 --per-capability 1000'),
    ('batch5 skills', 'gen_skills.py --batch batch5 --with-focuses'),
    ('batch5 prompts', 'gen_prompts.py --batch batch5'),
    ('batch5 docs', 'gen_docs.py --batch batch5 --with-scenarios'),
    ('batch5 transcripts', 'gen_transcripts.py --batch batch5 --per-scenario 10'),
    ('batch6 evals', 'gen_evals.py --batch batch6 --per-capability 1250'),
    ('batch7 transcripts', 'gen_transcripts.py --batch batch7 --per-scenario 12'),
    ('ui all', 'gen_ui.py --areas all --files-per-area 24 --target-lines 950'),
]


def main():
    failures = []
    for label, args in STEPS:
        cmd = [PY, str(GEN / args.split()[0])] + args.split()[1:]
        print(f'>>> {label}: {" ".join(cmd[2:])}', flush=True)
        proc = subprocess.run(cmd, capture_output=True, text=True)
        tail = (proc.stdout or '').strip().splitlines()[-2:]
        for line in tail:
            print('    ' + line, flush=True)
        if proc.returncode != 0:
            failures.append(label)
            print(f'!! FAILED {label}: {(proc.stderr or "")[-400:]}', flush=True)
    if failures:
        print('FAILURES:', failures, flush=True)
        sys.exit(1)
    print('REGEN_ALL_OK', flush=True)


if __name__ == '__main__':
    main()
