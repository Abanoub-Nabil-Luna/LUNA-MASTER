# Windows-MCP — مرجع مستورد إلى LUNA

- المصدر: https://github.com/CursorTouch/Windows-MCP
- الترخيص: MIT (تم حفظ LICENSE.md)
- لقطة المصدر: `main` عند tree `c00d2fa442750e8e109a8d27ba224624d2324391`
- تاريخ المراجعة: 2026-12-05
- حالة المصدر: ملفات daemon الأصلية تظل مرجعًا فقط؛ لم تُنسخ أو تُشغّل داخل LUNA.
- حالة الربط: أضيف في `modules/core/luna_integrations.py` adapter عام اختياري لخادم MCP محلي يثبته ويشغله المالك بنفسه. يظل معطلًا افتراضيًا، ويظهر فقط بعد `LUNA_WINDOWS_MCP_ENABLED=1` مع `LUNA_WINDOWS_MCP_URL` يشير إلى loopback. لا ينزل أو يثبت أو يشغل Windows-MCP تلقائيًا.

## ما تم حفظه
- `source/README.md`: شرح الاستخدام والقدرات ومتطلبات التشغيل.
- `source/SECURITY.md`: تحذيرات المخاطر وصلاحيات التحكم المباشر في ويندوز.
- `source/src/windows_mcp/desktop/control_consent.py`: منطق الموافقة/التحكم.
- `source/src/windows_mcp/desktop/control_recovery.py`: استرداد التحكم.
- `source/src/windows_mcp/desktop/screenshot.py`: التقاط الشاشة.
- `source/src/windows_mcp/desktop/config.py`: إعدادات الاستثناءات.
- `source/src/windows_mcp/infrastructure/auth.py`: مصادقة Bearer/OAuth.
- `source/LICENSE.md`: نص الترخيص.

## ملاحظات دمج
المشروع الحالي يتطلب Python 3.14+ بحسب README، ويعمل على Windows 10/11. لا تنقل الملفات مباشرة إلى runtime؛ توجد اعتماديات ووحدات أخرى مرتبطة بها. يلزم تصميم adapter خاص بـ LUNA، ومراجعة صلاحيات كل أداة، وموافقة صريحة قبل أي إجراء مؤثر، وسجل تدقيق وإيقاف طوارئ. وثيقة الأمن الأصلية تحذر من أن التنفيذ يتم على نظام المستخدم الحقيقي دون sandbox.

## حدود adapter LUNA بعد P4-5 (6 ديسمبر 2026)

- `mcp_list_tools` و`mcp_call` كلاهما موسومان `permission=network`, `risk=costly`, و`always_confirm=True`; قرار الموافقة الحية يُربط باسم الخادم والعملية داخل `ToolAgent`.
- خادم Windows-MCP يعمل على جهاز المستخدم الحقيقي، ولا يوفر OS sandbox؛ لا تفعل هذا المسار إلا مع خادم محلي تثق به.
- عناوين URL تقبل loopback فقط لهذا الخادم، وترفض userinfo وfragment والمنفذ غير الصالح.
- عميل MCP لا يتبع HTTP redirects؛ أي 3xx يُرفض بدل توجيه طلب التحكم إلى مضيف آخر.
- لا توجد خدمة Windows-MCP مضمّنة أو تلقائية في حزمة LUNA. تثبيت/تشغيل الخادم المحلي قرار منفصل للمالك.
- GitHub Actions في آخر تشغيل ظهر بالفشل قبل بدء أي job step بسبب عدم تخصيص Runner (`runner_id=0`، بلا `steps` أو `logs_url`). لذلك تبقى نتيجة الجهاز الفعلي وCI بحاجة إلى تشغيل صالح، رغم وجود اختبارات مخصصة في `tests/test_windows_mcp_gate.py`.
## بوابة الموافقة المركزية — تحديث 6 ديسمبر 2026

- أداة اكتشاف الأدوات (`mcp_list_tools`) ونداء الأداة (`mcp_call`) يتطلبان صلاحية `network` وموافقة صريحة في كل مرة.
- عميل MCP المملوك لـLUNA يستهلك الموافقة داخل `MCPClient.list_tools()` أو `MCPClient.call_tool()` قبل بدء أي طلب HTTP، باستخدام وصف العملية المطابق حرفيًا لموافقة `ToolAgent` أو نافذة اختبار التكاملات.
- موافقة `tools/list` لا تسمح بنداء أداة؛ لكل `tools/call:<name>` موافقة مستقلة ذات استخدام واحد. غياب callback أو رفض البوابة يمنع الشبكة قبل أي POST.
- رسائل تهيئة Streamable HTTP الداخلية جزء من العملية المصرح بها ولا تطلب موافقات إضافية.
- الاختبارات في `tests/test_integrations.py` تستخدم `ExecutionGate` و`ApprovalManager` الحقيقيين للتحقق من الاستهلاك مرة واحدة والرفض قبل HTTP.
