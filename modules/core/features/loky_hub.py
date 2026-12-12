"""LOKY hub: the six working domains wired into the existing foundation.

Domains: agents, reasoning, memory, search, coding, computer control.

Nothing here replaces an existing component. The hub only *connects* them:
  * registers explicit tools in the foundation's ActionToolRegistry
    (which was empty), each behind the existing SecurityPolicy;
  * registers matching handlers in the TaskOrchestrator, so an agent task
    can use those tools (`tool.<name>` actions) with the same approval gate;
  * offers one `route()` that tells which domains and core systems a
    request touches, and one `search()` across memory, local knowledge and
    recorded sources.

The chat model and the existing chat-driven flows are not touched.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    'agents': ('مهمة', 'مهام', 'وكيل', 'خطة', 'خطط', 'جدولة', 'نفذ', 'سير عمل', 'task', 'plan', 'agent'),
    'reasoning': ('قارن', 'قرر', 'حلل', 'لماذا', 'الأفضل', 'سيناريو', 'قيّم', 'استنتج', 'analyze', 'compare'),
    'memory': ('تذكر', 'ذاكرة', 'احفظ', 'قلت لك', 'remember', 'memory'),
    'search': ('ابحث', 'بحث', 'مصدر', 'دور على', 'search', 'find'),
    'coding': ('كود', 'برنامج', 'دالة', 'بايثون', 'python', 'bug', 'خطأ برمجي', 'اختبار', 'ريبو', 'code'),
    'computer': ('افتح', 'شغل', 'أغلق', 'نافذة', 'ملف', 'مجلد', 'الشاشة', 'تطبيق', 'open', 'launch'),
}

DOMAIN_SYSTEMS: dict[str, tuple[str, ...]] = {
    'agents': ('agent_orchestrator', 'cognitive_core'),
    'reasoning': ('cognitive_core', 'knowledge_truth'),
    'memory': ('unified_memory',),
    'search': ('knowledge_truth', 'unified_memory'),
    'coding': ('reliability_recovery', 'action_tool_layer'),
    'computer': ('action_tool_layer', 'security_governance'),
}

DOMAIN_LABELS = {
    'agents': 'الوكلاء والمهام', 'reasoning': 'التفكير', 'memory': 'الذاكرة',
    'search': 'البحث', 'coding': 'البرمجة', 'computer': 'التحكم بالكمبيوتر',
}

# tool name -> (domain, description, risk)
TOOL_SPECS: dict[str, tuple[str, str, str]] = {
    'memory.recall': ('memory', 'استرجاع من الذاكرة الموحدة وحقائق المستخدم', 'low'),
    'knowledge.search': ('search', 'بحث في قاعدة المعرفة المحلية المفهرسة', 'low'),
    'reasoning.brief': ('reasoning', 'إحاطة بالطلب وتحديد المجالات والأنظمة المعنية', 'low'),
    'agents.create_task': ('agents', 'إنشاء مهمة متعددة الخطوات (لا تُنفَّذ تلقائيًا)', 'low'),
    'agents.list_tasks': ('agents', 'عرض المهام المحفوظة', 'low'),
    'code.diagnose': ('coding', 'فحص ملف Python داخل مجلد المشروع دون تنفيذه', 'low'),
    'computer.execute': ('computer', 'تنفيذ أمر تحكم آمن بالكمبيوتر (يحتاج موافقة صريحة)', 'high'),
}


class UnifiedHub:
    def __init__(self, foundation: Any, architecture: Any, *, project_dir: str | Path,
                 knowledge: Any = None, safety: Any = None,
                 execute_command: Callable[[str], Any] | None = None,
                 check_python: Callable[[str | Path], list[str]] | None = None,
                 facts_getter: Callable[[], list[str]] | None = None):
        self.foundation = foundation
        self.architecture = architecture
        self.project_dir = Path(project_dir).resolve()
        self.knowledge = knowledge
        self.safety = safety
        self.execute_command = execute_command
        self.check_python = check_python
        self.facts_getter = facts_getter or (lambda: [])
        self._registered = False

    # ---- helpers --------------------------------------------------
    def _audit(self, event: str, details: dict[str, Any]) -> None:
        audit = getattr(self.safety, 'audit', None)
        if callable(audit):
            try:
                audit(event, details)
            except Exception:
                pass

    def _inside_project(self, path: str | Path) -> Path:
        resolved = Path(path).expanduser().resolve()
        if not resolved.is_relative_to(self.project_dir):
            raise PermissionError('المسار خارج مجلد المشروع؛ هذه الأداة تفحص ملفات المشروع فقط.')
        return resolved

    # ---- reasoning / routing -------------------------------------
    def domains_for(self, request: str) -> list[str]:
        text = str(request or '').casefold()
        hits = {d: sum(1 for k in kws if k.casefold() in text) for d, kws in DOMAIN_KEYWORDS.items()}
        return [d for d, n in sorted(hits.items(), key=lambda kv: -kv[1]) if n > 0]

    def route(self, request: str) -> dict[str, Any]:
        """Which domains and core systems a request touches, plus the cognitive brief."""
        brief = self.foundation.cognitive.brief(request)
        domains = self.domains_for(request) or ['reasoning']
        systems: list[str] = []
        for d in domains:
            for s in DOMAIN_SYSTEMS[d]:
                if s not in systems:
                    systems.append(s)
        if 'security_governance' not in systems and set(domains) & {'computer', 'coding'}:
            systems.append('security_governance')
        return {'domains': domains, 'systems': systems, 'brief': brief,
                'needs_plan': bool(brief.get('requires_plan')) or len(domains) >= 3}

    def route_report(self, request: str) -> str:
        r = self.route(request)
        brief = r['brief']
        lines = [
            'توجيه الطلب (تحليل محلي، لا يُرسل لأي خدمة):',
            '• المجالات: ' + '، '.join(DOMAIN_LABELS[d] for d in r['domains']),
            '• الأنظمة المعنية: ' + '، '.join(self.architecture.system_name(s) for s in r['systems']),
            f"• التعقيد: {'مرتفع' if brief.get('complexity') == 'high' else 'عادي'} | ملف الموارد: {brief.get('resource_profile')} | أقصى مهام متوازية: {brief.get('max_parallel_jobs')}",
            '• يُنصح بخطة متعددة الخطوات.' if r['needs_plan'] else '• لا يحتاج خطة مستقلة.',
        ]
        return '\n'.join(lines)

    # ---- memory + search -----------------------------------------
    def recall(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Foundation memory first, then matching user facts; de-duplicated."""
        limit = max(1, min(int(limit), 20))
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        for hit in self.foundation.memory.search(query, limit=limit):
            text = str(hit.get('text', ''))
            if text and text not in seen:
                seen.add(text)
                rows.append({'source': 'memory', 'text': text, 'project': hit.get('project_id')})
        terms = [t for t in str(query).casefold().split() if len(t) > 1]
        for fact in self.facts_getter() or []:
            fact = str(fact)
            if fact not in seen and terms and any(t in fact.casefold() for t in terms):
                seen.add(fact)
                rows.append({'source': 'facts', 'text': fact, 'project': None})
        return rows[:limit]

    def search(self, query: str, limit: int = 5) -> dict[str, list[dict[str, Any]]]:
        """Memory + local knowledge base + recorded sources. Local only; nothing is sent out."""
        limit = max(1, min(int(limit), 20))
        knowledge: list[dict[str, Any]] = []
        if self.knowledge is not None:
            try:
                knowledge = list(self.knowledge.search(query, limit=limit))
            except Exception:
                knowledge = []
        terms = [t for t in str(query).casefold().split() if len(t) > 1]
        sources = []
        for src in self.foundation.evidence.list_sources(500):
            hay = (str(src.get('title', '')) + ' ' + str(src.get('summary', ''))).casefold()
            if terms and any(t in hay for t in terms):
                sources.append(src)
        return {'memory': self.recall(query, limit), 'knowledge': knowledge, 'sources': sources[:limit]}

    def search_report(self, query: str, limit: int = 5) -> str:
        found = self.search(query, limit)
        lines = [f'نتائج البحث الشامل (محلي بالكامل) عن: {query}']
        if found['memory']:
            lines += ['', 'من الذاكرة:'] + [f"• {r['text'][:300]}" for r in found['memory']]
        if found['knowledge']:
            lines += ['', 'من قاعدة المعرفة المحلية:'] + [
                f"• {r.get('path', '')}\n  {str(r.get('excerpt', ''))[:300]}" for r in found['knowledge']]
        if found['sources']:
            lines += ['', 'من المصادر المسجلة:'] + [f"• {s.get('title', '')} — {s.get('uri', '')}" for s in found['sources']]
        if len(lines) == 1:
            lines.append('لم أجد نتائج مطابقة في الذاكرة أو المعرفة المحلية أو المصادر المسجلة.')
        return '\n'.join(lines)

    def context_for(self, query: str, limit: int = 3) -> str:
        """Memory context for the model prompt (same behaviour as before: foundation memory only).

        Local knowledge-base excerpts are deliberately NOT added: they would send the
        contents of indexed private files to the cloud model without being asked.
        """
        return self.foundation.relevant_memory_context(query, limit=limit)

    # ---- tools ----------------------------------------------------
    def register_tools(self) -> list[str]:
        """Register the explicit tools and the matching orchestrator handlers (idempotent)."""
        handlers: dict[str, Callable[[dict[str, Any]], Any]] = {
            'memory.recall': lambda p: self.recall(str(p.get('query', '')), int(p.get('limit', 5))),
            'knowledge.search': self._tool_knowledge,
            'reasoning.brief': lambda p: self.route(str(p.get('request', ''))),
            'agents.create_task': lambda p: self.foundation.orchestrator.create_task(
                str(p.get('title', '')), list(p.get('steps', [])), project_id=str(p.get('project_id', 'hub'))),
            'agents.list_tasks': lambda p: self.foundation.orchestrator.list_tasks(int(p.get('limit', 20))),
            'code.diagnose': self._tool_diagnose,
            'computer.execute': self._tool_computer,
        }
        for name, (domain, description, risk) in TOOL_SPECS.items():
            self.foundation.tools.register(name, handlers[name], description=f'[{DOMAIN_LABELS[domain]}] {description}', risk=risk)
            # agent tasks reach the same tool through the same policy gate
            self.foundation.orchestrator.register_handler(
                'tool.' + name, lambda params, _n=name: self.foundation.tools.invoke(_n, params))
        self._registered = True
        return list(TOOL_SPECS)

    def _tool_knowledge(self, params: dict[str, Any]) -> list[dict[str, Any]]:
        if self.knowledge is None:
            raise RuntimeError('قاعدة المعرفة المحلية غير متاحة.')
        return list(self.knowledge.search(str(params.get('query', '')), limit=int(params.get('limit', 5))))

    def _tool_diagnose(self, params: dict[str, Any]) -> dict[str, Any]:
        if self.check_python is None:
            raise RuntimeError('فحص الكود غير متاح.')
        path = self._inside_project(str(params.get('path', '')))
        problems = self.check_python(path)
        self._audit('hub_code_diagnose', {'path': str(path.relative_to(self.project_dir)), 'problems': len(problems)})
        return {'path': str(path.relative_to(self.project_dir)), 'problems': problems}

    def _tool_computer(self, params: dict[str, Any]) -> Any:
        if self.execute_command is None:
            raise RuntimeError('التحكم بالكمبيوتر غير متاح.')
        allowed, reason = (True, '')
        action_allowed = getattr(self.safety, 'action_allowed', None)
        if callable(action_allowed):
            allowed, reason = action_allowed('computer_control')
        if not allowed:
            raise PermissionError(reason)
        command = str(params.get('command', '')).strip()
        if not command:
            raise ValueError('الأمر فارغ.')
        result = self.execute_command(command)
        self._audit('hub_computer_command', {'command': command[:300]})
        return result

    # ---- reports --------------------------------------------------
    def status_report(self) -> str:
        tools = self.foundation.tools.list_tools()
        by_domain: dict[str, list[dict[str, str]]] = {d: [] for d in DOMAIN_LABELS}
        for tool in tools:
            domain = TOOL_SPECS.get(tool['name'], ('other',))[0]
            by_domain.setdefault(domain, []).append(tool)
        lines = ['تكامل المجالات الستة مع الأنظمة الأساسية', '']
        for domain, label in DOMAIN_LABELS.items():
            names = '، '.join(f"{t['name']} ({t['risk']})" for t in by_domain.get(domain, [])) or 'لا أدوات مسجلة'
            systems = '، '.join(self.architecture.system_name(s) for s in DOMAIN_SYSTEMS[domain])
            lines.append(f'• {label} ← {systems}\n  الأدوات: {names}')
        lines += ['', 'الأدوات عالية الخطورة تحتاج موافقة صريحة. الأوامر المكتوبة مباشرة في الشات تعمل كما كانت.']
        return '\n'.join(lines)

    def integrity_report(self) -> str:
        problems = self.architecture.validate()
        counts = self.architecture.counts()
        head = f"فحص التكامل: {counts['total']} عنصرًا ({counts['catalog']} كتالوج + {counts['capabilities']} مهارة) في {counts['systems']} نظامًا."
        if problems:
            return head + '\nمشاكل:\n' + '\n'.join('• ' + p for p in problems)
        return head + '\nلا توجد تعارضات: كل عنصر مربوط بنظام مالك، ولا يوجد تكرار.\n\n' + self.status_report()
