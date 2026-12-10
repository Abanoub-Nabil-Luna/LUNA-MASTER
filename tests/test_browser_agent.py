from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

import loky_browser_agent as browser_module  # noqa: E402
from loky_browser_agent import (  # noqa: E402
    BrowserAgentError,
    LUNABrowserAgent,
    TOOL_DESCRIPTIONS,
)
from lok_web import WebError  # noqa: E402


class FakeResponse:
    status = 200


class FakeBody:
    def inner_text(self, timeout=None):
        return "Example page content"


class FakeLocator:
    def __init__(self, page, element_id=None):
        self.page = page
        self.element_id = element_id

    def count(self):
        return 1 if self.element_id == 1 else 0

    def evaluate(self, _script):
        return dict(self.page.element_meta)

    def click(self, timeout=None):
        self.page.clicked = self.element_id

    def fill(self, value, timeout=None):
        self.page.filled = (self.element_id, value)


class FakePage:
    def __init__(self):
        self.url = "about:blank"
        self.clicked = None
        self.filled = None
        self.closed = False
        self.element_meta = {
            "tag": "input",
            "type": "text",
            "name": "query",
            "placeholder": "Search",
            "aria": "",
            "autocomplete": "",
        }

    def is_closed(self):
        return self.closed

    def goto(self, url, wait_until=None, timeout=None):
        self.url = url
        return FakeResponse()

    def title(self):
        return "Example Domain"

    def locator(self, selector):
        if selector == "body":
            return FakeBody()
        if selector == '[data-luna-browser-id="1"]':
            return FakeLocator(self, 1)
        return FakeLocator(self, None)

    def evaluate(self, _script):
        return [
            {
                "id": "1",
                "tag": "button",
                "type": "",
                "role": "button",
                "label": "Continue",
                "href": "",
            }
        ]

    def wait_for_load_state(self, *args, **kwargs):
        return None


class FakeContext:
    def __init__(self):
        self.page = FakePage()
        self.pages = [self.page]
        self.route_handler = None
        self.route_pattern = None
        self.websocket_route_handler = None
        self.websocket_route_pattern = None
        self.closed = False

    def route(self, pattern, handler):
        self.route_pattern = pattern
        self.route_handler = handler

    def route_web_socket(self, pattern, handler):
        self.websocket_route_pattern = pattern
        self.websocket_route_handler = handler

    def new_page(self):
        self.pages.append(self.page)
        return self.page

    def close(self):
        self.closed = True


class FakeChromium:
    def __init__(self, context):
        self.context = context
        self.launch_kwargs = None

    def launch_persistent_context(self, **kwargs):
        self.launch_kwargs = kwargs
        return self.context


class FakePlaywright:
    def __init__(self, context):
        self.chromium = FakeChromium(context)
        self.stopped = False

    def stop(self):
        self.stopped = True


class FakeManager:
    def __init__(self, context):
        self.playwright = FakePlaywright(context)

    def start(self):
        return self.playwright


class FakeRoute:
    def __init__(self, url):
        self.request = type("Request", (), {"url": url})()
        self.continued = False
        self.aborted = False

    def continue_(self):
        self.continued = True

    def abort(self):
        self.aborted = True


class FakeWebSocketRoute:
    def __init__(self, url):
        self.url = url
        self.closed = False
        self.connected = False
        self.close_args = None

    def close(self, code=None, reason=None):
        self.closed = True
        self.close_args = (code, reason)

    def connect_to_server(self):
        self.connected = True
        return object()


@pytest.fixture
def fake_browser(tmp_path):
    context = FakeContext()
    manager = FakeManager(context)
    approvals = []
    agent = LUNABrowserAgent(
        authorize=lambda name, description: approvals.append((name, description)),
        profile_dir=tmp_path / "private-profile",
        headless=True,
        playwright_factory=lambda: manager,
    )
    yield agent, context, manager, approvals
    agent.close()


def test_browser_uses_dedicated_profile_and_reuses_one_worker(fake_browser, monkeypatch):
    agent, context, manager, approvals = fake_browser
    monkeypatch.setattr(browser_module, "validate_public_http_url", lambda _url: None)

    result = agent.open_page("https://example.com")
    assert "تم فتح الصفحة" in result
    assert manager.playwright.chromium.launch_kwargs["user_data_dir"].endswith("private-profile")
    assert manager.playwright.chromium.launch_kwargs["accept_downloads"] is False
    assert manager.playwright.chromium.launch_kwargs["service_workers"] == "block"
    assert context.route_pattern == "**/*"
    assert context.websocket_route_pattern == "**/*"
    assert approvals == [("browser_open_page", TOOL_DESCRIPTIONS["browser_open_page"])]

    inspected = agent.inspect_page()
    assert "Example Domain" in inspected
    assert "غير موثوق" in inspected
    assert "id=1" in inspected


def test_browser_gate_denial_happens_before_starting_chromium(tmp_path, monkeypatch):
    created = []

    def factory():
        created.append(True)
        return FakeManager(FakeContext())

    agent = LUNABrowserAgent(
        authorize=lambda _name, _description: (_ for _ in ()).throw(PermissionError("denied")),
        profile_dir=tmp_path / "profile",
        playwright_factory=factory,
    )
    with pytest.raises(PermissionError):
        agent.open_page("https://example.com")
    assert created == []
    assert agent._thread is None
    agent.close()


def test_private_url_is_rejected_before_navigation(fake_browser, monkeypatch):
    agent, context, _manager, _approvals = fake_browser

    def reject(url):
        if "127.0.0.1" in url:
            raise WebError("private addresses blocked")

    monkeypatch.setattr(browser_module, "validate_public_http_url", reject)
    with pytest.raises(BrowserAgentError, match="private addresses"):
        agent.open_page("http://127.0.0.1:8000")
    assert context.page.url == "about:blank"


def test_network_route_guard_fails_closed_on_private_and_unvalidated_urls(monkeypatch):
    route = FakeRoute("http://169.254.169.254/latest/meta-data/")
    monkeypatch.setattr(
        browser_module,
        "validate_public_http_url",
        lambda _url: (_ for _ in ()).throw(WebError("private host")),
    )
    LUNABrowserAgent._guard_route(route)
    assert route.aborted is True
    assert route.continued is False

    route = FakeRoute("file:///C:/Users/private.txt")
    LUNABrowserAgent._guard_route(route)
    assert route.aborted is True


def test_websocket_guard_blocks_private_and_unsupported_destinations(monkeypatch):
    def reject(url):
        if "127.0.0.1" in url or "169.254.169.254" in url:
            raise WebError("private host")

    monkeypatch.setattr(browser_module, "validate_public_http_url", reject)
    for url in (
        "ws://127.0.0.1:8000/socket",
        "wss://169.254.169.254/latest",
        "ftp://example.com/socket",
    ):
        route = FakeWebSocketRoute(url)
        LUNABrowserAgent._guard_websocket(route)
        assert route.closed is True
        assert route.connected is False
        assert route.close_args[0] == 1008


def test_websocket_guard_validates_public_wss_as_https(monkeypatch):
    checked = []
    monkeypatch.setattr(
        browser_module,
        "validate_public_http_url",
        lambda url: checked.append(url),
    )
    route = FakeWebSocketRoute("wss://socket.example.com/events")
    LUNABrowserAgent._guard_websocket(route)

    assert checked == ["https://socket.example.com/events"]
    assert route.connected is True
    assert route.closed is False


def test_click_requires_numbered_element_and_reports_page(fake_browser):
    agent, context, _manager, approvals = fake_browser
    result = agent.click_element(1)
    assert context.page.clicked == 1
    assert "تم الضغط" in result
    assert approvals[-1] == ("browser_click_element", TOOL_DESCRIPTIONS["browser_click_element"])


def test_type_text_allows_regular_fields_and_blocks_passwords(fake_browser):
    agent, context, _manager, _approvals = fake_browser
    result = agent.type_text(1, "hello world")
    assert "تم إدخال النص" in result
    assert context.page.filled == (1, "hello world")

    context.page.element_meta["type"] = "password"
    with pytest.raises(BrowserAgentError, match="كلمات المرور"):
        agent.type_text(1, "do-not-store-this")


def test_type_text_blocks_token_and_payment_fields(fake_browser):
    agent, context, _manager, _approvals = fake_browser
    context.page.element_meta.update({
        "type": "text",
        "name": "api_token",
        "placeholder": "",
        "aria": "",
        "autocomplete": "",
    })
    with pytest.raises(BrowserAgentError, match="الرموز"):
        agent.type_text(1, "secret")


def test_tool_specs_require_central_browser_approval(fake_browser):
    agent, _context, _manager, _approvals = fake_browser
    specs = agent.tool_specs()
    assert {item["name"] for item in specs} == {
        "browser_open_page",
        "browser_inspect_page",
        "browser_collect_lectures",
        "browser_scan_course",
        "browser_click_element",
        "browser_type_text",
    }
    assert all(item["permission"] == "browser" for item in specs)
    assert all(item["always_confirm"] is True for item in specs)


def test_accessibility_inspection_includes_semantics_without_field_values(fake_browser):
    agent, context, _manager, _approvals = fake_browser
    context.page.evaluate = lambda _script: {
        "elements": [{
            "id": "1", "tag": "button", "type": "", "role": "button",
            "label": "Continue", "href": "https://example.com/continue",
            "checked": "true", "expanded": "false", "selected": "", "required": False,
        }],
        "headings": [{"level": 1, "text": "Account settings"}],
        "landmarks": [{"role": "main", "name": "Profile"}],
    }
    result = agent.inspect_page()
    assert "العناوين الدلالية" in result and "H1: Account settings" in result
    assert "مناطق الوصول" in result and "main: Profile" in result
    assert "checked=true" in result and "expanded=false" in result


def test_browser_inspection_script_never_reads_field_values_or_url_queries():
    script = browser_module._INSPECT_SCRIPT
    assert "el.value" not in script
    assert "url.search" not in script
    assert "url.hash" not in script
    assert "aria-labelledby" in script
    assert "aria-expanded" in script
    assert "aria-checked" in script


def test_browser_inspection_preserves_legacy_list_snapshot(fake_browser):
    agent, context, _manager, _approvals = fake_browser
    result = agent.inspect_page()
    assert "id=1" in result
    assert "Continue" in result


def test_browser_page_summaries_redact_query_and_fragment_tokens(fake_browser):
    agent, context, _manager, _approvals = fake_browser
    context.page.url = "https://example.com/account?access_token=secret-value#session-secret"
    result = agent.inspect_page()
    assert "https://example.com/account" in result
    assert "access_token" not in result
    assert "secret-value" not in result
    assert "session-secret" not in result


def test_scan_course_dispatch_forwards_saved_resume_url(fake_browser, monkeypatch):
    agent, _context, _manager, _approvals = fake_browser
    calls = []

    def fake_scan(course, max_lectures, resume_url=""):
        calls.append((course, max_lectures, resume_url))
        return "scan-result"

    monkeypatch.setattr(agent, "_scan_course", fake_scan)
    result = agent._execute(
        "scan_course",
        {
            "course": "فيزياء",
            "max_lectures": 20,
            "resume_url": "https://school.example.com/course?page=3",
        },
    )

    assert result == "scan-result"
    assert calls == [("فيزياء", 20, "https://school.example.com/course?page=3")]


def test_course_scan_dispatch_gets_a_long_but_bounded_wait(fake_browser, monkeypatch):
    agent, _context, _manager, _approvals = fake_browser

    class WaitProbe:
        def __init__(self):
            self.timeout = None

        def wait(self, timeout=None):
            self.timeout = timeout
            return True

    class QueueProbe:
        def __init__(self):
            self.command = None

        def put(self, command):
            self.command = command
            command.result = "ok"
            command.done = WaitProbe()

    queue = QueueProbe()
    monkeypatch.setattr(agent, "_ensure_worker", lambda: queue)

    assert agent._dispatch("scan_course", course="فيزياء") == "ok"
    assert queue.command.done.timeout == 270

    assert agent._dispatch("inspect") == "ok"
    assert queue.command.done.timeout == 45

def test_moodle_activity_extractor_parses_durations_embedded_in_titles():
    """Run the real DOM extraction script in Chromium against Moodle-like activity rows."""
    playwright_api = pytest.importorskip("playwright.sync_api")
    with playwright_api.sync_playwright() as playwright:
        launch_options = {"headless": True}
        if sys.platform.startswith("linux"):
            launch_options["args"] = ["--no-sandbox"]
        try:
            browser = playwright.chromium.launch(**launch_options)
        except Exception as exc:
            pytest.skip(f"Chromium is not installed in this environment: {type(exc).__name__}")
        try:
            page = browser.new_page()
            page.set_content(
                """
                <main>
                  <h1>Digital Literacy</h1>
                  <ul>
                    <li class="activity">
                      <a href="/mod/url/view.php?id=180">Full Youtube video (17 mins)</a>
                    </li>
                    <li class="activity">
                      <a href="/mod/page/view.php?id=161">Video introduction</a>
                    </li>
                    <li class="activity">
                      <a href="/mod/page/view.php?id=182">محاضرة الوحدة (1 ساعة و 5 دقائق)</a>
                    </li>
                  </ul>
                </main>
                """
            )
            snapshot = page.evaluate(browser_module._LECTURE_EXTRACT_SCRIPT)
        finally:
            browser.close()

    entries = {item["title"]: item for item in snapshot["entries"]}
    english = entries["Full Youtube video (17 mins)"]
    arabic = entries["محاضرة الوحدة (ساعة و 5 دقائق)"]
    assert english["duration_seconds"] == 17 * 60
    assert arabic["duration_seconds"] == 65 * 60
    assert english["status"] == "observed"
    assert arabic["status"] == "observed"
    assert entries["Video introduction"]["duration_seconds"] is None

