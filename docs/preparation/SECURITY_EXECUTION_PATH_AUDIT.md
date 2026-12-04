# SECURITY_EXECUTION_PATH_AUDIT — جرد مسارات التنفيذ الحساسة وتغطية الصلاحيات

> الحالة: INTEGRATION TESTED (المسارات المربوطة) / DOCUMENTED (المسارات المجرّدة)
> التاريخ: وفق آخر تثبيت على فرع التحضير `vibe/prep-veio-1edab4`
> مفردات الحالة إلزامية — لا يُدّعى "آمن بالكامل" بلا دليل.

## 1. المنهجية

- فحص مصدري موجّه (grep/AST يدوي) لكل استدعاءات `subprocess`/`Popen`/`os.system`/`webbrowser`/فتح الملفات/الحافظة/الطاقة.
- كل فعل حسّاس صُنّف إلى: أصل-المستخدم (user-initiated) أو أصل-الوكيل (agent/remote-initiated)، ومستوى الصلاحية المركزي (`fs_read/fs_write/app_control/browser/shell/network/memory_write`).
- فشل مفتوح (fail-closed): أي صلاحية غير معروفة أو أي استثناء أثناء التحقق = رفض.

## 2. مصفوفة التغطية

| المسار | الملف | الفعل | الأصل | الصلاحية | حالة الربط المركزي | الدليل |
|---|---|---|---|---|---|---|
| تنفيذ shell من الوكيل | `modules/core/loky_computer_agent.py` | `subprocess.run(shell=True)` | وكيل (ناتج ذكاء اصطناعي) | `shell` | **IMPLEMENTED — INTEGRATION TESTED** | `luna_gate.require('shell', ...)` قبل التنفيذ مباشرة؛ `tests/test_integration_bootstrap.py::TestLunaGate` |
| إيقاف/إعادة تشغيل/سكون | `modules/core/loky_pc_remote.py` | `api.power()` | وكيل (جهاز بعيد) | `app_control` | **IMPLEMENTED — INTEGRATION TESTED** | فحص مركزي مباشرة قبل التنفيذ بعد التوكن المحلي؛ `TestPcRemoteCentralGate` |
| إغلاق عملية بالقوة | `modules/core/loky_pc_remote.py` | `api.kill()` | وكيل | `app_control` | **IMPLEMENTED — INTEGRATION TESTED** | نفس النمط + قائمة عمليات محمية قائمة مسبقًا |
| كتابة ملف من بعيد | `modules/core/loky_pc_remote.py` | `api.write_file()` | وكيل | `fs_write` | **IMPLEMENTED — INTEGRATION TESTED** | `put_file` يفحص `fs_write` قبل الكتابة؛ امتدادات تنفيذية محجوبة مسبقًا |
| فتح تطبيق من بعيد | `modules/core/loky_pc_remote.py` | `launch_app` | وكيل | `app_control` | **IMPLEMENTED — INTEGRATION TESTED** | فحص قبل التنفيذ |
| فتح موقع من بعيد | `modules/core/loky_pc_remote.py` | `open_url` | وكيل | `browser` | **IMPLEMENTED — INTEGRATION TESTED** | فحص قبل التنفيذ + قصر على http/https |
| قراءة ملف من بعيد (get_file) | `modules/core/loky_pc_remote.py` | `api.read_file` | وكيل | `fs_read` | DOCUMENTED — بوابات محلية قائمة (توكن مرتبط بالأمر والمسار + قوائم حجب أسرار `.ssh/.env/مفاتيح`) | اختبارات `test_pc_remote*.py` |
| فتح تطبيق/أمر من محادثة المستخدم | `modules/core/computer_control.py` | `launch_app`/`execute_command` | مستخدم | `app_control`/`shell` | DOCUMENTED — هذه المرحلة: أفعال أصل-المستخدم تتبع البوابات القائمة في الواجهة (`permission_gates`)؛ لا تغيير سلوك في مرحلة التحضير | `tests/` القائمة |
| حافظة (قراءة/كتابة) | `modules/core/loky_pc_remote.py` | `clip_get/clip_set` | وكيل | `memory_write`-مستوى | DOCUMENTED — محصورة بويندوز + `shell=False` | مراجعة مصدرية |
| ماوس/كيبورد/إدخال | `modules/core/loky_pc_remote.py` | `type_text/hotkey/mouse` | وكيل | إدخال منخفض | DOCUMENTED — بلا تنفيذ أوامر حرة؛ الوكيل القائم له تأكيد تفاعلي لكل خطوة حساسة | مراجعة مصدرية |
| شبكة/بحث ويب | `main.py` (WEB) | `auto_context`/طلبات | مستخدم | `network` | DOCUMENTED — بوابة `web_access` قائمة + وضع الخصوصية الخاص يمنع الإرسال | `start_web_command` |

## 3. قرارات التصميم الموثقة

1. **تسمية AI للخطر لا تُصدر إذنًا** — حقل `risk` القادم من النموذج يُتجاهل تمامًا في قرار الصلاحيات؛ المصدر الوحيد = `ExecutionGate`.
2. **رموز تأكيد PcRemote لا تتجاوز البوابة** — الفحص المركزي يتم *مباشرة قبل التنفيذ الفعلي* (بعد نجاح التوكن المحلي)، فتوكن صالح لا ينفّذ شيئًا لو كانت الموافقة المركزية مُبطلة/منتهية/مستَهلكة. أثُبت في `test_valid_token_denied_by_central_gate` و`test_revoke_then_token_denied`.
3. **بلا بوابة مُهيأة = سلوك قائم موثق** — `luna_gate.require_configured` لا يرفع عند غياب التهيئة (حتى لا يُكسر تشغيل الوحدات المستقل)، مع أن main.py يُهيّئ البوابة دائمًا عند الإقلاع. الموافقة المركزية تُمنح عبر `PermissionManager` فقط.
4. **موضع الفحص قبل التوكن مرفوض معماريًا** — جرّبنا فحصًا قبل إصدار التوكن ووجدناه يستهلك موافقات «مرة-واحدة» على نداءات لا تنفّذ شيئًا؛ النهج المعتمد: الفحص عند نقطة التنفيذ فقط (نفس موضع "immediately before the real execution operation").
5. **إيقاف الطوارئ** — `toggle_emergency_stop` في main.py يزامن `EXECUTION_GATE.set_emergency_stop` فورًا؛ الإيقاف يمنع كل التفويضات حتى الموافقات الحية.
6. **التدقيق بلا أسرار** — رفض الصلاحيات يُدقَّق عبر `LOK.audit('permission_denied', ...)` مع تمرير `redact()` على الوصف (أنماط `sk-`/`gsk_`/`ghp_`/`Bearer`) — أثُبت في `test_9_permission_failures_audited_without_secrets`.

## 4. سيناريوهات الأمن التسعة (مغطاة باختبارات)

1. لا موافقة → رفض ✓ (`test_1_no_approval_denied`)
2. الرفض → API الأساس لا يُستدعى ✓ (`test_2_denial_never_calls_underlying_api`)
3. موافقة once صالحة → تنفيذ واحد بالضبط ✓ (`test_3_once_approval_exactly_one_execution`)
4. موافقة منتهية → رفض ✓ (`test_4_expired_approval_denied`)
5. موافقة مُبطلة → رفض ✓ (`test_5_revoked_approval_denied` + `test_revoke_then_token_denied`)
6. تصفير الجلسة → رفض شامل ✓ (`test_6_session_reset_denies_all`)
7. توكن تأكيد لا يتجاوز البوابة ✓ (`test_7` + `TestPcRemoteCentralGate`)
8. إيقاف الطوارئ فعّال ✓ (`test_8_emergency_stop_effective`)
9. تدقيق بلا أسرار ✓ (`test_9_permission_failures_audited_without_secrets`)

## 5. فجوات موثقة (ليست مطمئنة)

- `computer_control.py` (أصل-المستخدم): مجرَّد وموثق، لم يُربط مركزيًا في مرحلة التحضير — قرار معماري موثق للحفاظ على سلوك الميزات المستخدمية.
- `_safe_path` في PcRemote: تحقق مسار قوي (roots + blocked parts) لكن إثبات خلوّه من سباقات TOCTOU الكاملة يحتاج اختبارات نظام على Windows — **WINDOWS VERIFIED مطلوب لاحقًا**.
- مسارات قراءة `get_file`: بوابات محلية قوية؛ الربط المركزي يُنصح به في خارطة ما بعد التحضير.
