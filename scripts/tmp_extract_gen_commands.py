# -*- coding: utf-8 -*-
"""يستخرج أوامر المولدات الفعلية من سجل العمليات المحفوظ."""
import json
import io
import re

P = r'C:/Users/abano/.vibe/logs/session/unified/51763863-afeb-4aa4-a618-37be3ee460f1/tool-results/run_typescript-chatcmpl-tool-b502d272189daa56-7ba8dab871c2164a.json'

with io.open(P, encoding='utf-8') as f:
    data = json.load(f)

found = []


def walk(n):
    if isinstance(n, dict):
        for v in n.values():
            walk(v)
    elif isinstance(n, list):
        for v in n:
            walk(v)
    elif isinstance(n, str):
        if 'gen_skills' in n or 'gen_evals' in n or 'gen_docs' in n or 'gen_prompts' in n or 'gen_modules' in n or 'gen_transcripts' in n:
            for m in re.findall(r'python scripts/generators/gen_[a-z_]+\.py[^"\\]*', n):
                found.append(m.strip())


walk(data)
seen = set()
for c in found:
    if c not in seen:
        seen.add(c)
        print(c)
print('===DONE')
