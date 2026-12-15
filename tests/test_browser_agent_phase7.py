# -*- coding: utf-8 -*-
"""اختبارات المرحلة 7: قدرات المتصفح الجديدة فوق الوكيل الموجود بلا استبداله."""
import pytest

from modules.core.agents.loky_browser_agent import (
    BrowserAgentError,
    LUNABrowserAgent,
)


@pytest.fixture()
def fake_page_factory():
    def build(url: str = "https://example.com", title: str = "Page", body: str = ""):
        class FakeLocator:
            def inner_text(self, timeout=None):
                return body

        class FakeMouse:
            def __init__(self, page):
                self.page = page

            def wheel(self, dx, dy):
                self.page.wheels.append((dx, dy))

        class FakePage:
            def __init__(self):
                self.url = url
                self.wheels = []

            def is_closed(self):
                return False

            def title(self):
                return title

            @property
            def locator(self):
                return lambda _sel: FakeLocator()

            @property
            def mouse(self):
                return FakeMouse(self)

        return FakePage()

    return build


def make_agent(**kwargs):
    return LUNABrowserAgent(authorize=lambda name, desc: None, **kwargs)


# ------------------------------------------------------------ التحقق البشري
def test_human_verification_detected_from_url_and_body():
    assert LUNABrowserAgent._detect_human_verification(
        "https://x.com/login?captcha=1", "") is True
    assert LUNABrowserAgent._detect_human_verification(
        "https://x.com/", "Please verify you are human to continue") is True
    assert LUNABrowserAgent._detect_human_verification(
        "https://x.com/", "الرجاء إكمال التحقق البشري") is True
    assert LUNABrowserAgent._detect_human_verification(
        "https://x.com/", "تم اكتشاف كابتشا، أكمل التحقق") is True
    assert LUNABrowserAgent._detect_human_verification(
        "https://x.com/", "اكتب كلمة التحقق الموضحة في الصورة") is True


def test_normal_pages_are_not_flagged():
    assert LUNABrowserAgent._detect_human_verification(
        "https://example.com/article", "وهذا نص عادي عن التحقق من البريد الإلكتروني") is False
    assert LUNABrowserAgent._detect_human_verification("", "") is False


def test_verification_check_asks_user_and_stops(fake_page_factory):
    agent = make_agent()
    page = fake_page_factory(url="https://x.com/verify", body="Complete the captcha to continue")
    agent._context = object()
    agent._page = page
    with pytest.raises(BrowserAgentError) as exc_info:
        agent._check_human_verification()
    assert "human_verification_required" in str(exc_info.value)
    assert "توقفت" in str(exc_info.value)


# ------------------------------------------------------------ المفاتيح المسموحة
def test_key_allowlist_accepts_navigation_keys():
    assert LUNABrowserAgent._safe_key_sequence("Enter") == "enter"
    assert LUNABrowserAgent._safe_key_sequence("ctrl+a") == "ctrl+a"
    assert LUNABrowserAgent._safe_key_sequence("PageDown") == "pagedown"


def test_key_allowlist_refuses_window_and_tab_closing():
    with pytest.raises(BrowserAgentError):
        LUNABrowserAgent._safe_key_sequence("alt+f4")
    with pytest.raises(BrowserAgentError):
        LUNABrowserAgent._safe_key_sequence("ctrl+w")


def test_key_allowlist_refuses_unknown_and_empty():
    with pytest.raises(BrowserAgentError):
        LUNABrowserAgent._safe_key_sequence("")
    with pytest.raises(BrowserAgentError):
        LUNABrowserAgent._safe_key_sequence("powershell")


# ------------------------------------------------------------ التبويبات
def test_list_tabs_marks_active_tab(fake_page_factory):
    agent = make_agent()
    first = fake_page_factory(url="https://a.com", title="A")
    second = fake_page_factory(url="https://b.com", title="B")
    agent._context = type("Ctx", (), {"pages": [first, second]})()
    agent._page = second
    out = agent._list_tabs()
    assert "0." in out and "1." in out
    assert "1. B ←" in out


def test_switch_tab_validates_index(fake_page_factory):
    agent = make_agent()
    first = fake_page_factory(url="https://a.com")
    agent._context = type("Ctx", (), {"pages": [first]})()
    agent._page = first
    with pytest.raises(BrowserAgentError):
        agent._switch_tab(5)
    with pytest.raises(BrowserAgentError):
        agent._switch_tab(-1)


def test_close_tab_refuses_last_tab(fake_page_factory):
    agent = make_agent()
    only = fake_page_factory(url="https://a.com")
    agent._context = type("Ctx", (), {"pages": [only]})()
    agent._page = only
    with pytest.raises(BrowserAgentError) as exc_info:
        agent._close_tab(0)
    assert "آخر تبويب" in str(exc_info.value)


def test_new_tab_blocks_private_addresses(fake_page_factory):
    agent = make_agent()
    with pytest.raises(BrowserAgentError):
        agent.new_tab("http://127.0.0.1:8080/admin")
    with pytest.raises(BrowserAgentError):
        agent.new_tab("http://192.168.1.5/router")


def test_scroll_validates_direction_and_bounds(fake_page_factory):
    agent = make_agent()
    page = fake_page_factory(url="https://a.com")
    agent._context = object()
    agent._page = page
    assert "down" in agent._scroll_page("down", 500)
    assert "up" in agent._scroll_page("up", 999999)
    with pytest.raises(BrowserAgentError):
        agent._scroll_page("left", 100)


def test_tool_specs_include_new_capabilities():
    agent = make_agent()
    names = {spec["name"] for spec in agent.tool_specs()}
    for expected in ("browser_list_tabs", "browser_switch_tab", "browser_new_tab",
                     "browser_close_tab", "browser_scroll", "browser_press_key",
                     "browser_screenshot"):
        assert expected in names, expected
