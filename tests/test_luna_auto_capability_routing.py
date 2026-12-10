from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from loky_v5_auto_router import should_route_to_agent  # noqa: E402


def test_file_search_requests_route_to_luna_tools_automatically():
    assert should_route_to_agent("ابحثي في الملفات عن عقد VEIO")
    assert should_route_to_agent("ابحثي في ملفاتي عن صور المشروع")
    assert should_route_to_agent("ابحث في ملفاتي عن تقرير الاختبار")


def test_study_source_requests_route_to_luna_tools_automatically():
    assert should_route_to_agent("اسأليني من مصادري عن الفصل الثالث")
    assert should_route_to_agent("دوري في مصادر الدراسة عن قانون نيوتن")
    assert should_route_to_agent("لخصي المحاضرة من ملفاتي")


def test_course_platform_and_lecture_requests_route_to_browser_agent():
    assert should_route_to_agent("ادخلي المنصة وشوفي عندي كام محاضرة")
    assert should_route_to_agent("افتحي موقع المذاكرة واحسبي مدة كل محاضرة")
    assert should_route_to_agent("كملي فحص الكورس من آخر نقطة")


def test_ordinary_chat_does_not_route_to_the_tool_agent():
    assert not should_route_to_agent("صباح الخير يا لونا")
    assert not should_route_to_agent("إيه رأيك في الخطة؟")
