# LUNA INTEGRATION GUIDE — دليل تكامل وحدات Claude الخارجية

> التاريخ: 2026-12-04 · مرجع التسليم: PART 15 من مهمة الأساس.
> الهدف: أي وحدة تُسلَّم من فريق خارجي (Claude/Vibe/ChatGPT) تُدمَج بلا إعادة كتابة للتطبيق.

## 1. حزمة التسليم الإلزامية لكل وحدة

1. الشيفرة المصدرية كاملة.
2. `ModuleManifest` صالح (`modules/foundation/contracts.py`) — `IMPLEMENTED` يتطلب `test_evidence`.
3. وثيقة معمارية قصيرة (قرار التصميم والحدود).
4. توثيق الواجهة العامة (الطرق + مدخلات/مخرجات).
5. قائمة اعتماديات Python.
6. `config_schema` للتكوين.
7. اختبارات وحدة (unit).
8. اختبار تكامل (integration) يعمل على فرع الأساس.
9. ملاحظات أمنية: الصلاحيات المطلوبة من `PERMISSION_LEVELS` + المخاطر.
10. القيود المعروفة (`known_limitations`).
11. معلومات الإصدار + تعليمات التثبيت.
12. اختبار تكامل نموذجي جاهز للنسخ.

## 2. عملية الدمج — 10 خطوات إلزامية

| # | الخطوة | أداة التحقق |
|---|---|---|
| 1 | فحص الوحدة (بنية، حجم، نقاط دخول) | قراءة + AST |
| 2 | مراجعة المعمارية ضد LUNA_TARGET_ARCHITECTURE.md | مراجعة بشرية |
| 3 | مطابقة الواجهات مع LUNA_MODULE_CONTRACTS.md | `require_valid_manifest` |
| 4 | تحديد تكرار وظيفي مع الوحدات القائمة | grep + مراجعة |
| 5 | تحديد مشاكل أمنية | LUNA_SECURITY_ARCHITECTURE.md |
| 6 | تشغيل اختبارات الوحدة نفسها | pytest معزول |
| 7 | بناء مهايئ (adapter) عند عدم تطابق الشكل | عقد foundation |
| 8 | حل التعارضات (تسمية/اعتماديات/أحداث) | مراجعة |
| 9 | تكامل تدريجي خلف سجل الخدمات (`registry.register`) | registry |
| 10 | تشغيل المجموعة الكاملة + اختبار طرف-لطرف | 943+ اختبارًا يجب أن تبقى خضراء |

## 3. قواعد الاعتماديات

- التسجيل عبر `ServiceRegistry` فقط — **ممنوع** تعديل ملفات core غير مرتبطة.
- الأحداث من `EVENT_SCHEMAS` فقط — لا حدث مخصص بلا إضافة مخططه في مراجعة PR.
- الصلاحيات عبر `PermissionManager` — لا بوابة خاصة.
- عند تقاطع تنفيذين بقوة متكاملة: **لا اختيار أعمى لواحد** — يُبنى تنفيذ محسّن يجمع الأفضل، مع اختبارات وتوثيق المصدر.

## 4. نقاط تكامل الأنظمة الـ15 المستقبلية

| النظام المستقبلي | الخدمة الأساسية | العقد | الأحداث | الصلاحيات |
|---|---|---|---|---|
| محادثة بأسلوب ChatGPT + Work Mode | طبقة B | ai_provider | message.* | none |
| مهارات وأتمتة كمبيوتر بأسلوب Claude | طبقة C+F | task_agent, computer_control | task.* | fs_write, shell, app_control |
| فهم متعدد الوسائط بأسلوب Gemini | طبقة E | — (vision engine) | screen.context.updated | fs_read |
| تكامل Windows بأسلوب Copilot | طبقة F | computer_control | screen.context.updated | app_control |
| أتمتة متصفح بأسلوب Comet | طبقة F | browser_automation | — | browser, network |
| مهام محلية مستقلة بأسلوب Manus | طبقة C | task_agent | task.* | shell, fs_write |
| مساحات عمل بأسلوب Genspark | طبقة G | workspace_connector | — | fs_write |
| وكيل هندسة برمجيات بأسلوب Devin | طبقة C+F | task_agent | task.* | shell, fs_write, network |
| صوت طبيعي بأسلوب ElevenLabs | طبقة E | voice_engine | voice.* | network |
| حوار صوتي لحظي بأسلوب Realtime | طبقة E | voice_engine | voice.* | network, mic* |
| معرفة بأسلوب Notion | طبقة G | workspace_connector | memory.* | fs_write |
| بحث معمّق بأسلوب Perplexity | طبقة B/G | research_engine | task.* | network |
| سير عمل تصميم بأسلوب Figma | طبقة G | — | — | fs_read |
| ذكاء مستودع بأسلوب Cursor | طبقة D+F | — | — | fs_read |
| تطوير متعدد الوكلاء بأسلوب Codex | طبقة C | task_agent | task.* | shell, fs_write |

> هذه **خريطة نقاط تكامل** وليست تعليمات نسخ منتجات — كل الأعمدة عدا الأحداث/العقود هي عناوين عمل مستقبلية.
> أهداف تكامل فقط: **لا شيء منها منفّذ في هذه المرحلة**.
