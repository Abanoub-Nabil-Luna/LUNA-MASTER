import pytest

from veio_tool_registry import ToolDefinition, ToolRegistry, ToolRegistryError


def _search_tool(name="search", response="ok"):
    return ToolDefinition(
        name=name,
        description="test search",
        execute=lambda args: {"result": response, "query": args["query"]},
        parameters_schema={
            "type": "object",
            "properties": {"query": {"type": "string", "minLength": 1, "maxLength": 64}},
            "required": ["query"],
            "additionalProperties": False,
        },
        output_schema={
            "type": "object",
            "properties": {"result": {"type": "string"}, "query": {"type": "string"}},
            "required": ["result", "query"],
            "additionalProperties": False,
        },
    )


def test_schema_rejects_missing_wrong_and_extra_arguments():
    registry = ToolRegistry()
    registry.register(_search_tool())
    with pytest.raises(ToolRegistryError):
        registry.validate("search", {})
    with pytest.raises(ToolRegistryError):
        registry.validate("search", {"query": 7})
    with pytest.raises(ToolRegistryError):
        registry.validate("search", {"query": "valid", "unexpected": True})


def test_child_scope_shadows_parent_and_registration_disposes():
    registry = ToolRegistry()
    registry.register(_search_tool())
    registry.create_scope("study")
    child = ToolDefinition(
        "search", "study-specific search", lambda args: {"result": "study", "query": args["query"]},
        parameters_schema={"type": "object"},
    )
    handle = registry.register(child, scope="study")
    assert registry.get("search", "study").description == "study-specific search"
    assert registry.get("search").description == "test search"
    assert handle.close() is True
    assert handle.close() is False
    assert registry.get("search", "study").description == "test search"


def test_allow_masks_intersect_and_denials_accumulate():
    registry = ToolRegistry()
    registry.register(_search_tool("search"))
    registry.register(ToolDefinition("write", "write", lambda args: "ok"))
    registry.create_scope("agent")
    remove = registry.restrict("agent", allow={"search"})
    assert [item.name for item in registry.get_all("agent")] == ["search"]
    remove()
    assert {item.name for item in registry.get_all("agent")} == {"search", "write"}


def test_duplicate_registration_in_same_scope_is_rejected():
    registry = ToolRegistry()
    registry.register(_search_tool())
    with pytest.raises(ToolRegistryError):
        registry.register(_search_tool())


def test_execution_copies_arguments_and_validates_output():
    registry = ToolRegistry()
    registry.register(_search_tool())
    arguments = {"query": "hello"}
    assert registry.execute("search", arguments) == {"result": "ok", "query": "hello"}
    arguments["query"] = "mutated"
    assert registry.execute("search", {"query": "hello"})["query"] == "hello"


def test_non_json_results_and_invalid_output_schemas_fail_closed():
    registry = ToolRegistry()
    registry.register(ToolDefinition("bad-json", "bad", lambda args: object()))
    with pytest.raises(ToolRegistryError):
        registry.execute("bad-json", {})
    registry.register(ToolDefinition(
        "bad-output", "bad output", lambda args: {"value": 4},
        output_schema={"type": "object", "properties": {"value": {"type": "string"}}},
    ))
    with pytest.raises(ToolRegistryError):
        registry.execute("bad-output", {})


def test_legacy_tool_adapter_rejects_undeclared_argument_names():
    from types import SimpleNamespace

    legacy = SimpleNamespace(
        name="lookup",
        description="Legacy VEIO lookup",
        params={"query": "search query"},
        fn=lambda args: args["query"],
        risk="read",
    )
    registry = ToolRegistry.from_legacy([legacy])
    assert registry.validate("lookup", {"query": "VEIO"}) == {"query": "VEIO"}
    with pytest.raises(ToolRegistryError):
        registry.validate("lookup", {"query": "VEIO", "unexpected": "value"})


def test_prevalidated_dispatch_preserves_the_approved_argument_object():
    received = {}

    def handler(args):
        received["same_object"] = args is admitted
        args["path"] = "changed-after-approval.txt"
        return {"path": args["path"]}

    registry = ToolRegistry()
    registry.register(ToolDefinition(
        "write", "write a file", handler,
        parameters_schema={
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
        output_schema={"type": "object", "properties": {"path": {"type": "string"}}},
    ))
    admitted = registry.validate("write", {"path": "approved.txt"})
    result = registry.execute_prevalidated("write", admitted)
    assert received["same_object"] is True
    assert admitted["path"] == "changed-after-approval.txt"
    assert result == {"path": "changed-after-approval.txt"}


def test_legacy_tool_adapter_rejects_undeclared_argument_names():
    from types import SimpleNamespace

    legacy = SimpleNamespace(
        name="lookup",
        description="Legacy VEIO lookup",
        params={"query": "search query"},
        fn=lambda args: args["query"],
        risk="read",
    )
    registry = ToolRegistry.from_legacy([legacy])
    assert registry.validate("lookup", {"query": "VEIO"}) == {"query": "VEIO"}
    with pytest.raises(ToolRegistryError):
        registry.validate("lookup", {"query": "VEIO", "unexpected": "value"})


def test_prevalidated_dispatch_preserves_the_approved_argument_object():
    received = {}

    def handler(args):
        received["same_object"] = args is admitted
        args["path"] = "changed-after-approval.txt"
        return {"path": args["path"]}

    registry = ToolRegistry()
    registry.register(ToolDefinition(
        "write", "write a file", handler,
        parameters_schema={
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
        output_schema={"type": "object", "properties": {"path": {"type": "string"}}},
    ))
    admitted = registry.validate("write", {"path": "approved.txt"})
    result = registry.execute_prevalidated("write", admitted)
    assert received["same_object"] is True
    assert admitted["path"] == "changed-after-approval.txt"
    assert result == {"path": "changed-after-approval.txt"}
