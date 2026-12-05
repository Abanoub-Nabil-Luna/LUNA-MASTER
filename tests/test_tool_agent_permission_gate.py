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
