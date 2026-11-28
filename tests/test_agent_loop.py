import json
import math

from loky_agent_loop import AgentLoop, AgentLoopError
from lok_capabilities import safe_calculate


class FakeStudy:
    def __init__(self):
        self.queries = []

    def search_sources(self, query, limit=5):
        self.queries.append(query)
        return [{"source_id": "s1", "source_name": "Physics.pdf", "page": 3,
                 "excerpt": "Force equals mass times acceleration."}]


class FakeKnowledge:
    def __init__(self):
        self.queries = []

    def search(self, query, *, project_id=None, limit=5):
        self.queries.append(query)
        return [{"path": "notes/physics.txt", "excerpt": "F = m a"}]


def test_agent_executes_only_allowlisted_tools_and_logs_evidence(tmp_path):
    study, knowledge = FakeStudy(), FakeKnowledge()
    calls = []

    def fake_llm(messages, *, purpose, max_tokens):
        calls.append(purpose)
        if purpose == "agent_plan":
            return json.dumps({"steps": [
                {"tool": "study.search", "args": {"query": "Newton law"}},
                {"tool": "knowledge.search", "args": {"query": "force"}},
                {"tool": "math.calculate", "args": {"expression": "12*9.8"}},
                {"tool": "shell.run", "args": {"command": "dir"}},
                {"tool": "math.calculate", "args": {"expression": "5+5"}},
            ]})
        return "المصدر يوضح أن القوة تساوي الكتلة في العجلة. ناتج 12×9.8 هو 117.6."

    agent = AgentLoop(tmp_path, study, knowledge, safe_calculate, llm=fake_llm)
    answer = agent.run("ابحث عن قانون نيوتن واحسب 12*9.8", max_steps=4)
    assert "117.6" in answer
    assert study.queries == ["Newton law"]
    assert knowledge.queries == ["force"]
    rows = [json.loads(line) for line in (tmp_path / "agent_logs" / "agent_runs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1
    assert len(rows[0]["steps"]) == 3
    assert math.isclose(rows[0]["results"][2]["result"], 117.6, rel_tol=1e-12)
    assert "shell.run" not in {step["tool"] for step in rows[0]["steps"]}
    assert calls == ["agent_plan", "agent_review"]


def test_agent_rejects_task_without_planner(tmp_path):
    agent = AgentLoop(tmp_path, FakeStudy(), FakeKnowledge(), safe_calculate, llm=None)
    try:
        agent.run("ابحث عن القانون")
    except AgentLoopError as exc:
        assert "لم يتم تنفيذ أي أدوات" in str(exc)
    else:
        raise AssertionError("Agent without a planner must not execute guessed steps")
