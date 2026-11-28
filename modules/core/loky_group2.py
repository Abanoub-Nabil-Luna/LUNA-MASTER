"""المجموعة الثانية من LOKY: أدوات ذكاء متقدم محلية وآمنة.
الميزات التي تحتاج كاميرا أو نموذجًا خارجيًا تُعلن حدودها بوضوح ولا تدّعي التنفيذ.
"""
from __future__ import annotations
import json, os, re, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone

FEATURES = [
 (9, 'محاكاة القرارات قبل التنفيذ', 'decision_simulation'),
 (10, 'الذكاء الاستباقي', 'proactive_intelligence'),
 (11, 'فهم البيئة ثلاثي الأبعاد بالكاميرا', 'spatial_camera'),
 (12, 'مهندس الاختبارات التلقائية', 'automatic_test_engineer'),
 (13, 'فهم أسلوب الحديث والنبرة', 'tone_adaptation'),
 (14, 'البحث الدلالي الشامل', 'semantic_search'),
 (15, 'مدير مساحة العمل', 'workspace_manager'),
 (16, 'الحارس الأمني', 'security_guard'),
 (17, 'المدرس الشخصي', 'personal_tutor'),
 (18, 'استوديو الإنتاج الإبداعي', 'creative_studio'),
 (19, 'وضع العمل دون إنترنت', 'offline_mode'),
 (20, 'مدير المشاريع المستقل', 'project_manager'),
]

class GroupTwoServices:
    def __init__(self, root, knowledge=None, foundation=None, profiles=None):
        self.root = Path(root).resolve()
        self.path = self.root / 'group_features.json'
        self.knowledge = knowledge
        self.foundation = foundation
        self.profiles = profiles
        self.data = self._load()

    def _load(self):
        try:
            value = json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(value, dict): return value
        except Exception: pass
        return {'groups': {'group1': True, 'group2': True}, 'features': {k: True for _,_,k in FEATURES}}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding='utf-8')
        os.replace(tmp, self.path)

    def enabled(self, key):
        return bool(self.data.get('groups', {}).get('group2', True) and self.data.get('features', {}).get(key, True))

    def _refresh_before_change(self):
        try:
            latest = json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(latest, dict): self.data = latest
        except Exception: pass

    def set_enabled(self, key, value):
        if key not in {x[2] for x in FEATURES}: raise KeyError(key)
        self._refresh_before_change()
        self.data.setdefault('features', {})[key] = bool(value); self._save()
        return bool(value)

    def set_group_enabled(self, group, value):
        if group not in ('group1','group2'): raise KeyError(group)
        self._refresh_before_change()
        self.data.setdefault('groups', {})[group] = bool(value); self._save()
        return bool(value)

    def rows(self):
        return [{'number': n, 'name': name, 'key': key, 'enabled': self.enabled(key)} for n,name,key in FEATURES]

    def _require(self, key):
        if not self.enabled(key): raise RuntimeError('هذه الميزة متوقفة. فعّلها من مركز المهارات أولًا.')

    def simulate_decision(self, goal, options):
        self._require('decision_simulation')
        goal = str(goal).strip(); options = [str(x).strip() for x in options if str(x).strip()]
        if not goal or len(options) < 2: raise ValueError('اكتب الهدف واختَر بديلين على الأقل.')
        scored=[]
        for option in options[:8]:
            words=set(re.findall(r'[\w\u0600-\u06FF]+', option.lower()))
            score=min(100, 35 + len(words)*7 + (12 if any(w in option for w in ('آمن','آمنة','نسخة احتياطية','اختبار')) else 0))
            scored.append({'البديل':option,'مؤشر اكتمال الوصف':score,'مخاطر تحتاج مراجعة':'راجع التكلفة والأثر وقابلية التراجع قبل التنفيذ'})
        return {'الهدف':goal,'النتائج':scored,'تنبيه':'محاكاة تنظيمية أولية وليست تنبؤًا يقينيًا؛ لم يتم تنفيذ أي بديل.'}

    def proactive_briefing(self):
        self._require('proactive_intelligence')
        checks=[]
        for p in (self.root/'chat_history.json', self.root/'lok_config.json', self.root/'memory.json'):
            checks.append({'العنصر':p.name,'الحالة':'موجود' if p.exists() else 'غير موجود','آخر تعديل':datetime.fromtimestamp(p.stat().st_mtime).isoformat() if p.exists() else None})
        return {'ملخص استباقي':checks,'اقتراحات':['أنشئ نسخة احتياطية قبل التغييرات الكبيرة.','راجع سجل الأخطاء بعد تثبيت تحديث جديد.'],'حدود':'اقتراحات مبنية على ملفات محلية فقط؛ لا مراقبة خفية ولا تشغيل تلقائي.'}

    def camera_capability(self):
        self._require('spatial_camera')
        try:
            import cv2
            return {'available':True,'opencv':cv2.__version__,'message':'تم العثور على OpenCV. لم تُفتح الكاميرا؛ يلزم طلب صريح من المستخدم قبل تشغيلها.'}
        except Exception:
            return {'available':False,'message':'الميزة مسجلة لكن تحتاج تثبيت opencv-python وكاميرا متصلة. لا يوجد تحليل ثلاثي الأبعاد فعلي قبل إعداد محرك الرؤية.'}

    def run_tests(self, target='tests'):
        self._require('automatic_test_engineer')
        path=(self.root/target).resolve()
        if self.root not in path.parents and path != self.root: raise ValueError('مسار الاختبار خارج مجلد المشروع.')
        if not path.exists(): raise FileNotFoundError(f'المسار غير موجود: {path}')
        cmd=[sys.executable,'-m','pytest','-q',str(path)]
        result=subprocess.run(cmd,cwd=self.root,capture_output=True,text=True,timeout=180,shell=False)
        return {'command':cmd,'returncode':result.returncode,'success':result.returncode==0,'stdout':result.stdout[-12000:],'stderr':result.stderr[-6000:]}

    def set_tone(self, tone):
        self._require('tone_adaptation')
        allowed={'متوازن':'balanced','رسمي':'researcher','ودود':'companion','مختصر':'concise','تقني':'operator'}
        if tone not in allowed: raise ValueError('اختَر نبرة من القائمة المتاحة.')
        if self.profiles is not None:
            self.profiles.select(allowed[tone])
        else:
            path=self.root/'lok_config.json'; data=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
            data['assistant_profile']=allowed[tone]
            path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        return {'النبرة النشطة':tone,'تم الحفظ':True,'النمط الداخلي':allowed[tone]}

    def semantic_search(self, query):
        self._require('semantic_search')
        query=str(query).strip()
        if not query: raise ValueError('اكتب عبارة للبحث.')
        tokens=set(re.findall(r'[\w\u0600-\u06FF]+',query.lower()))
        sources=[]
        for name in ('knowledge.json','memory.json','chat_history.json','learning_sources.json'):
            p=self.root/name
            if not p.exists(): continue
            try: raw=p.read_text(encoding='utf-8')[:2_000_000]
            except Exception: continue
            for line_no,line in enumerate(raw.splitlines(),1):
                found=tokens & set(re.findall(r'[\w\u0600-\u06FF]+',line.lower()))
                if found: sources.append({'file':name,'line':line_no,'match_count':len(found),'text':line[:500]})
        sources.sort(key=lambda x:x['match_count'],reverse=True)
        return {'query':query,'results':sources[:50],'total_matches':len(sources),'method':'مطابقة دلالية تقريبية بالكلمات؛ ليست embeddings.'}

    def workspace_list(self):
        self._require('workspace_manager')
        base=self.root/'workspaces'; base.mkdir(exist_ok=True)
        return [{'name':p.name,'path':str(p),'files':sum(1 for x in p.rglob('*') if x.is_file())} for p in sorted(base.iterdir()) if p.is_dir()]

    def workspace_create(self, name):
        self._require('workspace_manager')
        raw_name=str(name).strip()
        if '/' in raw_name or '\\' in raw_name or raw_name in ('.','..'): raise ValueError('اسم مساحة العمل غير صالح.')
        name=re.sub(r'[^\w\u0600-\u06FF .-]','',raw_name).strip(' .')
        if not name or len(name)>80: raise ValueError('اسم مساحة العمل غير صالح.')
        base=(self.root/'workspaces').resolve(); target=(base/name).resolve()
        if base not in target.parents: raise ValueError('اسم المساحة غير آمن.')
        target.mkdir(parents=True,exist_ok=True)
        return {'created':True,'name':name,'path':str(target)}

    def security_scan(self, text):
        self._require('security_guard')
        text=str(text); patterns={'مفتاح أو رمز سري':r'(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*[^\s,;]+','أمر حذف واسع':r'(?i)(rm\s+-rf|del\s+/s|format\s+[a-z]:)','تعطيل الحماية':r'(?i)(disable\s+firewall|turn\s+off\s+defender)'}
        hits=[label for label,pattern in patterns.items() if re.search(pattern,text)]
        return {'risk':'مرتفع' if hits else 'لم تُكتشف أنماط خطرة معروفة','findings':hits,'recommendation':'لا تشارك الأسرار؛ راجع أي أمر تدميري يدويًا.','note':'فحص إرشادي محدود وليس مضاد فيروسات.'}

    def tutor_lesson(self, topic, level='مبتدئ'):
        self._require('personal_tutor')
        topic=str(topic).strip()
        if not topic: raise ValueError('اكتب موضوع الدرس.')
        return {'topic':topic,'level':level,'lesson':f'ابدأ بتعريف {topic}، ثم افهم مكوناته الأساسية، ثم طبّق مثالًا صغيرًا.','steps':['التعريف والفكرة الأساسية','شرح المكونات والمصطلحات','مثال عملي تدريجي','تمرين تطبيقي','اختبار قصير: اشرح الفكرة بكلماتك'],'note':'قالب تعليمي محلي؛ يمكن إثراؤه بإجابة النموذج المتصل عند توفره.'}

    def creative_outline(self, brief, kind='مقال'):
        self._require('creative_studio')
        brief=str(brief).strip()
        if not brief: raise ValueError('اكتب فكرة العمل الإبداعي.')
        return {'type':kind,'brief':brief,'outline':['الفكرة والهدف والجمهور','افتتاحية جذابة','ثلاثة محاور رئيسية','مثال أو مشهد تطبيقي','خاتمة ودعوة لاتخاذ خطوة'],'note':'مخطط إنتاج قابل للتحرير؛ لا ينشئ ملف صوت/فيديو/صورة بذاته.'}

    def offline_status(self):
        self._require('offline_mode')
        configured=bool(os.getenv('GROQ_API_KEY'))
        return {'offline_local_tools':True,'cloud_api_key_configured':configured,'mode':'محلي محدود' if not configured else 'محلي مع إمكانية الاتصال السحابي','available_local':['إدارة مساحات العمل','فحص أمني نصي','بحث الملفات المحلية','إنشاء مخطط درس'],'note':'لا يتم قطع الإنترنت تلقائيًا؛ وضع عدم الاتصال يعني الاقتصار على الأدوات المحلية عند اختيارها.'}

    def project_create(self, name, goal):
        self._require('project_manager')
        name=str(name).strip(); goal=str(goal).strip()
        if not name or not goal: raise ValueError('اسم المشروع والهدف مطلوبان.')
        path=self.root/'projects'; path.mkdir(exist_ok=True)
        safe=re.sub(r'[^\w\u0600-\u06FF .-]','_',name).strip(' .')[:70]
        folder=path/safe; folder.mkdir(exist_ok=True)
        record={'name':name,'goal':goal,'status':'نشط','created_at':datetime.now(timezone.utc).isoformat(),'tasks':[]}
        (folder/'project.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        return record

    def project_list(self):
        self._require('project_manager')
        base=self.root/'projects'; base.mkdir(exist_ok=True); out=[]
        for p in base.glob('*/project.json'):
            try: out.append(json.loads(p.read_text(encoding='utf-8')))
            except Exception: continue
        return out
