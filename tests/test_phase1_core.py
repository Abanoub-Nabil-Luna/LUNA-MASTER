import json

from loky_context import (estimate_tokens, total_tokens, ContextManager, call_with_shrink, is_context_error, truncate_middle)
from loky_providers import ProviderRouter, ProviderSpec, ProviderError, default_specs
from loky_memory_plus import SemanticMemory
from loky_cognition import (classify, ThinkingEngine, parse_json, majority, extract_final_answer, grounding_issues, format_result)
from loky_agents import route, Orchestrator, numeric_conflicts, format_council

# ---------------- السياق والتوكنز
def _conv(n, size=400):
    msgs = [{'role': 'system', 'content': 'نظام'}]
    for i in range(n):
        msgs.append({'role': 'user', 'content': f'سؤال رقم {i} ' + 'كلمة ' * size})
        msgs.append({'role': 'assistant', 'content': f'رد رقم {i} ' + 'جواب ' * size})
    msgs.append({'role': 'user', 'content': 'السؤال الأخير المهم'})
    return msgs

def test_token_estimate_sane():
    assert estimate_tokens('') == 0
    assert estimate_tokens('مرحبا بك في لوكي') > estimate_tokens('hi')
    assert estimate_tokens('a' * 400) < estimate_tokens('ا' * 400)

def test_fit_within_budget_keeps_system_and_last_and_summarizes():
    msgs = _conv(20)
    cm = ContextManager(budget=4000)
    out, rep = cm.fit(msgs)
    assert total_tokens(out) <= 4000
    assert out[0]['content'] == 'نظام' and out[-1]['content'] == 'السؤال الأخير المهم'
    assert rep['summarized'] and rep['dropped'] > 0
    assert any('ملخص الكلام القديم' in m['content'] for m in out if m['role'] == 'system')
    assert msgs[1]['content'].startswith('سؤال رقم 0')  # المدخل ما اتعدلش

def test_fit_noop_when_small():
    msgs = [{'role': 'system', 'content': 's'}, {'role': 'user', 'content': 'ازيك'}]
    out, rep = ContextManager(budget=4000).fit(msgs)
    assert out == msgs and not rep['summarized']

def test_fit_truncates_giant_last_message():
    msgs = [{'role': 'system', 'content': 's'}, {'role': 'user', 'content': 'ملف ' * 30000}]
    out, rep = ContextManager(budget=3000).fit(msgs)
    assert total_tokens(out) <= 3000 and rep['truncated'] >= 1

def test_custom_summarizer_used_and_failure_falls_back():
    cm = ContextManager(budget=3000, summarizer=lambda d: 'ملخص النموذج')
    out, _ = cm.fit(_conv(15))
    assert any('ملخص النموذج' in m['content'] for m in out)
    cm2 = ContextManager(budget=3000, summarizer=lambda d: 1 / 0)
    out2, rep2 = cm2.fit(_conv(15))
    assert rep2['summarized'] and total_tokens(out2) <= 3000

def test_call_with_shrink_retries_smaller():
    seen = []
    def fn(m):
        seen.append(total_tokens(m))
        if len(seen) < 3:
            raise RuntimeError('Request too large for model, tokens per minute')
        return 'تمام'
    res, rep = call_with_shrink(fn, _conv(20), ContextManager(budget=9000))
    assert res == 'تمام' and rep['attempt'] == 3 and seen[0] > seen[1] > seen[2]

def test_call_with_shrink_does_not_swallow_other_errors():
    try:
        call_with_shrink(lambda m: (_ for _ in ()).throw(ValueError('bad key')), _conv(2), ContextManager())
        assert False
    except ValueError:
        pass
    assert is_context_error('context length exceeded') and not is_context_error('invalid api key')

# ---------------- المزودين
class FakeTransport:
    def __init__(self, behavior):
        self.behavior, self.calls = behavior, []
    def __call__(self, url, headers, payload, timeout):
        self.calls.append((url, headers, payload))
        return self.behavior(url, headers, payload)

def _ok(url, headers, payload):
    if 'anthropic' in url:
        return {'content': [{'type': 'text', 'text': 'رد anthropic'}]}
    if 'generativelanguage' in url:
        return {'candidates': [{'content': {'parts': [{'text': 'رد gemini'}]}}]}
    return {'choices': [{'message': {'content': 'رد ' + payload['model']}}]}

ENV_ALL = {'GROQ_API_KEY': 'gsk_secretsecret1', 'OPENAI_API_KEY': 'sk-secretsecret2',
           'ANTHROPIC_API_KEY': 'ant-secretsecret3', 'GEMINI_API_KEY': 'gem-secretsecret4'}

def test_primary_provider_is_gemini_per_d06_1():
    """قرار المالك D-06/1: Gemini أساسي في ProviderRouter (أول spec)."""
    t = FakeTransport(_ok)
    r = ProviderRouter(transport=t, env=ENV_ALL, local_probe=lambda s: False)
    text, name = r.chat([{'role': 'user', 'content': 'x'}])
    assert name == 'gemini' and 'generativelanguage' in t.calls[0][0]
    assert default_specs()[0].model in t.calls[0][0]  # موديل gemini في الـURL (لا payload)

def test_failover_when_primary_fails_and_cooldown():
    state = {'t': 0.0}
    def beh(url, headers, payload):
        if 'generativelanguage' in url:
            raise ProviderError('HTTP 429: rate limit', status=429)
        return _ok(url, headers, payload)
    t = FakeTransport(beh)
    r = ProviderRouter(transport=t, env=ENV_ALL, clock=lambda: state['t'], local_probe=lambda s: False)
    text, name = r.chat([{'role': 'user', 'content': 'x'}])
    assert name == 'groq'  # الأساسي gemini فشل 429 → groq
    n_before = len(t.calls)
    r.chat([{'role': 'user', 'content': 'y'}])  # gemini في فترة تبريد: مفيش محاولة عليه
    assert all('generativelanguage' not in c[0] for c in t.calls[n_before:])
    state['t'] = 100.0  # التبريد خلص
    r.chat([{'role': 'user', 'content': 'z'}])
    assert 'generativelanguage' in t.calls[-2][0] or 'generativelanguage' in t.calls[-1][0]

def test_task_routing_prefers_specialist_and_conversions():
    t = FakeTransport(_ok)
    r = ProviderRouter(transport=t, env=ENV_ALL, local_probe=lambda s: False)
    text, name = r.chat([{'role': 'system', 'content': 'نظام'}, {'role': 'user', 'content': 'a'}, {'role': 'user', 'content': 'b'}], task='code')
    assert name == 'anthropic' and text == 'رد anthropic'
    payload = t.calls[-1][2]
    assert payload['system'] == 'نظام' and payload['messages'] == [{'role': 'user', 'content': 'a\n\nb'}]
    assert t.calls[-1][1]['x-api-key'] == 'ant-secretsecret3'
    text, name = r.chat([{'role': 'system', 'content': 's'}, {'role': 'user', 'content': 'a'}], task='summary')
    assert name == 'gemini' and 'key=' not in t.calls[-1][0] and t.calls[-1][2]['systemInstruction']

def test_private_mode_blocks_cloud():
    t = FakeTransport(_ok)
    r = ProviderRouter(transport=t, env=ENV_ALL, local_probe=lambda s: True)
    text, name = r.chat([{'role': 'user', 'content': 'x'}], allow_cloud=False)
    assert name == 'ollama' and all('localhost' in c[0] for c in t.calls)
    r2 = ProviderRouter(transport=t, env=ENV_ALL, local_probe=lambda s: False)
    try:
        r2.chat([{'role': 'user', 'content': 'x'}], allow_cloud=False); assert False
    except ProviderError:
        pass

def test_missing_keys_skipped_and_all_fail_message_has_no_secret():
    def beh(url, headers, payload):
        raise ProviderError('bad key gsk_secretsecret1 used', status=401)
    r = ProviderRouter(transport=FakeTransport(beh), env={'GROQ_API_KEY': 'gsk_secretsecret1'}, local_probe=lambda s: False)
    try:
        r.chat([{'role': 'user', 'content': 'x'}]); assert False
    except ProviderError as e:
        assert 'gsk_secretsecret1' not in str(e) and 'groq' in str(e)
    assert 'مفيش مفتاح' in r.status_report()
    assert 'gsk_secretsecret1' not in r.status_report()

def test_400_does_not_trip_breaker():
    calls = {'n': 0}
    def beh(url, headers, payload):
        calls['n'] += 1
        raise ProviderError('HTTP 413: too large', status=413)
    r = ProviderRouter(transport=FakeTransport(beh), env={'GROQ_API_KEY': 'gsk_secretsecret1'}, local_probe=lambda s: False)
    for _ in range(2):
        try: r.chat([{'role': 'user', 'content': 'x'}])
        except ProviderError: pass
    assert calls['n'] == 2  # حاول في المرتين (مش معطّل)

# ---------------- الذاكرة
def test_memory_add_dedupe_merge(tmp_path):
    m = SemanticMemory(tmp_path)
    assert m.add('المستخدم بيحب كرة القدم والأهلي')['action'] == 'added'
    assert m.add('المستخدم بيحب كرة القدم والأهلي')['action'] == 'duplicate'
    assert m.add('المستخدم بيحب كرة القدم والأهلي جدا')['action'] in ('merged', 'duplicate')
    assert len(m.items) == 1

def test_memory_conflict_resolution_keeps_history(tmp_path):
    m = SemanticMemory(tmp_path)
    m.add('اسمي أحمد')
    r = m.add('اسمي محمود')
    assert r['action'] == 'replaced' and 'أحمد' in r['previous']
    assert len(m.items) == 1 and m.items[0]['history'][0]['text'] == 'اسمي أحمد'
    assert m.add('بشتغل مهندس')['action'] == 'added' and len(m.items) == 2

def test_memory_rejects_secrets(tmp_path):
    m = SemanticMemory(tmp_path)
    assert m.add('كلمة المرور بتاعتي 1234')['action'] == 'rejected'
    assert m.add('my api key is sk-abcdefgh12345')['action'] == 'rejected'
    assert not m.items

def test_memory_search_relevance_and_dialect_tolerance(tmp_path):
    m = SemanticMemory(tmp_path)
    for t in ['المستخدم بيذاكر جيولوجيا تالتة ثانوي', 'المستخدم بيحب القهوة من غير سكر', 'مشروع LOKY بيستخدم PySide6 للواجهة', 'ساكن في القاهرة']:
        m.add(t)
    assert 'جيولوجيا' in m.search('عايز ملخص الجيولوجيا')[0]['text']
    assert 'القهوة' in m.search('بيشرب قهوه ازاي')[0]['text']
    assert 'PySide6' in m.search('الواجهة بتاعة لوكي بتتعمل بايه pyside6')[0]['text']
    assert m.search('xyzxyz') == []
    assert m.context_block('الجيولوجيا').startswith('[ذاكرة LUNA')

def test_memory_persistence_forget_consolidate_correction(tmp_path):
    m = SemanticMemory(tmp_path)
    m.add('ساكن في القاهرة')
    m.learn_from_correction('عاصمة مصر الإسكندرية', 'عاصمة مصر القاهرة')
    assert SemanticMemory(tmp_path).stats()['procedural'] == 1
    assert m.search('عاصمة مصر', kind='procedural')
    m.items.append({'id': 'dup', 'text': 'ساكن في القاهرة', 'kind': 'semantic', 'project': 'personal', 'created': '2030', 'hits': 0})
    assert m.consolidate()['merged'] == 1
    assert m.forget('القاهرة') >= 1

# ---------------- التفكير
class ScriptLLM:
    def __init__(self, replies): self.replies, self.log = list(replies), []
    def __call__(self, messages, task):
        self.log.append((task, messages[-1]['content'][:40]))
        return self.replies.pop(0) if self.replies else 'افتراضي'

def test_classify():
    assert classify('ازيك').complexity == 'simple'
    assert classify('احسب 25*4+10').kind == 'math'
    c = classify('قارن بين بايثون وجافا وحلل المخاطر وقرر الأفضل لمشروع ضخم')
    assert c.complexity == 'complex'
    assert classify('احذف كل الملفات').risks
    assert classify('سعر الدولار النهاردة').needs_search

def test_simple_is_one_call():
    llm = ScriptLLM(['أهلا'])
    res = ThinkingEngine(llm).think('ازيك')
    assert res.calls == 1 and res.answer == 'أهلا'

def test_moderate_critic_triggers_revision():
    llm = ScriptLLM(['مسودة ضعيفة', json.dumps({'score': 40, 'issues': ['ناقص مثال'], 'risks': []}), 'نسخة محسنة'])
    res = ThinkingEngine(llm).think('اشرح الفرق بين list و tuple', depth='medium')
    assert res.answer == 'نسخة محسنة' and 'تصحيح بعد النقد' in res.stages and res.calls == 3
    assert 'ناقص مثال' in res.issues

def test_moderate_good_draft_no_revision():
    llm = ScriptLLM(['مسودة كويسة', json.dumps({'score': 92, 'issues': [], 'risks': []})])
    res = ThinkingEngine(llm).think('اشرح الفرق بين list و tuple', depth='medium')
    assert res.answer == 'مسودة كويسة' and res.calls == 2 and res.confidence == 92

def test_self_consistency_majority_and_low_agreement():
    llm = ScriptLLM(['الحل... الإجابة النهائية: 140', 'الإجابة النهائية: 140', 'الإجابة النهائية: 99'])
    res = ThinkingEngine(llm).think('احسب 35*4', depth='deep')
    assert '140' in res.answer and res.calls == 3 and 70 <= res.confidence <= 95
    llm2 = ScriptLLM(['الإجابة النهائية: 1', 'الإجابة النهائية: 2', 'الإجابة النهائية: 3'])
    res2 = ThinkingEngine(llm2).think('احسب 35*4', depth='deep')
    assert res2.confidence < 65 and res2.issues

def test_bad_critic_output_is_tolerated():
    llm = ScriptLLM(['مسودة', 'مش JSON خالص'])
    res = ThinkingEngine(llm).think('اشرح الفرق بين list و tuple', depth='medium')
    assert res.answer == 'مسودة' and res.confidence == 60

def test_grounding_detects_unsupported_numbers_and_names():
    iss = grounding_issues('الشركة اتأسست 1999 وCEO اسمه Zorblax وعندها 500 موظف', ['الشركة اتأسست سنة 1999 وعندها 300 موظف'])
    assert any('500' in i for i in iss) and any('Zorblax' in i for i in iss) and not any('1999' in i for i in iss)
    llm = ScriptLLM(['عندها 500 موظف'])
    res = ThinkingEngine(llm).think('ازيك', sources=['عندها 300 موظف'])
    assert res.confidence < 70 and 'ملاحظات المراجعة' in format_result(res)

def test_helpers():
    assert parse_json('كلام ```json {"a": 1} ``` تاني') == {'a': 1} and parse_json('لا') == {}
    assert extract_final_answer('بعد الحساب\nالنتيجة: 42') == '42'
    assert majority(['5', '5.', '6']) == ('5', 2 / 3)

# ---------------- الوكلاء
def test_routing():
    assert route('عندي bug في دالة بايثون')[0] == 'coder'
    assert route('لخّص المقال ده')[0] == 'writer'
    assert route('ازيك')[0] == 'writer'
    assert 'planner' in route('عايز خطة خطوات لمشروع', 2)

def test_run_agent_uses_task_type_and_verifier():
    llm = ScriptLLM(['كود الحل', 'سليمة'])
    res = Orchestrator(llm).run('اكتب دالة بايثون تجمع رقمين', verify=True)
    assert res['agent'] == 'coder' and res['answer'] == 'كود الحل' and res['verification'] == 'سليمة'
    assert llm.log[0][0] == 'code'

def test_council_detects_conflicts_and_merges():
    llm = ScriptLLM(['الشركة عندها 300 موظف جدا', 'الشركة عندها 500 موظف جدا',
                     json.dumps({'conflicts': ['اختلاف في عدد الموظفين'], 'agreement': 80}), 'الإجابة الموحدة'])
    res = Orchestrator(llm).council('ابحث عن عدد موظفين الشركة', roles=['researcher', 'web'])
    assert res['final'] == 'الإجابة الموحدة' and len(res['conflicts']) >= 2 and res['agreement'] <= 60
    assert 'تناقضات اتكشفت' in format_council(res)

def test_numeric_conflicts_local():
    a = {'researcher': 'عدد سكان المدينة 500 ألف', 'web': 'عدد سكان المدينة 900 ألف'}
    c = numeric_conflicts(a)
    assert len(c) == 1 and '500' in c[0] and '900' in c[0]
    same = {'researcher': 'الشركة عندها 300 موظف', 'web': 'الشركة عندها 300 موظف'}
    assert numeric_conflicts(same) == []

def test_council_single_answer_and_empty():
    res = Orchestrator(ScriptLLM(['', ''])).council('اكتب مقال', roles=['writer', 'researcher'])
    assert res['final'] == '' and 'مقدرش' in format_council(res)
