"""DAG dependency-graph validator: cycles, order, and depths (pure, exact).

Validates a directed acyclic dependency graph the way LUNA's workflow tools
need: every dependency must exist, no node depends on itself, no cycles —
وعند وجود حلقة يُعاد مسارها الحرفي لا مجرد "توجد حلقة". الترتيب الطوبولوجي
حتمي: التعادل يُحل بترتيب الإدخال، فلا مفاجآت بين تشغيلين.

Design:
- GraphSpec: عقد بمعرفات فريدة وقوائم اعتماد؛
- validate(): أكواد مشاكل دقيقة (عقدة مكررة، اعتماد مجهول، اعتماد ذاتي،
  حلقة بمسارها)؛
- topo_order(): ترتيب حتمي أو خطأ رمز cycle_detected مع المسار؛
- roots()/leaves()/depth_of(): مساعدات حقيقية للفرز والعرض؛
- render_validation: تقرير عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود صارمة.
_MAX_NODES = 1000
_MAX_DEPS = 50
_MAX_ID = 120


class GraphError(ValueError):
    """خطأ استخدام مدقق المخطط: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class GraphNode:
    """عقدة: معرف فريد وقائمة اعتماد (معرفات يجب إنجازها أولًا)."""

    node_id: str
    depends_on: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.node_id, str) or not self.node_id.strip() or len(self.node_id) > _MAX_ID:
            raise GraphError("node_id_invalid", "معرف العقدة نص غير فارغ ضمن السقف")
        if not isinstance(self.depends_on, tuple):
            raise GraphError("deps_invalid", "الاعتماديات مجموعة صفوف")
        if len(self.depends_on) > _MAX_DEPS:
            raise GraphError("too_many_deps", "عدد الاعتماديات يتجاوز السقف: " + str(_MAX_DEPS))
        if len(set(self.depends_on)) != len(self.depends_on):
            raise GraphError("deps_duplicate", "الاعتماديات يجب أن تكون فريدة داخل العقدة")
        if self.node_id in self.depends_on:
            raise GraphError("self_dependency", "العقدة تعتمد على نفسها: " + self.node_id)


@dataclass(frozen=True)
class GraphValidation:
    """نتيجة تحقق: مشاكل مرتبة حتميًا + ترتيب طوبولوجي عند السلامة."""

    issues: tuple[str, ...]
    order: tuple[str, ...]
    cycle_path: tuple[str, ...]


class GraphSpec:
    """مخطط تبعيات: بناء محقق، كشف حلقات بمسار، وترتيب حتمي."""

    def __init__(self, nodes: list[GraphNode]) -> None:
        if not isinstance(nodes, list):
            raise GraphError("nodes_invalid", "العقد يجب أن تكون قائمة")
        if len(nodes) > _MAX_NODES:
            raise GraphError("too_many_nodes", "عدد العقد يتجاوز السقف: " + str(_MAX_NODES))
        self._nodes: dict[str, GraphNode] = {}
        self._insertion: list[str] = []
        for node in nodes:
            if not isinstance(node, GraphNode):
                raise GraphError("node_invalid", "كل عنصر يجب أن يكون GraphNode")
            if node.node_id in self._nodes:
                raise GraphError("node_duplicate", "معرف عقدة مكرر: " + node.node_id)
            self._nodes[node.node_id] = node
            self._insertion.append(node.node_id)

    def __len__(self) -> int:
        return len(self._nodes)

    def node(self, node_id: str) -> GraphNode:
        node = self._nodes.get(node_id)
        if node is None:
            raise GraphError("node_unknown", "لا عقدة بهذا المعرف: " + node_id)
        return node

    def _structural_issues(self) -> list[str]:
        issues: list[str] = []
        for node_id in self._insertion:
            node = self._nodes[node_id]
            for dep in node.depends_on:
                if dep not in self._nodes:
                    issues.append("unknown_dependency:" + node_id + ":" + dep)
        return issues

    def _find_cycle(self) -> tuple[str, ...]:
        """يكتشف حلقة ويعيد مسارها الحرفي (حتى إغلاقها)، أو فارغًا."""
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {node_id: WHITE for node_id in self._insertion}
        stack: list[str] = []

        def visit(node_id: str) -> tuple[str, ...]:
            color[node_id] = GRAY
            stack.append(node_id)
            for dep in self._nodes[node_id].depends_on:
                if dep not in self._nodes:
                    continue
                if color[dep] == GRAY:
                    start = stack.index(dep)
                    return tuple(stack[start:])
                if color[dep] == WHITE:
                    cycle = visit(dep)
                    if cycle:
                        return cycle
            stack.pop()
            color[node_id] = BLACK
            return ()

        for node_id in self._insertion:
            if color[node_id] == WHITE:
                cycle = visit(node_id)
                if cycle:
                    return cycle
        return ()

    def validate(self) -> GraphValidation:
        """يتحقق من البنية والحلقات؛ السليم يعيد الترتيب الحتمي."""
        issues = self._structural_issues()
        cycle = self._find_cycle() if not issues else ()
        if cycle:
            issues.append("cycle_detected")
            return GraphValidation(issues=tuple(issues), order=(), cycle_path=cycle)
        order = self._topo_order()
        return GraphValidation(issues=tuple(issues), order=order, cycle_path=())

    def _topo_order(self) -> tuple[str, ...]:
        """ترتيب طوبولوجي حتمي: التعادل بترتيب الإدخال (Kahn بجذور مرتبة)."""
        remaining_deps = {node_id: set(self._nodes[node_id].depends_on) for node_id in self._insertion}
        order: list[str] = []
        placed = set()
        pending = [node_id for node_id in self._insertion]
        while pending:
            ready = [node_id for node_id in pending if remaining_deps[node_id] <= placed]
            if not ready:
                return ()
            for node_id in ready:
                order.append(node_id)
                placed.add(node_id)
            pending = [node_id for node_id in pending if node_id not in placed]
        return tuple(order)

    def topo_order(self) -> tuple[str, ...]:
        """الترتيب الحتمي أو خطأ رمزي عند وجود حلقة."""
        validation = self.validate()
        if validation.cycle_path:
            raise GraphError("cycle_detected", "حلقة: " + " → ".join(validation.cycle_path))
        if validation.issues:
            raise GraphError(validation.issues[0], "المخطط يحوي مشاكل بنيوية: " + validation.issues[0])
        return validation.order

    def roots(self) -> tuple[str, ...]:
        """عقد بلا اعتماديات، بترتيب الإدخال."""
        return tuple(node_id for node_id in self._insertion if not self._nodes[node_id].depends_on)

    def leaves(self) -> tuple[str, ...]:
        """عقد لا يعتمد عليها أحد، بترتيب الإدخال."""
        depended: set[str] = set()
        for node in self._nodes.values():
            depended.update(node.depends_on)
        return tuple(node_id for node_id in self._insertion if node_id not in depended)

    def depth_of(self, node_id: str) -> int:
        """عمق العقدة: أطول سلسلة اعتماد تصل إليها (الجذر = 0)."""
        node = self.node(node_id)
        if not node.depends_on:
            return 0
        return 1 + max(self.depth_of(dep) for dep in node.depends_on)


def render_validation(graph: GraphSpec) -> str:
    """يرندر نتيجة التحقق عربيًا بشكل حتمي."""
    if not isinstance(graph, GraphSpec):
        raise GraphError("graph_invalid", "المُرندَر يتطلب GraphSpec")
    validation = graph.validate()
    if validation.cycle_path:
        head = "تحقق المخطط — غير صالح | حلقة: " + " → ".join(validation.cycle_path)
    elif validation.issues:
        head = "تحقق المخطط — غير صالح | مشاكل: " + str(len(validation.issues))
    else:
        head = "تحقق المخطط — صالح | ترتيب: " + " → ".join(validation.order)
    lines = [head]
    for issue in validation.issues:
        if not issue.startswith("cycle_detected"):
            lines.append("! " + issue)
    return "\n".join(lines)


__all__ = [
    "GraphError",
    "GraphNode",
    "GraphValidation",
    "GraphSpec",
    "render_validation",
]
