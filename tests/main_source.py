# -*- coding: utf-8 -*-
"""مصدر main موحّد لاختبارات العقد المصدرية: main.py + كل الوحدات المستخرجة.

منذ المرحلة 3 (الدفعات 24-25) تُستخرج دوال الواجهة والخدمات حرفيًا إلى
modules/ مع عقود ربط صارمة؛ اختبارات النصوص تفحص هذا النص المركّب كي تبقى
عقودها على نفس المصدر الفعلي بدل تتبع مسارات منقولة في كل ملف.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXTRACTED_PARTS = (
    'services/agent_tools',
    'services/llm_wrappers',
    'services/voice_runtime',
    'services/chat_runtime',
    'services/focus_session',
    'ui/study_menu',
    'ui/feature_centers',
    'ui/integrations_center',
    'ui/semantic_memory_page',
    'ui/settings_slots',
    'ui/improvement_actions',
    'ui/page_actions',
    'ui/windows_status',
)


def main_source() -> str:
    text = (ROOT / 'main.py').read_text(encoding='utf-8')
    for rel in EXTRACTED_PARTS:
        text = text + '\n' + (ROOT / 'modules' / (rel + '.py')).read_text(encoding='utf-8')
    return text
