# -*- coding: utf-8 -*-
"""أمثلة عقود مرجعية — توضح الفرق بين منفّذ/عقد/مثال بلا ادعاءات.

الهدف: أن يعرف فريق التطوير القادم (Claude/Vibe/ChatGPT) بالضبط شكل التسليم
الصحيح لكل دور. هذه الوحدة **أمثلة** — لا تُحمَّل في التطبيق ولا تُقدَّم كميزة.

- example_provider_manifest (SAMPLE): مُهايئ مزوّد نموذجي بتنفيذ مصغّر حقيقي.
- example_memory_manifest (SAMPLE): ذاكرة قصيرة-المدى بلا تخزين خارجي.
- example_browser_manifest (CONTRACT_ONLY): عقد أتمتة متصفح بلا تنفيذ إطلاقًا.
"""
from __future__ import annotations

from .contracts import (
    CONTRACT_ONLY, SAMPLE, ModuleManifest, require_valid_manifest,
)

# --- مثال 1: مُهايئ مزوّد AI (SAMPLE — يعمل بلا شبكة) ------------------------

example_provider_manifest = require_valid_manifest(ModuleManifest(
    id='example.echo-provider',
    name='Echo Provider (sample)',
    version='0.1.0',
    interface_role='ai_provider',
    implementation_status=SAMPLE,
    entry_point='modules.foundation.examples:EchoProvider',
    description='مثال بسيط: يرد بنفس الرسالة — يوضح شكل عقد المزوّد بلا شبكة.',
    known_limitations='لا يستدعي أي نموذج حقيقي؛ للتعليم فقط.',
    test_evidence='tests/test_foundation_examples.py::test_echo_provider_responds',
))


class EchoProvider:
    """مزوّد نموذجي مصغّر — يحقق الشكل: respond(messages) -> dict موحد."""

    manifest = example_provider_manifest

    def capabilities(self) -> dict:
        return {'streaming': False, 'tools': False, 'vision': False}

    def respond(self, messages: list, **options) -> dict:
        """messages: [{'role': 'user'|'system'|'assistant', 'content': str}]
        يرجع قاموس استجابة موحد (شكل موثق في LUNA_MODULE_CONTRACTS.md)."""
        if not messages or 'content' not in (messages[-1] or {}):
            raise ValueError('last message must carry content')
        return {
            'content': messages[-1]['content'],
            'role': 'assistant',
            'model': 'echo-sample',
            'usage': {'prompt_tokens': 0, 'completion_tokens': 0},
            'provider': 'echo-sample',
        }


# --- مثال 2: محرك ذاكرة قصيرة-المدى (SAMPLE — تخزين داخل الذاكرة فقط) --------

example_memory_manifest = require_valid_manifest(ModuleManifest(
    id='example.short-memory',
    name='Short-term Memory (sample)',
    version='0.1.0',
    interface_role='memory_engine',
    implementation_status=SAMPLE,
    permissions=('memory_write',),
    entry_point='modules.foundation.examples:ShortTermMemory',
    description='ذاكرة جلسة داخل الذاكرة بحد أقصى — توضح عقد التخزين/الاسترجاع.',
    known_limitations='تضيع عند الإغلاق؛ ليست بديلاً عن ذاكرة LUNA الفعلية.',
    test_evidence='tests/test_foundation_examples.py::test_short_term_memory_roundtrip',
))


class ShortTermMemory:
    """ذاكرة جلسة بسيطة بحد أقصى (FIFO) — تنفيذ مصغّر للعقد لا أكثر."""

    manifest = example_memory_manifest

    def __init__(self, capacity: int = 50):
        if capacity < 1:
            raise ValueError('capacity must be >= 1')
        self._capacity = capacity
        self._items: list = []

    def remember(self, key: str, value: str) -> None:
        if not key:
            raise ValueError('key is required')
        self._items = [item for item in self._items if item[0] != key]
        self._items.append((key, value))
        del self._items[:-self._capacity]

    def recall(self, key: str, default: str = '') -> str:
        for k, v in reversed(self._items):
            if k == key:
                return v
        return default

    def forget(self, key: str) -> bool:
        before = len(self._items)
        self._items = [item for item in self._items if item[0] != key]
        return len(self._items) < before


# --- مثال 3: أتمتة متصفح (CONTRACT_ONLY — لا تنفيذ إطلاقًا) ------------------

example_browser_manifest = require_valid_manifest(ModuleManifest(
    id='example.browser-automation',
    name='Browser Automation (contract only)',
    version='0.0.1',
    interface_role='browser_automation',
    implementation_status=CONTRACT_ONLY,
    permissions=('browser', 'network'),
    events_emitted=('screen.context.updated',),
    description='العقد فقط: واجهة أتمتة متصفح بلا أي تنفيذ — انتظر وحدة فعلية.',
    known_limitations='لا يوجد أي كود تنفيذ — موثّق منعاً لتقديم الواجهة كميزة.',
    test_evidence='tests/test_foundation_examples.py::test_browser_contract_is_not_implemented',
))


class BrowserAutomationContract:
    """عقد فقط — كل الطرق ترفع NotImplementedError. لا تقدّمها كميزة عاملة."""

    manifest = example_browser_manifest

    def open(self, url: str) -> None:  # pragma: no cover - عقد موثق فقط
        raise NotImplementedError('browser automation is contract-only in this phase')

    def extract_text(self) -> str:  # pragma: no cover
        raise NotImplementedError('browser automation is contract-only in this phase')
