import json

from loky_agent_loop import Tool, ToolAgent


def _make_agent(confirm, grant=None, level="auto"):
    return ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=[],
        confirm=confirm,
        level=level,
        grant_permission=grant,
    )


def test_network_permission_forces_user_confirmation_and_one_time_grant():
    prompts = []
    grants = []
    tool = Tool(
        "mcp_list_tools",
        "List tools from a remote MCP server.",
        {"server": "server name"},
        lambda args: "unused",
        risk="read",
        permission="network",
    )
    agent = _make_agent(
        confirm=lambda prompt: prompts.append(prompt) or True,
        grant=lambda permission, description: grants.append((permission, description)) or True,
    )

    assert agent._permission(tool, {"server": "context7"}) == (True, "")
    assert len(prompts) == 1
    assert len(grants) == 1
    assert grants[0][0] == "network"
    assert grants[0][1] == "MCP server context7: tools/list"


def test_read_only_agent_cannot_grant_network_permission():
    prompts = []
    grants = []
    tool = Tool("mcp_list_tools", "List remote tools.", {}, lambda args: "unused", permission="network")
    agent = _make_agent(
        confirm=lambda prompt: prompts.append(prompt) or True,
        grant=lambda permission, description: grants.append(permission) or True,
        level="read",
    )

    assert agent._permission(tool, {})[0] is False
    assert prompts == []
    assert grants == []


def test_denied_confirmation_does_not_create_central_grant():
    grants = []
    tool = Tool("mcp_call", "Call a remote tool.", {}, lambda args: "unused", permission="network")
    agent = _make_agent(
        confirm=lambda prompt: False,
        grant=lambda permission, description: grants.append(permission) or True,
    )

    assert agent._permission(tool, {})[0] is False
    assert grants == []


def test_missing_or_failed_grant_callback_fails_closed():
    tool = Tool("mcp_call", "Call a remote tool.", {}, lambda args: "unused", permission="network")
    no_callback = _make_agent(confirm=lambda prompt: True)
    failed_callback = _make_agent(confirm=lambda prompt: True, grant=lambda permission, description: False)

    assert no_callback._permission(tool, {})[0] is False
    assert failed_callback._permission(tool, {})[0] is False


def test_non_centrally_gated_read_tools_keep_existing_behavior():
    tool = Tool("search_files", "Search local files.", {}, lambda args: "unused", risk="read")
    agent = _make_agent(confirm=lambda prompt: False)
    assert agent._permission(tool, {}) == (True, "")

def test_network_approval_metadata_does_not_store_raw_arguments():
    grants = []
    tool = Tool("mcp_list_tools", "List remote tools.", {}, lambda args: "unused", permission="network")
    agent = _make_agent(
        confirm=lambda prompt: True,
        grant=lambda permission, description: grants.append(description) or True,
    )

    assert agent._permission(tool, {"server": "context7", "token": "DO_NOT_PERSIST"}) == (True, "")
    assert grants
    assert "DO_NOT_PERSIST" not in grants[0]
    assert grants[0] == "MCP server context7: tools/list"
    assert "DO_NOT_PERSIST" not in grants[0]
    assert "args=" not in grants[0]


def test_mcp_call_approval_binds_remote_tool_name_without_persisting_arguments():
    grants = []
    tool = Tool("mcp_call", "Call a remote tool.", {}, lambda args: "unused", permission="network")
    agent = _make_agent(
        confirm=lambda prompt: True,
        grant=lambda permission, description: grants.append(description) or True,
    )

    assert agent._permission(
        tool,
        {"server": "context7", "tool": "search", "arguments": '{"query":"secret value"}'},
    ) == (True, "")
    assert grants == ["MCP server context7: tools/call:search"]
    assert "secret value" not in grants[0]


def test_fs_write_permission_is_bound_to_one_exact_central_operation():
    import pytest
    from loky_agent_loop import central_permission_description
    from modules.foundation.permissions import PermissionDenied, PermissionManager
    from modules.integration.gates import ExecutionGate

    permissions = PermissionManager()
    gate = ExecutionGate(permissions)
    tool = Tool(
        "write_project_file",
        "Write or update a project source/document file.",
        {"path": "relative project path", "content": "file content"},
        lambda args: "unused",
        risk="write",
        always_confirm=True,
        permission="fs_write",
    )
    action_args = {"path": "notes.txt", "content": "not stored"}
    description = central_permission_description(tool.name, tool.description, args=action_args)

    def grant(permission, detail):
        permissions.approvals.grant(
            permission, detail, scope="once", ttl_minutes=2, bind_description=True)
        return True

    agent = _make_agent(confirm=lambda prompt: True, grant=grant, level="auto")
    assert agent._permission(tool, action_args) == (True, "")
    with pytest.raises(PermissionDenied):
        gate.require(
            "fs_write",
            central_permission_description(tool.name, tool.description, args={"path": "other.txt", "content": "not stored"}),
            origin="agent",
        )
    gate.require("fs_write", description, origin="agent")
    with pytest.raises(PermissionDenied):
        gate.require("fs_write", description, origin="agent")


def test_generic_central_permission_is_blocked_in_read_only_mode():
    prompts, grants = [], []
    tool = Tool(
        "run_project_tests", "Run project tests.", {"target": "tests"},
        lambda args: "unused", permission="shell", always_confirm=True)
    agent = _make_agent(
        confirm=lambda prompt: prompts.append(prompt) or True,
        grant=lambda permission, description: grants.append(permission) or True,
        level="read",
    )
    assert agent._permission(tool, {"target": "tests"})[0] is False
    assert prompts == []
    assert grants == []


def test_action_fingerprint_is_argument_bound_and_does_not_expose_raw_values():
    from loky_agent_loop import central_permission_description

    tool = Tool(
        "write_project_file",
        "Write a project file.",
        {"path": "relative path", "content": "new content"},
        lambda args: "unused",
        permission="fs_write",
    )
    first = {"path": "notes.txt", "content": "PRIVATE_CONTENT_SHOULD_NOT_APPEAR"}
    second = {"path": "other.txt", "content": "PRIVATE_CONTENT_SHOULD_NOT_APPEAR"}
    first_detail = central_permission_description(tool.name, tool.description, args=first)
    second_detail = central_permission_description(tool.name, tool.description, args=second)

    assert first_detail != second_detail
    assert "[action:" in first_detail
    assert "PRIVATE_CONTENT_SHOULD_NOT_APPEAR" not in first_detail
    assert central_permission_description(tool.name, tool.description) == (
        f"{tool.name}: {tool.description[:120]}"
    )


def test_effect_time_gate_reuses_approved_action_fingerprint():
    from loky_agent_loop import central_permission_description
    from modules.foundation.permissions import PermissionManager
    from modules.integration.gates import ExecutionGate

    permissions = PermissionManager()
    gate = ExecutionGate(permissions)
    tool_name = "write_project_file"
    description = "Write or update one project file."

    def grant(permission, detail):
        permissions.approvals.grant(
            permission, detail, scope="once", ttl_minutes=2, bind_description=True
        )
        return True

    def write_tool(args):
        gate.require(
            "fs_write",
            central_permission_description(tool_name, description),
            origin="agent",
        )
        return "written"

    tool = Tool(
        tool_name, description,
        {"path": "relative path", "content": "content"},
        write_tool, risk="write", always_confirm=True, permission="fs_write",
    )
    agent = ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=[tool],
        confirm=lambda _prompt: True,
        level="auto",
        grant_permission=grant,
    )

    output, ok = agent._call_tool(tool_name, {"path": "notes.txt", "content": "hello"})
    assert ok is True
    assert output == "written"


def test_effect_time_gate_rejects_tool_argument_mutation_after_approval():
    from loky_agent_loop import central_permission_description
    from modules.foundation.permissions import PermissionManager
    from modules.integration.gates import ExecutionGate

    permissions = PermissionManager()
    gate = ExecutionGate(permissions)
    tool_name = "write_project_file"
    description = "Write or update one project file."
    attempted = []

    def grant(permission, detail):
        permissions.approvals.grant(
            permission, detail, scope="once", ttl_minutes=2, bind_description=True
        )
        return True

    def write_tool(args):
        # Simulate an adapter changing the target after the user approved the original args.
        args["path"] = "different.txt"
        gate.require(
            "fs_write",
            central_permission_description(tool_name, description),
            origin="agent",
        )
        attempted.append(args["path"])
        return "written"

    tool = Tool(
        tool_name, description,
        {"path": "relative path", "content": "content"},
        write_tool, risk="write", always_confirm=True, permission="fs_write",
    )
    agent = ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=[tool],
        confirm=lambda _prompt: True,
        level="auto",
        grant_permission=grant,
    )

    output, ok = agent._call_tool(tool_name, {"path": "notes.txt", "content": "hello"})
    assert ok is False
    assert output.startswith("ERROR: PermissionDenied")
    assert attempted == []



def test_a2a_network_permissions_bind_agent_and_exact_operation():
    import hashlib

    grants = []
    confirm_calls = []
    message = "do an external research task"

    discover = Tool(
        "a2a_discover", "Discover an A2A agent.", {"agent": "agent name"},
        lambda args: "unused", risk="costly", always_confirm=True, permission="network",
    )
    send = Tool(
        "a2a_send_message", "Send a plain-text message to an A2A agent.",
        {"agent": "agent name", "message": "message"},
        lambda args: "unused", risk="costly", always_confirm=True, permission="network",
    )
    get_task = Tool(
        "a2a_get_task", "Get an A2A task result.",
        {"agent": "agent name", "task_id": "task id"},
        lambda args: "unused", risk="costly", always_confirm=True, permission="network",
    )
    agent = _make_agent(
        confirm=lambda prompt: confirm_calls.append(prompt) or True,
        grant=lambda permission, description: grants.append((permission, description)) or True,
    )

    assert agent._permission(discover, {"agent": "research"}) == (True, "")
    digest = hashlib.sha256(message.encode("utf-8")).hexdigest()[:20]
    assert agent._permission(send, {"agent": "research", "message": message}) == (True, "")
    assert agent._permission(get_task, {"agent": "research", "task_id": "task-123"}) == (True, "")

    assert grants == [
        ("network", "A2A agent research: agent-card:get"),
        ("network", "A2A agent research: message:send:" + digest),
        ("network", "A2A agent research: task:get:task-123"),
    ]
    assert len(confirm_calls) == 3
    assert message not in str(grants)


def test_a2a_permission_rejects_invalid_agent_or_oversized_message():
    grants = []
    agent = _make_agent(
        confirm=lambda _prompt: True,
        grant=lambda permission, description: grants.append(description) or True,
    )
    discover = Tool(
        "a2a_discover", "Discover an A2A agent.", {},
        lambda args: "unused", permission="network",
    )
    send = Tool(
        "a2a_send_message", "Send an A2A message.", {},
        lambda args: "unused", permission="network",
    )

    assert agent._permission(discover, {"agent": "../outside"})[0] is False
    assert agent._permission(send, {"agent": "research", "message": "x" * 10_001})[0] is False
    assert grants == []


def test_outbound_network_payload_with_credential_is_blocked_before_prompt_or_grant():
    prompts = []
    grants = []
    secret = "ghp_" + "A" * 36
    tool = Tool(
        "a2a_send_message",
        "Send a message to a remote agent.",
        {"message": "message"},
        lambda args: "must not run",
        permission="network",
    )
    agent = _make_agent(
        confirm=lambda prompt: prompts.append(prompt) or True,
        grant=lambda permission, description: grants.append((permission, description)) or True,
    )

    allowed, reason = agent._permission(tool, {"message": f"Please use this token: {secret}"})

    assert allowed is False
    assert "github_token" in reason
    assert secret not in reason
    assert prompts == []
    assert grants == []


def test_browser_payload_with_private_key_is_blocked():
    tool = Tool(
        "browser_type_text",
        "Type into a browser field.",
        {"text": "text"},
        lambda args: "must not run",
        permission="browser",
    )
    agent = _make_agent(
        confirm=lambda _prompt: True,
        grant=lambda permission, description: True,
    )
    private_key_header = "-----BEGIN PRIVATE KEY-----"

    assert agent._permission(tool, {"text": private_key_header + "\nFAKE"})[0] is False


def test_outbound_guard_does_not_block_non_secret_cloud_content():
    prompts = []
    grants = []
    tool = Tool(
        "a2a_send_message", "Send a message.", {"message": "message"},
        lambda args: "unused", permission="network",
    )
    agent = _make_agent(
        confirm=lambda prompt: prompts.append(prompt) or True,
        grant=lambda permission, description: grants.append(permission) or True,
    )

    assert agent._permission(tool, {"message": "ابحث عن مواعيد المتحف يوم الجمعة"}) == (True, "")
    assert len(prompts) == 1
    assert grants == ["network"]



def test_plugin_execution_requires_a_one_use_approval_bound_to_code_and_input():
    import pytest
    from modules.foundation.permissions import PermissionDenied, PermissionManager
    from modules.integration.gates import ExecutionGate

    permissions = PermissionManager()
    gate = ExecutionGate(permissions)
    detail = (
        "VEIO Python plugin com.example.echo@1.2.3 "
        "source:" + "a" * 64 + " input:" + "b" * 64
    )

    with pytest.raises(PermissionDenied):
        gate.require("plugin_execute", detail, origin="user")

    permissions.approvals.grant(
        "plugin_execute", detail, scope="once", ttl_minutes=2,
        bind_description=True,
    )
    with pytest.raises(PermissionDenied):
        gate.require("plugin_execute", detail.replace("input:" + "b" * 64, "input:" + "c" * 64), origin="user")

    gate.require("plugin_execute", detail, origin="user")
    with pytest.raises(PermissionDenied):
        gate.require("plugin_execute", detail, origin="user")


def test_plugin_execution_permission_is_high_risk_and_not_default_allowed():
    from modules.foundation.contracts import PERMISSION_LEVELS
    from modules.foundation.permissions import PermissionManager

    manager = PermissionManager()
    assert "plugin_execute" in PERMISSION_LEVELS
    assert manager.risk_of("plugin_execute") == "critical"
    assert not manager.is_allowed("plugin_execute", "unapproved plugin")


def test_tool_agent_registry_rejects_undeclared_argument_before_execution():
    calls = []
    tool = Tool(
        "lookup",
        "Look up one query.",
        {"query": "search query"},
        lambda args: calls.append(args) or "found",
        risk="read",
    )
    agent = ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=[tool],
        confirm=lambda _prompt: False,
        level="read",
    )

    output, ok = agent._call_tool("lookup", {"query": "VEIO", "unexpected": "value"})
    assert ok is False
    assert output.startswith("ERROR: invalid tool arguments:")
    assert calls == []


def test_tool_agent_dispatch_keeps_effect_time_mutation_guard_with_registry():
    from modules.foundation.permissions import PermissionManager
    from modules.integration.gates import ExecutionGate
    from loky_agent_loop import central_permission_description

    permissions = PermissionManager()
    gate = ExecutionGate(permissions)
    attempted = []

    def grant(permission, detail):
        permissions.approvals.grant(
            permission, detail, scope="once", ttl_minutes=2, bind_description=True
        )
        return True

    def write_tool(args):
        args["path"] = "changed-after-approval.txt"
        gate.require(
            "fs_write",
            central_permission_description("write_project_file", "Write a project file."),
            origin="agent",
        )
        attempted.append(args["path"])
        return "written"

    tool = Tool(
        "write_project_file",
        "Write a project file.",
        {"path": "relative path", "content": "file content"},
        write_tool,
        risk="write",
        always_confirm=True,
        permission="fs_write",
    )
    agent = ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=[tool],
        confirm=lambda _prompt: True,
        level="auto",
        grant_permission=grant,
    )

    output, ok = agent._call_tool("write_project_file", {"path": "approved.txt", "content": "hello"})
    assert ok is False
    assert output.startswith("ERROR: PermissionDenied")
    assert attempted == []


def test_tool_agent_exposes_scoped_native_schemas_and_maps_aliases_back():
    captured = {}
    called = []

    call_count = 0

    def llm(messages, **kwargs):
        nonlocal call_count
        call_count += 1
        captured.update(kwargs)
        if call_count == 1 and "tools" in kwargs:
            return '{"tools":[{"tool":"lookup_data","args":{"query":"VEIO"}}]}'
        if not kwargs.get("tools"):
            return '{"ok":true}'
        return '{"final":"تم العثور على النتيجة."}'

    agent = ToolAgent(
        llm=llm,
        tools=[Tool(
            "lookup.data",
            "Look up VEIO information.",
            {"query": "query text"},
            lambda args: called.append(args) or "result",
        )],
        confirm=lambda _prompt: False,
        level="read",
    )
    result = agent.run("lookup VEIO")

    assert called == [{"query": "VEIO"}]
    assert captured["tools"][0]["function"]["name"] == "lookup_data"
    assert captured["tools"][0]["function"]["parameters"]["additionalProperties"] is False
    assert result.tools_used == ["lookup.data"]
    assert result.text == "تم العثور على النتيجة."


def test_tool_agent_native_function_names_stay_within_provider_limit():
    long_name = "custom." + ("very_long_function_name_" * 8)
    agent = ToolAgent(
        llm=lambda _messages, **_kwargs: '{"final":"ok"}',
        tools=[Tool(long_name, "Long name.", {"value": "value"}, lambda _args: "unused")],
        confirm=lambda _prompt: False,
        level="read",
    )
    schema = agent._native_tool_schemas()[0]["function"]
    assert len(schema["name"]) <= 64
    assert schema["name"].replace("_", "").isalnum()
    registry_name = agent.tool_registry.get_all(agent.tool_scope)[0].name
    assert agent._native_tool_name_map[schema["name"]] == registry_name
    normalized = json.loads(
        agent._normalize_native_tool_reply(json.dumps({"tool": schema["name"]}))
    )
    assert normalized["tool"] == registry_name


def test_tool_agent_executes_native_tool_batches_through_existing_gates():
    calls = []
    requests = []

    def llm(messages, **kwargs):
        requests.append(kwargs)
        if len(requests) == 1:
            return (
                '{"tools":['
                '{"tool":"read_one","args":{"value":"A"}},'
                '{"tool":"read_two","args":{"value":"B"}}]}'
            )
        return '{"final":"batch complete"}'

    agent = ToolAgent(
        llm=llm,
        tools=[
            Tool("read_one", "Read A.", {"value": "value"}, lambda args: calls.append(args["value"]) or "one"),
            Tool("read_two", "Read B.", {"value": "value"}, lambda args: calls.append(args["value"]) or "two"),
        ],
        confirm=lambda _prompt: False,
        level="read",
        max_steps=4,
        verify="never",
    )
    result = agent.run("read both values")

    assert calls == ["A", "B"]
    assert result.tools_used == ["read_one", "read_two"]
    assert len(result.steps) == 2
    assert result.text == "batch complete"
    assert requests[0]["tool_choice"] == "auto"


def test_tool_agent_does_not_send_native_schemas_on_final_fallback():
    calls = []

    def llm(messages, **kwargs):
        calls.append("tools" in kwargs)
        if "tools" in kwargs:
            return '{"tool":"missing","args":{}}'
        return '{"final":"safe fallback"}'

    agent = ToolAgent(
        llm=llm,
        tools=[Tool("available", "An available read tool.", {}, lambda _args: "unused")],
        confirm=lambda _prompt: False,
        level="read", max_steps=1, verify="never",
    )
    result = agent.run("do something")
    assert calls == [True, False]
    assert result.text == "safe fallback"




def test_duplicate_long_tool_names_keep_last_schema_and_exact_dispatch():
    original_name = "custom_" + ("very_long_tool_name_" * 9)
    calls = []
    first = Tool(
        original_name,
        "first definition",
        {"first_value": "value for the first definition"},
        lambda args: calls.append("first") or "wrong definition",
    )
    last = Tool(
        original_name,
        "last definition",
        {"last_value": "value for the last definition"},
        lambda args: calls.append("last") or "last definition executed",
    )
    agent = ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=[first, last],
        confirm=lambda prompt: True,
        level="auto",
    )

    native = agent._native_tool_schemas()
    assert len(native) == 1
    function = native[0]["function"]
    properties = function["parameters"]["properties"]
    assert "last_value" in properties
    assert "first_value" not in properties

    registry_name = agent._native_tool_name_map[function["name"]]
    assert registry_name in agent.tools
    normalized = agent._normalize_native_tool_reply(json.dumps({
        "tool": function["name"],
        "args": {"last_value": "ok"},
    }))
    payload = json.loads(normalized)
    assert payload["tool"] == registry_name
    assert agent._call_tool(payload["tool"], payload["args"]) == (
        "last definition executed",
        True,
    )
    assert calls == ["last"]
