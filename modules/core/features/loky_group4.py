"""Local-first services for LOKY group 4 (JARVIS extensions).
All automation is explicit, inspectable and confirmation-gated; no hidden background execution.
"""
from __future__ import annotations
import json, os, uuid
from datetime import datetime, timezone
from pathlib import Path

try:
    from ..core_foundation.veio_tool_registry import ToolDefinition, ToolRegistry
except ImportError:  # تحميل الملف مباشرة بمسارات flat
    from veio_tool_registry import ToolDefinition, ToolRegistry

FEATURES = [
 (36, 'مركز القيادة الموحد', 'unified_command_center'),
 (37, 'الإدراك السياقي المترابط', 'connected_context_awareness'),
 (38, 'محرك الأتمتة القائم على الأحداث', 'event_driven_automation'),
 (39, 'استمرارية المهام واستعادتها بعد التعطل', 'task_continuity_recovery'),
 (40, 'التشخيص السببي للأعطال', 'causal_failure_diagnostics'),
 (41, 'طبقة تحكم موحدة بالتطبيقات', 'unified_app_control'),
 (42, 'HUD عائمة على سطح المكتب', 'desktop_floating_hud'),
 (43, 'إدارة أولويات وموارد المهام لحظيًا', 'realtime_task_priorities'),
]

# نظام #52: توصيف أوامر مركز القيادة كأدوات موحدة قابلة للاكتشاف في ToolRegistry.
# كل أداة: اسم موحد + وصف عربي + مستوى خطورة + مخطط وسائط (المجموعة الجزئية المدعومة من validate_schema).
COMMAND_CENTER_TOOL_SPECS = (
 {'name': 'group4.command_center_status', 'method': 'command_center_status', 'risk': 'read', 'args': (), 'schema': None,
  'description': 'حالة مركز القيادة الموحد: الميزات الفعّالة والمهام النشطة وقواعد الأحداث'},
 {'name': 'group4.context_snapshot', 'method': 'context_snapshot', 'risk': 'read', 'args': ('topic',),
  'schema': {'type': 'object', 'properties': {'topic': {'type': 'string'}}, 'required': []},
  'description': 'لقطة سياق محلية جاهزة للعرض: مصادر البيانات المحلية وأحجامها وآخر تعديل'},
 {'name': 'group4.diagnose', 'method': 'diagnose', 'risk': 'read', 'args': ('text',),
  'schema': {'type': 'object', 'properties': {'text': {'type': 'string', 'minLength': 1}}, 'required': ['text']},
  'description': 'تشخيص إرشادي لنص عطل: أسباب محتملة وخطوات فحص تالية (ليس تشخيصًا يقينيًا)'},
 {'name': 'group4.event_rules', 'method': 'event_rules', 'risk': 'read', 'args': (), 'schema': None,
  'description': 'قواعد الأحداث المسجلة (تنفيذها يدوي بالمراجعة فقط)'},
 {'name': 'group4.add_event_rule', 'method': 'add_event_rule', 'risk': 'write', 'args': ('name', 'event', 'action', 'enabled'),
  'schema': {'type': 'object',
             'properties': {'name': {'type': 'string', 'minLength': 1}, 'event': {'type': 'string', 'minLength': 1},
                            'action': {'type': 'string', 'minLength': 1}, 'enabled': {'type': 'boolean'}},
             'required': ['name', 'event', 'action']},
  'description': 'إضافة قاعدة حدث جديدة — أداة كتابة تحتاج بوابة موافقات قبل التنفيذ'},
 {'name': 'group4.save_task_checkpoint', 'method': 'save_task_checkpoint', 'risk': 'write', 'args': ('title', 'state', 'notes'),
  'schema': {'type': 'object',
             'properties': {'title': {'type': 'string', 'minLength': 1}, 'state': {'type': 'string', 'minLength': 1},
                            'notes': {'type': 'string'}},
             'required': ['title', 'state']},
  'description': 'حفظ نقطة فحص لمهمة جارية لاستئنافها بعد الانقطاع — أداة كتابة تحتاج بوابة موافقات'},
 {'name': 'group4.task_recovery_snapshot', 'method': 'task_recovery_snapshot', 'risk': 'read', 'args': (), 'schema': None,
  'description': 'لقطة استرداد المهام: نقاط الفحص المحفوظة وحالة الاستئناف'},
 {'name': 'group4.app_control_status', 'method': 'app_control_status', 'risk': 'read', 'args': (), 'schema': None,
  'description': 'حالة طبقة التحكم بالتطبيقات: العمليات الجارية (عرض فقط بلا تحكم)'},
 {'name': 'group4.hud_status', 'method': 'hud_status', 'risk': 'read', 'args': (), 'schema': None,
  'description': 'حالة واجهة HUD العائمة: الدعم والمتطلبات في هذا الإصدار'},
 {'name': 'group4.resource_priorities', 'method': 'resource_priorities', 'risk': 'read', 'args': (), 'schema': None,
  'description': 'قراءة أولويات الموارد الحالية: CPU والذاكرة وأثقل العمليات (قراءة فقط)'},
)

class GroupFourServices:
    def __init__(self, root: str | Path):
        self.root=Path(root).resolve(); self.path=self.root/'group_features.json'; self.data=self._load(); self._command_registry=None  # نظام #52: سجل أدوات داخلي يُبنى عند أول استدعاء
    def _load(self):
        try: d=json.loads(self.path.read_text(encoding='utf-8'))
        except Exception: d={}
        if not isinstance(d,dict): d={}
        d.setdefault('groups',{}); d['groups'].setdefault('group4',True); d.setdefault('features',{})
        for _,_,k in FEATURES: d['features'].setdefault(k,True)
        self.data=d; self._save(); return d
    def _refresh(self):
        try:
            d=json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(d,dict): self.data=d
        except Exception: pass
    def _save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True); t=self.path.with_suffix('.tmp')
        t.write_text(json.dumps(self.data,ensure_ascii=False,indent=2),encoding='utf-8'); os.replace(t,self.path)
    def enabled(self,key): return bool(self.data.get('groups',{}).get('group4',True) and self.data.get('features',{}).get(key,True))
    def set_enabled(self,key,value):
        if key not in {x[2] for x in FEATURES}: raise KeyError(key)
        self._refresh(); self.data.setdefault('features',{})[key]=bool(value); self._save(); return bool(value)
    def set_group_enabled(self,value):
        self._refresh(); self.data.setdefault('groups',{})['group4']=bool(value); self._save(); return bool(value)
    def rows(self): return [{'number':n,'name':name,'key':key,'enabled':self.enabled(key)} for n,name,key in FEATURES]
    def _require(self,key):
        if not self.enabled(key): raise RuntimeError('الميزة أو المجموعة الرابعة متوقفة. فعّلها من مركز المهارات.')
    def command_center_status(self):
        self._require('unified_command_center')
        return {'project':self.root.name,'groups':self.data.get('groups',{}),'group4_features':self.rows(),'timestamp':datetime.now(timezone.utc).isoformat(),'note':'لوحة حالة محلية؛ لا تنفذ أوامر تلقائيًا.'}

    def dispatch_command_center_tool(self, name, args, *, tool_registry, gate, scope='group4'):
        """توصيل أوامر مركز القيادة بالسجل الموحد للأدوات وبوابة الموافقات.

        المسار إلزامي واحد: البحث في ToolRegistry الموحد (لا استدعاء مباشر
        خارج السجل)، التحقق من المخطط، ثم بوابة الموافقات قبل التنفيذ —
        أدوات الكتابة/التكلفة/المخاطر العالية لا تنفذ أبدًا بلا موافقة.
        """
        self._require('unified_command_center')
        try:
            tool_registry.create_scope(scope)
        except Exception:
            pass
        definition = tool_registry.get(str(name), scope)
        if definition is None:
            raise ValueError(f'أمر غير مسجل في السجل الموحد: {name}')
        safe_args = tool_registry.validate(str(name), args, scope)
        requires_approval = definition.risk not in ('read',) or bool(definition.permission)
        approval = None
        if requires_approval:
            if gate is None:
                raise RuntimeError('هذا الأمر يحتاج بوابة موافقات ولا يمكن تنفيذه بدونها.')
            approval = gate.require(
                str(name),
                f"أمر مركز القيادة: {definition.name} ({definition.description}) مخاطرة={definition.risk}",
            )
        result = tool_registry.execute_prevalidated(str(name), safe_args, scope)
        return {'tool': str(name), 'scope': scope, 'risk': definition.risk,
                'approval': approval, 'result': result}
    # ---------- نظام #52: أوامر مركز القيادة كأدوات موحدة قابلة للاكتشاف ----------
    def command_center_definitions(self):
        """تعريفات ToolDefinition جاهزة لأوامر مركز القيادة: وصف عربي + مخطط وسائط + مستوى خطورة."""
        definitions = []
        for spec in COMMAND_CENTER_TOOL_SPECS:
            method = getattr(self, spec['method'], None)
            if not callable(method):
                continue
            arg_keys = tuple(spec.get('args', ()))

            def _execute(params, _method=method, _keys=arg_keys):
                data = params if isinstance(params, dict) else {}
                if not _keys:
                    return _method()
                return _method(**{key: data.get(key) for key in _keys if key in data})

            definitions.append(ToolDefinition(
                name=spec['name'], description=spec['description'], execute=_execute,
                parameters_schema=spec.get('schema'),
                risk=spec.get('risk', 'read'), owner='group4'))
        return definitions

    def register_command_center_tools(self, registry, scope='group4'):
        """تسجيل أوامر مركز القيادة في سجل أدوات موحد (نطاق group4) وإرجاع الأسماء المسجلة."""
        try:
            registry.create_scope(scope)
        except Exception:
            pass  # النطاق موجود مسبقًا — نفس سلوك dispatch المتسامح
        names = []
        for definition in self.command_center_definitions():
            registry.register(definition, scope)
            names.append(definition.name)
        return sorted(names)

    def _ensure_tool_registry(self):
        """سجل داخلي جاهز بأوامر مركز القيادة — يجعل الأوامر قابلة للاستدعاء بلا إعداد مسبق."""
        if getattr(self, '_command_registry', None) is None:
            self._command_registry = ToolRegistry()
            self.register_command_center_tools(self._command_registry, scope='group4')
        return self._command_registry

    def command_center_dispatch(self, name, args, *, gate=None, scope='group4'):
        """استدعاء موحّد لأوامر مركز القيادة بلا إعداد: نفس مسار dispatch الإلزامي (سجل+مخطط+بوابة)."""
        return self.dispatch_command_center_tool(
            str(name), dict(args or {}),
            tool_registry=self._ensure_tool_registry(), gate=gate, scope=scope)

    def context_snapshot(self, topic=''):
        self._require('connected_context_awareness'); q=str(topic).strip().casefold(); files=[]
        for name in ('lok_config.json','memory.json','chat_history.json','knowledge.json','reminders.json','group_features.json'):
            p=self.root/name
            if p.is_file():
                try: files.append({'file':name,'bytes':p.stat().st_size,'modified':datetime.fromtimestamp(p.stat().st_mtime).isoformat()})
                except OSError: pass
        return {'topic':topic,'local_sources':files,'context_policy':'يعرض مصادر وبيانات وصفية محلية فقط؛ لا يستنتج معلومات غير موجودة.'}
    def event_rules(self):
        self._require('event_driven_automation'); p=self.root/'lok_data'/'group4_event_rules.json'
        try: rows=json.loads(p.read_text(encoding='utf-8'))
        except Exception: rows=[]
        return rows
    def add_event_rule(self,name,event,action,enabled=False):
        self._require('event_driven_automation'); name=str(name).strip(); event=str(event).strip(); action=str(action).strip()
        if not name or not event or not action: raise ValueError('اسم القاعدة والحدث والإجراء مطلوبة.')
        rows=self.event_rules()
        if any(x.get('name','').casefold()==name.casefold() for x in rows): raise ValueError('اسم القاعدة مستخدم بالفعل.')
        row={'id':uuid.uuid4().hex,'name':name[:100],'event':event[:200],'action':action[:300],'enabled':bool(enabled),'created_at':datetime.now(timezone.utc).isoformat(),'execution':'manual_review_only'}
        rows.append(row); p=self.root/'lok_data'/'group4_event_rules.json'; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8'); return row
    def task_recovery_snapshot(self):
        self._require('task_continuity_recovery'); p=self.root/'lok_data'/'group4_tasks.json'
        try: rows=json.loads(p.read_text(encoding='utf-8'))
        except Exception: rows=[]
        return rows
    def save_task_checkpoint(self,title,state,notes=''):
        self._require('task_continuity_recovery'); title=str(title).strip()
        if not title: raise ValueError('عنوان المهمة مطلوب.')
        rows=self.task_recovery_snapshot(); row={'id':uuid.uuid4().hex,'title':title[:150],'state':str(state)[:100],'notes':str(notes)[:2000],'updated_at':datetime.now(timezone.utc).isoformat()}
        rows.append(row); p=self.root/'lok_data'/'group4_tasks.json'; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8'); return row
    def diagnose(self, text):
        self._require('causal_failure_diagnostics'); text=str(text).strip()
        if not text: raise ValueError('اكتب وصف العطل أو رسالة الخطأ.')
        hints=[]
        checks=[(('ModuleNotFoundError','No module named'),'مكتبة أو وحدة غير مثبتة/غير متاحة'),(('PermissionError','Access is denied'),'صلاحيات وصول أو ملف مقفول'),(('FileNotFoundError','No such file'),'مسار أو ملف غير موجود'),(('TimeoutError','timed out','timeout'),'انتهاء مهلة أو خدمة بطيئة'),(('ConnectionError','Connection refused','Name or service not known'),'مشكلة اتصال أو خدمة غير متاحة'),(('SyntaxError','IndentationError'),'خطأ صياغة أو مسافات بادئة')]
        for terms,label in checks:
            if any(t.casefold() in text.casefold() for t in terms): hints.append(label)
        return {'observed_text':text[:3000],'possible_causes':hints or ['لم يطابق الوصف أنماطًا معروفة؛ يلزم سجل أوسع وسياق حدوث المشكلة.'],'next_checks':['حدد آخر تغيير سبق ظهور المشكلة.','راجع أول سطر في traceback وليس آخره فقط.','اختبر بعد نسخة احتياطية وبخطوة واحدة كل مرة.'],'certainty':'إرشادي وليس تشخيصًا يقينيًا.'}
    def app_control_status(self):
        self._require('unified_app_control')
        try:
            import psutil
            apps=[{'pid':p.info.get('pid'),'name':p.info.get('name')} for p in psutil.process_iter(['pid','name']) if p.info.get('name')]
            return {'available':True,'running_processes':apps[:60],'note':'عرض فقط؛ لا فتح أو إغلاق أو تحكم بالتطبيقات دون تكامل وموافقة منفصلين.'}
        except Exception as e: return {'available':False,'error':str(e)}
    def hud_status(self):
        self._require('desktop_floating_hud')
        return {'supported':False,'status':'واجهة HUD العائمة غير مفعلة في هذا الإصدار.','requirements':['نافذة Qt شفافة دائمًا بالأعلى','إعدادات موضع وحجم','زر إخفاء وإظهار واضح'],'note':'تم توفير فحص الحالة فقط دون الادعاء بوجود نافذة عائمة.'}
    def resource_priorities(self):
        self._require('realtime_task_priorities')
        try:
            import psutil
            vm=psutil.virtual_memory(); return {'cpu_percent':psutil.cpu_percent(interval=.2),'ram_percent':vm.percent,'ram_available':vm.available,'processes':sorted([{'pid':p.info.get('pid'),'name':p.info.get('name'),'memory':p.info.get('memory_info').rss if p.info.get('memory_info') else 0} for p in psutil.process_iter(['pid','name','memory_info'])],key=lambda x:x['memory'],reverse=True)[:10],'note':'قراءة فقط؛ لا يغير أولوية عمليات النظام.'}
        except Exception as e: return {'error':str(e),'note':'تحتاج psutil.'}
