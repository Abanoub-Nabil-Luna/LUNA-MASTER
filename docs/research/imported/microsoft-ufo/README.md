# Microsoft UFO² — مرجع Windows UI Automation

**المصدر:** https://github.com/microsoft/UFO  
**الترخيص:** MIT — ملف الترخيص الأصلي محفوظ بجوار هذا الملف في `LICENSE`.  
**التثبيت:** commit `eae3c0a8d168c47cb10df0652e293e092eda1078`.

## لماذا حُفظ؟

UFO² مرجع معماري قوي لأتمتة Windows؛ أهم فكرة فيه هي فصل منسق سطح المكتب (HostAgent) عن منفذ التطبيق (AppAgent)، مع دمج UI Automation / Win32 / واجهات التطبيقات عند توافرها، واستخدام GUI كمسار احتياطي.

## المقتطفات المحفوظة

- `source/documents/docs/ufo2/overview.md` — التقسيم الهرمي بين HostAgent وAppAgent.
- `source/documents/docs/ufo2/core_features/hybrid_actions.md` — سياسة الجمع بين API وUIA وGUI والتحقق.
- `source/documents/docs/mcp/servers/app_ui_executor.md` — عقود فحص عناصر التطبيق والإجراءات.
- `source/documents/docs/mcp/servers/ui_collector.md` — قراءة النوافذ وشجرة UIA واللقطات.
- `source/ufo/agents/processors/app_agent_processor.py` — مثال تنفيذ upstream للمعالجة متعددة الخطوات.
- `source/ufo/agents/agent/host_agent.py` — مثال فصل منسق سطح المكتب.

## قرار VEIO

هذه **مكتبة مرجعية فقط**. لا يتم تثبيت UFO ولا تشغيل MCP Server الخاص به ولا نسخ أي صلاحيات أو أدوات Shell إلى VEIO. عند تنفيذ Windows Action Adapter، يُعاد تطبيق الأنماط داخل وحدات VEIO الحالية، مع مرور كل إجراء تغييري عبر Luna Gate، وقراءة الحالة قبل/بعد، وموافقة منفصلة للأفعال الحساسة.

لا يستبدل هذا المجلد `modules/core/agents/loky_computer_agent.py` أو `loky_windows_native.py` أو `computer_control.py`. هذه الملفات الحالية هي مسار التشغيل الذي يجب تطويره واختباره على Windows.
