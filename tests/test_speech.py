import random
from loky_speech import (UtteranceSegmenter, clean_for_speech, fix_transcript, is_hallucination,
                         strip_wake_prefix, InputHistory, boost_level, clean_voicetut_text)

def frames(level, n, seed=0):
    r = random.Random(seed)
    return [[r.uniform(-level, level) for _ in range(320)] for _ in range(n)]

def run(seg, chunks):
    states = []
    for f in chunks:
        states.append(seg.feed(f))
        if states[-1] == 'done':
            break
    return states

def test_segmenter_detects_speech_and_ends_on_silence():
    seg = UtteranceSegmenter()
    st = run(seg, frames(0.002, 20) + frames(0.2, 40) + frames(0.002, 80))
    assert st[-1] == 'done' and 'speaking' in st
    # الجملة متقفلتش بدري: لازم تكون أطول من ثانية صوت+سكوت النهاية
    assert len(seg.audio()) > 16000 * 0.8

def test_segmenter_ignores_click_and_silence():
    seg = UtteranceSegmenter()
    st = run(seg, frames(0.002, 30) + frames(0.2, 6) + frames(0.002, 80) + frames(0.002, 30))
    assert 'done' not in st

def test_segmenter_does_not_cut_pause_inside_sentence():
    seg = UtteranceSegmenter()  # وقفة 400ms جوه الجملة ما تقفلهاش
    st = run(seg, frames(0.002, 20) + frames(0.2, 30) + frames(0.002, 20) + frames(0.2, 30) + frames(0.002, 80))
    assert st.count('done') == 1 and len(st) > 20 + 30 + 20 + 30

def test_clean_for_speech():
    t = "## عنوان\n**مهم**: شوف [الموقع](https://x.com) 😀\n```python\nprint(1)\n```\n- نقطة أولى\n- نقطة تانية\n🌐 مصادر:\nhttps://a.com"
    c = clean_for_speech(t)
    for bad in ('#', '**', 'http', '```', 'print', '😀', 'مصادر', '|'):
        assert bad not in c, bad
    assert 'الموقع' in c and 'ده كود' in c and 'نقطة أولى' in c

def test_clean_for_speech_truncates_at_sentence():
    long = ' '.join(f'ده كلام رقم {i} طويل شوية.' for i in range(200))
    c = clean_for_speech(long, max_chars=300)
    assert len(c) < 360 and c.endswith('وباقي الكلام مكتوب قدامك.') and '.' in c[:-26]

def test_transcript_cleanup():
    assert fix_transcript('اشتركوا في القناة') == ''
    assert fix_transcript('') == ''
    assert fix_transcript('طب طب طب طب طب ايه ده ؟') == 'طب طب ايه ده؟'
    assert fix_transcript('افتح ٣ ملفات') == 'افتح 3 ملفات'
    assert is_hallucination('ده كلام بالعامية المصرية بين صحاب ازيك يا لوكي')
    assert not is_hallucination('عايز اعرف الطقس بكرا')

def test_wake_prefix():
    assert strip_wake_prefix('لوكي افتح كروم') == 'افتح كروم'
    assert strip_wake_prefix('يا لوكي، شغل الموسيقى') == 'شغل الموسيقى'
    assert strip_wake_prefix('لوكي') == 'لوكي'
    assert strip_wake_prefix('افتح لوكي') == 'افتح لوكي'

def test_input_history():
    h = InputHistory()
    h.push('أول'); h.push('تاني'); h.push('تاني')
    assert h.items == ['أول', 'تاني']
    assert h.prev('مسودة') == 'تاني' and h.prev() == 'أول' and h.prev() is None
    assert h.next() == 'تاني' and h.next() == 'مسودة' and h.next() is None

def test_boost_level():
    import numpy as np
    quiet = np.full(100, 0.02, dtype='float32')
    assert abs(boost_level(quiet)).max() > 0.1
    loud = np.full(100, 0.6, dtype='float32')
    assert abs(boost_level(loud)).max() == np.float32(0.6)


def test_voicetut_text_cleanup_handles_whitespace_and_control_characters():
    assert clean_voicetut_text("  ازيك\\n\\tيا   لونا  ") == "ازيك يا لونا"
    assert "\\x00" not in clean_voicetut_text("اه\\x00لا")
    assert len(clean_voicetut_text("ك" * 4000)) == 3000


def test_voicetut_synthesis_adapter_uses_local_engine_and_maps_edge_rate(monkeypatch, tmp_path):
    import loky_speech

    class FakeEngine:
        def __init__(self):
            self.call = None

        def synthesize(self, text, *, speaker, language, output, speed):
            self.call = (text, speaker, language, output, speed)
            with open(output, "wb") as stream:
                stream.write(b"RIFF" + b"0" * 64)

    engine = FakeEngine()
    monkeypatch.setattr(loky_speech, "_get_voicetut_engine", lambda: engine)
    target = tmp_path / "reply.wav"
    result = loky_speech.synthesize_voicetut("  ازيك  يا   لونا  ", str(target),
                                             speaker="Shaker", rate="-5%")
    assert result == str(target.resolve())
    assert engine.call[:3] == ("ازيك يا لونا", "Shaker", "ar")
    assert engine.call[4] == 0.95
    assert target.is_file() and target.stat().st_size > 44
