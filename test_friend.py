import json, zipfile
from pathlib import Path
from loky_friend import (AttachmentMemory, clean_facts, is_self_referential_fact, classify_attachment,
                         describe_any_file, recent_dialog_digest, vision_system_prompt, FRIEND_PERSONA)

def test_self_facts_filtered():
    bad = ["I am a language model trained on data up to 2023.", "The model is GPT‑4, released in March 2023.",
           "The assistant cannot provide images directly; it can only describe.", "أنا نموذج لغوي", "لا أستطيع رؤية الشاشة"]
    good = ["المستخدم اسمه أحمد", "بيذاكر جيولوجيا تالتة ثانوي", "User likes football"]
    assert all(is_self_referential_fact(x) for x in bad)
    assert clean_facts(bad + good) == good

def test_real_memory_file():
    memory_file = Path(__file__).resolve().parent / 'memory.json'
    if not memory_file.exists():  # ملف الذاكرة بيتعمل وقت الاستخدام؛ مفيش حاجة تتفحص قبل أول تشغيل
        return
    mem = json.loads(memory_file.read_text(encoding='utf-8'))['facts']
    assert not any(is_self_referential_fact(x) for x in mem)

def test_attachment_memory(tmp_path):
    m = AttachmentMemory(tmp_path)
    m.add('s1', 'a.png', 'image', 'قطة على كنبة', '/x/a.png')
    m.add('s1', 'report.pdf', 'document', 'تقرير مبيعات', '/x/report.pdf')
    m.update_summary('s1', 'a.png', 'قطة رمادي نايمة على كنبة زرقاء')
    out = m.recall('s1')
    assert 'قطة رمادي' in out and 'report.pdf' in out and m.recall('other') == ''
    assert AttachmentMemory(tmp_path).recall('s1') == out  # بيتحفظ على الديسك

def test_classify_and_describe(tmp_path):
    z = tmp_path / 't.zip'
    with zipfile.ZipFile(z, 'w') as f:
        f.writestr('a/b.py', 'print(1)'); f.writestr('__pycache__/x.pyc', 'zz')
    assert classify_attachment(z) == 'archive'
    d = describe_any_file(z)
    assert 'a/b.py' in d and '__pycache__' not in d
    unk = tmp_path / 'x.weird'; unk.write_text('hello friend', encoding='utf-8')
    assert 'hello friend' in describe_any_file(unk)
    binf = tmp_path / 'y.bin'; binf.write_bytes(b'\x00\x01\x02' * 100)
    assert 'ثنائي' in describe_any_file(binf)

def test_digest_and_prompt():
    conv = [{'role': 'system', 'content': 'x'}, {'role': 'user', 'content': 'ازيك\n\n[محتوى الملف: a.py]\nsecret code'},
            {'role': 'assistant', 'content': 'تمام'}]
    d = recent_dialog_digest(conv)
    assert 'secret code' not in d and 'المستخدم' in d
    assert 'صاحب' in FRIEND_PERSONA and 'آخر الكلام' in vision_system_prompt(d, 'مرفق')
