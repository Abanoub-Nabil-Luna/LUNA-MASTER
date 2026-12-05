# Windows-MCP — مرجع مستورد إلى LUNA

- المصدر: https://github.com/CursorTouch/Windows-MCP
- الترخيص: MIT (تم حفظ LICENSE.md)
- لقطة المصدر: `main` عند tree `c00d2fa442750e8e109a8d27ba224624d2324391`
- تاريخ المراجعة: 2026-12-05
- الحالة: مرجع فقط؛ غير موصول بـ runtime وغير مختبر داخل LUNA.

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
