"""Operational local-first services for LOKY feature group 3 (21-35).
Sensitive actions are previewed first; no arbitrary code or extensions are executed.
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, sys, webbrowser
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

FEATURES = [
 (21, 'ذاكرة الأحداث الزمنية', 'temporal_event_memory'),
 (22, 'وضع الوكيل المستقل', 'autonomous_agent_mode'),
 (23, 'المحادثة الصوتية الطبيعية المستمرة', 'continuous_voice_conversation'),
 (24, 'الهندسة العكسية للبرامج', 'software_reverse_engineering'),
 (25, 'تنظيم الملفات التلقائي', 'automatic_file_organizer'),
 (26, 'تطوير شخصية الأفاتار', 'avatar_personality'),
 (27, 'مدير الوقت الذكي', 'smart_time_manager'),
 (28, 'الباحث المتقدم على الإنترنت', 'advanced_web_researcher'),
 (29, 'تمييز المتحدثين', 'speaker_diarization'),
 (30, 'منشئ البرامج الشخصي', 'personal_software_builder'),
 (31, 'تحسين أداء الكمبيوتر', 'computer_performance_optimizer'),
 (32, 'فهم المستندات المتقدم', 'advanced_document_understanding'),
 (33, 'بيئة العمل الشخصية', 'personal_workspace'),
 (34, 'المراجع الذاتي', 'self_reviewer'),
 (35, 'نظام التوسع المفتوح', 'open_extension_system'),
]

class GroupThreeServices:
    def __init__(self, root: str | Path, knowledge=None, foundation=None, profiles=None, reminder_manager=None):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.knowledge, self.foundation, self.profiles = knowledge, foundation, profiles
        self.reminder_manager = reminder_manager
        self.data = self._load()

    def _load(self):
        try: data = json.loads(self.path.read_text(encoding='utf-8'))
        except Exception: data = {}
        if not isinstance(data, dict): data = {}
        data.setdefault('groups', {})
        data['groups'].setdefault('group1', True); data['groups'].setdefault('group2', True); data['groups'].setdefault('group3', True)
        data.setdefault('features', {})
        for _, _, key in FEATURES: data['features'].setdefault(key, True)
        self.data = data
        self._save()
        return data

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding='utf-8')
        os.replace(tmp, self.path)

    def enabled(self, key):
        return bool(self.data.get('groups', {}).get('group3', True) and self.data.get('features', {}).get(key, True))

    def _refresh_before_change(self):
        try:
            latest=json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(latest,dict): self.data=latest
        except Exception: pass

    def set_enabled(self, key, value):
        if key not in {x[2] for x in FEATURES}: raise KeyError(key)
        self._refresh_before_change()
        self.data.setdefault('features', {})[key] = bool(value); self._save(); return bool(value)

    def set_group_enabled(self, value):
        self._refresh_before_change()
        self.data.setdefault('groups', {})['group3'] = bool(value); self._save(); return bool(value)

    def rows(self):
        return [{'number': n, 'name': name, 'key': key, 'enabled': self.enabled(key)} for n,name,key in FEATURES]

    def _require(self, key):
        if not self.enabled(key): raise RuntimeError('هذه الميزة متوقفة. فعّلها من مركز المهارات أولًا.')

    @staticmethod
    def _read_json(path, default):
        try:
            value = json.loads(path.read_text(encoding='utf-8'))
            return value
        except Exception: return default

    # 21. Timeline over existing memory/chat entries; does not invent dates.
    def temporal_events(self, query=''):
        self._require('temporal_event_memory'); q = str(query).strip().casefold(); rows=[]
        for filename in ('memory.json','chat_history.json','knowledge.json','reminders.json'):
            data=self._read_json(self.root/filename, None)
            if data is None: continue
            items=data if isinstance(data,list) else data.get('items', data.get('sessions', data.get('reminders', []))) if isinstance(data,dict) else []
            if isinstance(items,dict): items=list(items.values())
            if not isinstance(items,list): continue
            for item in items:
                raw=json.dumps(item,ensure_ascii=False,default=str)
                if q and q not in raw.casefold(): continue
                stamp=next((item.get(k) for k in ('created_at','timestamp','date','updated_at','time') if isinstance(item,dict) and item.get(k)),None)
                rows.append({'source':filename,'timestamp':stamp,'summary':raw[:420]})
        rows.sort(key=lambda x:str(x.get('timestamp') or ''),reverse=True)
        return {'events':rows[:100],'count':len(rows),'note':'يعرض التواريخ الموجودة في بياناتك فقط؛ لا يخمّن تواريخ ناقصة.'}

    # 22. Plan-only autonomous agent: explicit task breakdown, no hidden execution.
    def autonomous_plan(self, goal):
        self._require('autonomous_agent_mode'); goal=str(goal).strip()
        if not goal: raise ValueError('اكتب الهدف أولًا.')
        return {'goal':goal,'status':'خطة بانتظار موافقتك','steps':[{'step':1,'task':'تحديد النتيجة المطلوبة والقيود','approval_required':False},{'step':2,'task':'جمع المعلومات والملفات ذات الصلة','approval_required':False},{'step':3,'task':'اقتراح خطوات التنفيذ ومخاطرها','approval_required':False},{'step':4,'task':'تنفيذ أي تغيير بعد موافقتك الصريحة','approval_required':True},{'step':5,'task':'التحقق من النتيجة وتلخيص ما تم','approval_required':False}],'note':'لا توجد مهام تعمل في الخلفية؛ هذه خطة فقط.'}

    # 23. Voice mode status uses existing UI controls; no microphone is started here.
    def voice_status(self, enabled, voice_name=''):
        self._require('continuous_voice_conversation')
        return {'voice_reply_enabled':bool(enabled),'selected_voice':str(voice_name),'implementation':'يعتمد على محرك TTS ومستمع كلمة التنشيط الموجودين في الواجهة.','privacy':'الميكروفون لا يبدأ من هذه الشاشة؛ فعّل الاستماع يدويًا من الواجهة.'}

    # 24. Static reverse-engineering report. Never imports or runs target code.
    def reverse_engineer(self, filepath):
        self._require('software_reverse_engineering'); p=Path(filepath).expanduser().resolve()
        if not p.is_file() or self.root not in p.parents: raise ValueError('اختر ملفًا موجودًا داخل مجلد المشروع.')
        if p.stat().st_size > 5_000_000: raise ValueError('الملف أكبر من حد الفحص (5MB).')
        raw=p.read_bytes(); text=raw.decode('utf-8',errors='replace')
        imports=re.findall(r'^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))',text,re.M)
        funcs=re.findall(r'^\s*(?:async\s+)?def\s+(\w+)\s*\(',text,re.M)
        classes=re.findall(r'^\s*class\s+(\w+)',text,re.M)
        return {'file':str(p.relative_to(self.root)),'size_bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'lines':len(text.splitlines()),'imports':sorted({a or b for a,b in imports})[:100],'functions':funcs[:100],'classes':classes[:100],'note':'تحليل ساكن؛ لم يتم تشغيل الملف أو استيراده.'}

    # 25. Dry-run organizer then move only on explicit confirmation.
    def organize_files(self, folder, apply=False):
        self._require('automatic_file_organizer'); base=Path(folder).expanduser().resolve()
        if not base.is_dir(): raise ValueError('المجلد غير موجود.')
        if self.root not in base.parents and base != self.root: raise ValueError('لأمان الملفات، اختر مجلدًا داخل مجلد المشروع فقط.')
        categories={'.pdf':'مستندات','.docx':'مستندات','.txt':'مستندات','.md':'مستندات','.xlsx':'جداول','.csv':'جداول','.png':'صور','.jpg':'صور','.jpeg':'صور','.webp':'صور','.mp3':'صوت','.wav':'صوت','.mp4':'فيديو','.zip':'أرشيف','.py':'برمجة','.json':'برمجة'}
        plan=[]
        for p in base.iterdir():
            if p.is_file():
                dest=base/(categories.get(p.suffix.lower(),'أخرى'))/p.name
                plan.append({'from':str(p),'to':str(dest),'collision':dest.exists()})
        if not apply: return {'preview_only':True,'moves':plan,'instruction':'راجع الخطة ثم نفّذها بتأكيد صريح.'}
        moved=[]
        for item in plan:
            src,dst=Path(item['from']),Path(item['to'])
            if dst.exists(): continue
            dst.parent.mkdir(parents=True,exist_ok=True); shutil.move(str(src),str(dst)); moved.append({'from':str(src),'to':str(dst)})
        return {'moved':moved,'skipped_collisions':sum(1 for x in plan if x['collision']),'note':'لم يتم استبدال أي ملف موجود.'}

    # 26. Avatar style preferences, persisted without claiming 3D/hologram.
    def avatar_personality(self, style=None):
        self._require('avatar_personality'); path=self.root/'lok_config.json'; cfg=self._read_json(path,{})
        allowed={'هادئ':'calm','حيوي':'energetic','رسمي':'formal','ودود':'friendly'}
        if style is not None:
            if style not in allowed: raise ValueError('النمط المتاح: هادئ، حيوي، رسمي، ودود.')
            cfg['avatar_personality']=allowed[style]; path.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8')
        return {'style':cfg.get('avatar_personality','friendly'),'available':list(allowed),'note':'إعداد شخصية نصي/سلوكي؛ لا ينشئ نموذجًا ثلاثي الأبعاد جديدًا.'}

    # 27. Reminders persisted locally; user chooses exact date/time.
    def add_reminder(self, title, when):
        self._require('smart_time_manager'); title=str(title).strip(); when=str(when).strip()
        if not title or not when: raise ValueError('اكتب عنوان التذكير وموعده.')
        try: dt=datetime.fromisoformat(when)
        except ValueError: raise ValueError('صيغة الموعد المطلوبة: YYYY-MM-DD HH:MM أو ISO 8601.')
        if dt.tzinfo is None: dt=dt.astimezone()
        if self.reminder_manager is not None:
            reminder_id = self.reminder_manager.add_reminder(title, dt.isoformat())
            return {
                'id': reminder_id,
                'title': title,
                'when': dt.isoformat(),
                'created_at': datetime.now(timezone.utc).isoformat(),
                'status': 'scheduled',
                'managed_by': 'ProactiveEngine',
            }
        # Compatibility fallback for standalone GroupThreeServices consumers.
        path=self.root/'reminders.json'; rows=self._read_json(path,[])
        if not isinstance(rows,list): rows=[]
        item={'id':hashlib.sha256(f'{title}{when}{datetime.now().timestamp()}'.encode()).hexdigest()[:16],'title':title,'when':dt.isoformat(),'created_at':datetime.now(timezone.utc).isoformat(),'status':'scheduled'}
        rows.append(item); path.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8'); return item

    # 28. Search query builder and optional explicit browser launch.
    def web_research(self, query, open_browser=False):
        self._require('advanced_web_researcher'); query=str(query).strip()
        if not query: raise ValueError('اكتب موضوع البحث.')
        from urllib.parse import quote_plus
        url='https://www.google.com/search?q='+quote_plus(query)
        if open_browser: webbrowser.open(url)
        return {'query':query,'search_url':url,'browser_opened':bool(open_browser),'note':'البحث الفعلي يحتاج اتصال إنترنت؛ فتح المتصفح يحدث فقط عند الضغط على الزر.'}

    # 29. Detect available diarization packages; no audio is uploaded.
    def speaker_diarization_status(self):
        self._require('speaker_diarization'); packages={}
        for name in ('pyannote.audio','speechbrain','resemblyzer'):
            try:
                import importlib.util
                packages[name]=importlib.util.find_spec(name) is not None
            except Exception: packages[name]=False
        return {'packages':packages,'ready':any(packages.values()),'note':'تمييز المتحدثين غير مفعل تلقائيًا؛ يحتاج نموذجًا صوتيًا وملفًا يختاره المستخدم.'}

    # 30. Generate a safe starter project with no execution.
    def build_software_starter(self, name, kind='python'):
        self._require('personal_software_builder'); name=re.sub(r'[^\w\u0600-\u06FF.-]','_',str(name).strip()).strip('._')
        if not name or name in ('.','..') or len(name)>60: raise ValueError('اسم المشروع غير صالح.')
        if kind not in ('python','web'): raise ValueError('النوع المتاح: python أو web.')
        base=self.root/'workspaces'/'generated_projects'/name
        if base.exists(): raise FileExistsError('المجلد موجود بالفعل؛ لن يتم استبداله.')
        base.mkdir(parents=True)
        files={'README.md':f'# {name}\n\nمشروع ابتدائي تم إنشاؤه بواسطة LOKY. راجع الملفات قبل التشغيل.\n'}
        if kind=='python': files.update({'main.py':'def main():\n    print("Hello from your project")\n\nif __name__ == "__main__":\n    main()\n','requirements.txt':'# Add dependencies here\n'})
        else: files.update({'index.html':'<!doctype html>\n<html lang="ar" dir="rtl"><meta charset="utf-8"><title>'+name+'</title><h1>'+name+'</h1></html>\n','style.css':'body { font-family: sans-serif; }\n','app.js':'// ابدأ كتابة التطبيق هنا\n'})
        for filename,content in files.items(): (base/filename).write_text(content,encoding='utf-8')
        return {'created':str(base),'files':list(files),'executed':False}

    # 31. Read-only resource report.
    def performance_report(self):
        self._require('computer_performance_optimizer')
        try:
            import psutil
            return {'cpu_percent':psutil.cpu_percent(interval=0.4),'memory':psutil.virtual_memory()._asdict(),'disk':psutil.disk_usage(str(self.root))._asdict(),'top_processes':sorted([{'name':p.info.get('name'),'cpu':p.info.get('cpu_percent'),'memory':p.info.get('memory_info').rss if p.info.get('memory_info') else 0} for p in psutil.process_iter(['name','cpu_percent','memory_info'])],key=lambda x:x['memory'],reverse=True)[:8],'note':'تقرير قراءة فقط؛ لا يتم إنهاء عمليات أو تغيير إعدادات النظام.'}
        except Exception as e: return {'error':str(e),'note':'ثبت psutil للحصول على تفاصيل الأداء.'}

    # 32. Existing document reader adapter.
    def understand_document(self, filepath):
        self._require('advanced_document_understanding'); p=Path(filepath).expanduser().resolve()
        if not p.is_file(): raise ValueError('اختر ملفًا موجودًا.')
        try:
            from lok_capabilities import DocumentReader
            content=DocumentReader.read(str(p),ocr_enabled=False)
        except Exception as e: raise RuntimeError(f'تعذر استخراج نص المستند: {e}')
        text=str(content)
        return {'file':p.name,'characters':len(text),'preview':text[:12000],'truncated':len(text)>12000,'note':'استخراج نصي؛ OCR للصور الممسوحة يحتاج إعدادًا منفصلًا.'}

    # 33. Personal workspace list/create.
    def workspace_list(self):
        self._require('personal_workspace'); base=self.root/'workspaces'/'personal'; base.mkdir(parents=True,exist_ok=True)
        return [{'name':p.name,'files':sum(1 for f in p.rglob('*') if f.is_file())} for p in sorted(base.iterdir()) if p.is_dir()]
    def workspace_create(self, name):
        self._require('personal_workspace'); name=re.sub(r'[^\w\u0600-\u06FF .-]','',str(name).strip()).strip(' .')
        if not name or name in ('.','..') or len(name)>80: raise ValueError('اسم مساحة العمل غير صالح.')
        base=self.root/'workspaces'/'personal'; base.mkdir(parents=True,exist_ok=True); target=base/name
        target.mkdir(exist_ok=False); return {'created':str(target),'name':name}

    # 34. Self-review checks project health without modifying files.
    def self_review(self):
        self._require('self_reviewer'); checks=[]
        for name in ('main.py','loky_group1.py','loky_group2.py','loky_group3.py','LOKY_ARCHITECTURE_MANIFEST_AR.json','requirements.txt','tests'):
            p=self.root/name; checks.append({'item':name,'exists':p.exists(),'type':'directory' if p.is_dir() else 'file' if p.is_file() else 'missing','size':p.stat().st_size if p.is_file() else None})
        try:
            manifest=self._read_json(self.root/'LOKY_ARCHITECTURE_MANIFEST_AR.json',{})
            count=len(manifest.get('features',[])); checks.append({'item':'feature_catalog','count':count,'valid_160':count==160})
        except Exception: pass
        return {'checks':checks,'warnings':[x['item'] for x in checks if x.get('exists') is False],'note':'فحص ساكن فقط؛ لا يعد بديلًا عن تشغيل الاختبارات.'}

    # 35. Metadata-only extension registry. No arbitrary plugin execution.
    def register_extension(self, name, description, category='general'):
        self._require('open_extension_system'); name=str(name).strip(); description=str(description).strip()
        if not name or not description: raise ValueError('اسم الإضافة ووصفها مطلوبان.')
        path=self.root/'lok_data'/'extensions.json'; rows=self._read_json(path,[])
        if not isinstance(rows,list): rows=[]
        if any(x.get('name','').casefold()==name.casefold() for x in rows): raise ValueError('الإضافة مسجلة بالفعل.')
        item={'id':hashlib.sha256(name.encode()).hexdigest()[:16],'name':name[:100],'description':description[:500],'category':str(category)[:60],'status':'registered_metadata_only','created_at':datetime.now(timezone.utc).isoformat(),'execution_allowed':False}
        rows.append(item); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8'); return item
    def extension_list(self):
        self._require('open_extension_system'); return self._read_json(self.root/'lok_data'/'extensions.json',[])
