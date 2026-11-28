"""A bounded, auditable tool-using agent for local study and calculation tasks.

Only three read-only/calculation tools are exposed. It never runs shell commands,
executes model-generated code, accesses arbitrary paths, or sends network requests.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable


class AgentLoopError(RuntimeError):
    pass


def _json_object(text: str) -> dict[str, Any]:
    value = str(text or "").strip()
    value = re.sub(r"^```(?:json)?\s*|\s*```$", "", value, flags=re.I)
    start, end = value.find("{"), value.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Planner did not return a JSON object.")
    parsed = json.loads(value[start:end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("Planner response must be an object.")
    return parsed


class AgentLoop:
    ALLOWED_TOOLS = {"study.search", "knowledge.search", "math.calculate"}

    def __init__(self, project_dir: str | Path, study_suite: Any, knowledge_base: Any,
                 calculator: Callable[[str], Any], llm: Callable[..., str] | None = None):
        self.root = Path(project_dir).resolve()
        self.study_suite = study_suite
        self.knowledge_base = knowledge_base
        self.calculator = calculator
        self.llm = llm
        self.log_path = self.root / "agent_logs" / "agent_runs.jsonl"

    def _plan(self, task: str, max_steps: int) -> list[dict[str, Any]]:
        if not self.llm:
            raise AgentLoopError("لا يوجد نموذج تخطيط متاح حاليًا؛ لم يتم تنفيذ أي أدوات.")
        system = (
            "أنت مخطط لوكيل محلي محدود. أخرج JSON فقط بالشكل "
            '{"steps":[{"tool":"study.search","args":{"query":"..."}}]}. '
            f"استخدم حتى {max_steps} خطوات فقط. study.search وknowledge.search يحتاجان args.query، "
            "أما math.calculate فيحتاج args.expression. الأدوات مسموحة بالأسماء المحددة فقط. "
            "لا تطلب shell أو كتابة ملفات أو فتح مواقع أو تنفيذ كود أو أي أداة أخرى. "
            "استخدم math.calculate فقط لتعبير حسابي صريح بسيط. إذا لا تحتاج أداة أخرج steps فارغة."
        )
        raw = self.llm([{"role": "system", "content": system},
                        {"role": "user", "content": str(task)[:3000]}],
                       purpose="agent_plan", max_tokens=800)
        data = _json_object(raw)
        steps = data.get("steps", [])
        if not isinstance(steps, list):
            raise AgentLoopError("خطة الوكيل غير صالحة.")
        validated = []
        for step in steps[:max_steps]:
            if not isinstance(step, dict) or step.get("tool") not in self.ALLOWED_TOOLS:
                continue
            args = step.get("args", {})
            if not isinstance(args, dict):
                continue
            safe_args = {str(k): str(v)[:500] for k, v in args.items()
                         if k in {"query", "expression"} and isinstance(v, (str, int, float))}
            tool = step["tool"]
            required = "expression" if tool == "math.calculate" else "query"
            if safe_args.get(required, "").strip():
                validated.append({"tool": tool, "args": safe_args})
        return validated

    def _execute(self, step: dict[str, Any]) -> dict[str, Any]:
        tool, args = step["tool"], step["args"]
        if tool == "study.search":
            hits = self.study_suite.search_sources(args["query"], limit=5)
            return {"tool": tool, "ok": True, "results": [
                {"source_id": x.get("source_id"), "source": x.get("source_name"),
                 "page": x.get("page"), "excerpt": x.get("excerpt", "")[:700]}
                for x in hits]}
        if tool == "knowledge.search":
            hits = self.knowledge_base.search(args["query"], limit=5)
            return {"tool": tool, "ok": True, "results": [
                {"path": x.get("path", ""), "excerpt": x.get("excerpt", "")[:700]}
                for x in hits]}
        if tool == "math.calculate":
            return {"tool": tool, "ok": True, "expression": args["expression"],
                    "result": self.calculator(args["expression"])}
        raise AgentLoopError("أداة غير مسموح بها.")

    def _log(self, task: str, steps: list[dict[str, Any]], results: list[dict[str, Any]], error: str = "") -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        row = {"at": datetime.now().astimezone().isoformat(timespec="seconds"),
               "task": str(task)[:1000], "steps": steps, "results": results,
               "error": str(error)[:400]}
        with self.log_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    def run(self, task: str, max_steps: int = 4) -> str:
        task = str(task or "").strip()
        if len(task) < 4:
            raise AgentLoopError("اكتب المهمة بعد الأمر، مثل: نفّذ مهمة: ابحث عن قانون نيوتن واحسب 12*9.8")
        if len(task) > 3000:
            task = task[:3000]
        max_steps = max(1, min(int(max_steps), 4))
        plan = self._plan(task, max_steps)
        results: list[dict[str, Any]] = []
        for step in plan:
            try:
                results.append(self._execute(step))
            except Exception as exc:
                results.append({"tool": step.get("tool", "unknown"), "ok": False,
                                "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
        self._log(task, plan, results)
        evidence = json.dumps(results, ensure_ascii=False, indent=2)[:10000]
        if not self.llm:
            return "نفذت الأدوات المحلية.\n\n" + evidence
        system = (
            "أنت المراجع النهائي لوكيل LOKY. استخدم النتائج المرفقة فقط للمعلومات المسترجعة، "
            "واذكر اسم المصدر ورقم الصفحة إذا وُجدا. لا تخترع نتائج بحث، ولا تغيّر نتائج الحاسبة. "
            "ميّز بين ما تم تنفيذه وما لم يوجد له دليل. إذا كانت النتائج غير كافية فقل ذلك."
        )
        try:
            review_user = f"المهمة: {task}\n\nنتائج الأدوات:\n{evidence}\n\nراجع النتائج وأجب بوضوح."
            answer = self.llm([{"role": "system", "content": system},
                               {"role": "user", "content": review_user}],
                              purpose="agent_review", max_tokens=1400)
            return str(answer).strip() + "\n\nتم تنفيذ الأدوات المسموح بها وتسجيل ملخص التشغيل محليًا."
        except Exception:
            return "تعذر إكمال المراجعة بالنموذج؛ هذه نتائج الأدوات كما هي دون إعادة تفسير:\n\n" + evidence
