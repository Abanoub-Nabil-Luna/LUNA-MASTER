# الدفعة 3 — ربط main.py (كل الأنظمة المدموجة تصبح في المسار الحي)

هذا الـPR يطبّق نقاط الربط الواردة في docs/BATCH2_INTEGRATION.md فعليًا داخل main.py،
بالإضافة إلى الجسر الجديد للواجهة. لا توجد أنظمة جديدة مكررة — كل ربط فوق الموجود:

## نقاط الربط في main.py
1. **TeamRuntime (بعد AGENT_ORCHESTRATOR مباشرة)**: `TEAM_RUNTIME = configure(orchestrator, router, allow_cloud_fn, memory=MEMORY_PLUS)` — منسق واحد وسجل مزودين واحد وذاكرة عامة واحدة.
2. **MultiProviderTeam**: `MULTI_PROVIDER_TEAM = MultiProviderTeam(MODEL_ROUTER, allow_cloud_fn=_luna_allow_cloud)` — التوجيه لكل دور عبر الموجّه الواحد، و`LOKY_TASK_PROVIDER_MAP` تُقرأ داخل كل طلب (لا configure عالمي).
3. **ComputerControlFacade**: `_CONTROL_LOCK = ControlLock()` + `COMPUTER_CONTROL = ComputerControlFacade(lock=_CONTROL_LOCK)` — قفل إدخال مشترك واحد فوق المحركات الحالية ببواباتها.
4. **رقاقتا Composer**: شريط `build_composer_chips` أسفل صندوق الكتابة + لوحتا Memory/Team المنبثقتان؛ `after_send()` يصفّر رقاقة Team بعد كل إرسال.
5. **مسار الإرسال**: رقاقة Team تشغّل `create_from_goal + run_background` عبر TeamRuntime (وتُتخطى في وضع الخصوصية الخاص)؛ رقاقة Memory تقفل الاسترجاع لهذه الرسالة فقط (`observe` يبقى دائمًا — لا حذف ولا إيقاف تعلّم).
6. **لوحة Projects في الشريط الجانبي**: `ProjectsPageController(PROJECT_WORKSPACES)` على المخزن الوحيد، عرض فقط، مع refresh عند الإقلاع.
7. **جسر أحداث الفريق** `modules/ui/team_event_bridge.py`: أحداث TeamRuntime من خيط الخلفية تصل خيط الواجهة عبر `Signal(dict)` — الأفاتار يتحول thinking عند البدء وready عند الانتهاء، ورسالة صادقة عند الفشل.
8. **قفل الإدخال للوكيل**: `ControlReplayWorker` يقبل `control_lock` اختياريًا، وmain.py يمرر `_CONTROL_LOCK` في موقعي الإنشاء (إعادة تشغيل الجلسة + الأتمتة) — القفل المشترك نفسه المستخدم في الواجهة الموحدة.

## ما لم يتغير عمدًا
* بوابات `LOK.action_allowed` و`ExecutionGate` وموافقات المستخدم كما هي — الواجهة الموحدة لا تتجاوز أي صلاحية.
* حلقة التحقق داخل وكيل الجهاز (PRs #271/#272) كما هي؛ الواجهة الموحدة تضيف القفل فقط.
* `MEMORY_PLUS.observe` يعمل دائمًا: تعطيل الرقاقة يمنع الاسترجاع لهذه الرسالة فقط.

## الاختبار على جهاز Windows
```
python -m pytest tests/test_team_event_bridge.py tests/test_luna_team_runtime.py tests/test_multi_provider_team.py tests/test_computer_control_facade.py tests/test_composer_chips.py tests/test_projects_page.py -v
```
ثم تشغيل يدوي: شغّل التطبيق، فعّل رقاقة Team وأرسل مهمة، وراقب لوحة الفريق وحالة الأفاتار؛
وأعد تشغيل آخر جلسة تحكم بينما وكيل آخر يحتفظ بالقفل للتأكد من رسالة ControlLockTimeout الصادقة.
