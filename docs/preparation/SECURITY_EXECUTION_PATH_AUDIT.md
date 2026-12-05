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
| قراءة ملف من بعيد (get_file) | `modules/core/loky_pc_remote.py` | `api.read_file` | remote_user | `privacy_read` | **IMPLEMENTED — INTEGRATION TESTED** (تحديث ما بعد الدمج) | `_central('privacy_read')` قبل التنفيذ؛ `test_post_merge_repair.py` |
| فتح تطبيق/أمر من محادثة المستخدم | `modules/core/computer_control.py` | `launch_app`/`execute_command` | مستخدم | `app_control`/`shell` | DOCUMENTED — هذه المرحلة: أفعال أصل-المستخدم تتبع البوابات القائمة في الواجهة (`permission_gates`)؛ لا تغيير سلوك في مرحلة التحضير | `tests/` القائمة |
| حافظة (قراءة/كتابة) | `modules/core/loky_pc_remote.py` | `clip_get/clip_set` | remote_user | `privacy_read` (قراءة) / `app_control` (كتابة) | **IMPLEMENTED — INTEGRATION TESTED** (تحديث ما بعد الدمج) | `_central` قبل التنفيذ؛ `test_clip_get_requires_privacy_read` |
| ماوس/كيبورد/إدخال | `modules/core/loky_pc_remote.py` | `type_text/hotkey/mouse/scroll/key_combo` | remote_user | `app_control` | **IMPLEMENTED — INTEGRATION TESTED** (تحديث ما بعد الدمج) | `_central('app_control')` قبل كل فعل؛ `test_type_text_*` |
| شبكة/بحث ويب | `main.py` (WEB) | `auto_context`/طلبات | مستخدم | `network` | DOCUMENTED — بوابة `web_access` قائمة + وضع الخصوصية الخاص يمنع الإرسال | `start_web_command` |

## 3. قرارات التصميم الموثقة

1. **تسمية AI للخطر لا تُصدر إذنًا** — حقل `risk` القادم من النموذج يُتجاهل تمامًا في قرار الصلاحيات؛ المصدر الوحيد = `ExecutionGate`.
2. **رموز تأكيد PcRemote لا تتجاوز البوابة** — الفحص المركزي يتم *مباشرة قبل التنفيذ الفعلي* (بعد نجاح التوكن المحلي)، فتوكن صالح لا ينفّذ شيئًا لو كانت الموافقة المركزية مُبطلة/منتهية/مستَهلكة. أثُبت في `test_valid_token_denied_by_central_gate` و`test_revoke_then_token_denied`.
3. **[مُحدَّث بعد الدمج — أصبح fail-closed]** `luna_gate.require_configured` كان يمرر أي أصل عند غياب البوابة (fail-open) — هذا **عيب أُصلح**: بلا بوابة، فقط origin='user' يمرّ؛ agent/remote_user/background يُرفضون صراحةً (`{permission} denied: central gate not configured`). موثق ومختبر في `test_require_configured_fail_closed_without_gate` و`test_unconfigured_gate_denies_remote_power_even_with_valid_token`.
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
- دورة الإصلاح النهائية: فحص `_safe_path` (`modules/core/loky_pc_remote.py:332`) وتحليل TOCTOU: دالة `resolve()` تُبطل الروابط الرمزية وقت التحقق، والاختبارات المباشرة الجديدة (`tests/test_post_merge_repair.py::TestPcRemoteSafePathValidation` — 7 اختبارات) تثبت رفض الخروج من الجذور، والأجزاء/الأسماء/الامتدادات المحجوبة، ورابط رمزي قائم يخرج من الجذر. **السباق المتبقي**: تبديل symlink بين التحقق والقراءة/الكتابة الفعلية في `get_file`/`put_file` غير قابل للإثبات من اختبارات mock على Linux — **WINDOWS VERIFIED مطلوب لاحقًا** (سلوك روابط رمزية Windows، وامتيازات إنشائها، وفحص الملف بعد الفتح).
- مسارات قراءة `get_file`: بوابات محلية قوية؛ الربط المركزي يُنصح به في خارطة ما بعد التحضير.

---

# إضافة دورة الإصلاح النهائية — إغلاق بوابة تنفيذ إعادة التشغيل (SessionReplayer)

> التاريخ: دورة الإصلاح النهائية (فرع `fix/veio-final-repair-cycle-1edab4`).
> الحالة: **IMPLEMENTED — INTEGRATION TESTED**.

## المسار المُصلَح

`modules/core/loky_control_sessions.py::SessionReplayer._execute` كان ينفّذ `open_app`
(عبر `launch_app`) و`open_url` (عبر `webbrowser.open`) دون فحص مركزي عند نقطة التنفيذ،
رغم إدراجهما في `SAFE_ACTIONS`. كانت الحماية السابقة عند واجهة الدخول فقط
(`_launch_session_replay` / `_launch_automation_run`: طوارئ + صلاحية `computer_control` +
تأكيد صريح + تصفية الأفعال الآمنة + قصور المخطط) — حقيقية لكنها ليست فرضًا مركزيًا عند التنفيذ.

## التصحيح

- فحص مركزي فوري قبل كل أثر جانبي: `luna_gate.require("app_control", name, origin=...)`
  قبل `launch_app`، و`luna_gate.require("browser", url, origin=...)` قبل `webbrowser.open`.
- **أصل الفعل صادق**: إعادة التشغيل تُنفّذ أفعالًا قرّرها الوكيل (سجلات JSONL للوكيل)، لذا الأصل
  الافتراضي هو `agent` — نفس القاعدة المطبقة على `ComputerAgent` لنفس الأثر الجانبي. الاعتماد
  على تأكيد المستخدم قبل الإعادة يبقى طبقة إضافية ولا يُغني عن الترخيص المركزي.
- فشل مفتوح: بلا بوابة مركزية = رفض؛ مُبطلة/منتهية/طوارئ = رفض؛ والـsummary يُعلن عدد
  الخطوات المرفوضة مركزيًا بدل عدّها نجاحًا.
- عزل قرار السياسة: `gate_origin` معامل قابل للحقن من كود الاتصال الموثوق فقط (main.py)،
  ولا يُشتق أبدًا من بيانات المخطط المُعاد تشغيله. بدائل السياسة (user-origin للإعادات
  المعتمدة من المستخدم) موثقة كقرار مالك قائم (D-04) — لم تُغيَّر دلالات الأصول القائمة.
> **قرارات المالك المعلَّقة D-01…D-04** (تأليف الإدخال للوكيل، `shell=True`، أصل-user في `computer_control.py`، fail-open لأصل-user): موثَّقة بالكامل مع البدائل في `docs/preparation/OWNER_DECISIONS_D01_D04.md` — لم يُنفَّذ أيٌّ منها من طرف واحد.

## الحفاظ على الضوابط السابقة

تأكيد المستخدم، تصفية الأفعال الآمنة (`filter_safe_actions` — مصدر واحد للحقيقة يُستخدم
أيضًا في معاينة التأكيد)، قصور http/https قبل البوابة، فحص التوقف بين الخطوات، وسجل JSONL.

## التغطية الاختبارية الجديدة

`tests/test_post_merge_repair.py::TestSessionReplayerCentralGating` (14 اختبارًا):
رفض بلا بوابة (run + _execute، للفعلين)، تنفيذ بموافقة صحيحة، إبطال، انتهاء صلاحية،
طوارئ، قصور http/https قبل البوابة، بقاء التصفية والضوابط، توقف بين الخطوات،
وإثبات استعادة `webbrowser.open`. كما حُدِّث اختبار إعادة التشغيل في
`tests/test_phase5_control.py` ليعمل ببوابة معتمدة (الواقع الجديد fail-closed).

---

# إضافة مهمة الإصلاح بعد الدمج — المصفوفة الكاملة لأفعال PcRemote

> الأصل الفعلي لكل فعل في PcRemote هو **remote_user** (أوامر من الهاتف المقترن عبر `loky_link.pc_action`) —
> لا يمكن لحمولة الطلب تزوير الأصل؛ `origin` يُنشأ في كود التطبيق الموثوق (`PcRemote._central`).
> fail-closed: بلا بوابة مركزية = DENY لكل الأفعال المحمية حتى مع توكن تأكيد محلي صالح.

## مصفوفة الأفعال

| الفعل | الخطر | الصلاحية المركزية | تأكيد مستخدم | موقع البوابة | الاختبار |
|---|---|---|---|---|---|
| status | منخفض (قراءة قياسات) | بلا بوابة (موثقة) | لا | — | `test_status_and_processes` |
| processes | منخفض (قراءة قائمة) | بلا بوابة (موثقة) | لا | — | `test_status_and_processes` |
| list_dir | **خصوصية** (بنية ملفات المستخدم) | `privacy_read` (medium) | توكن محلي غير كافٍ وحده | `_central` ~سطر 438 | `test_list_dir_*` |
| search_files | **خصوصية** | `privacy_read` | لا | `_central` ~سطر 447 | fail-closed matrix |
| get_file | **خصوصية** (تنزيل محتوى ملف) | `privacy_read` | توكن مرتبط بالأمر+المسار + حجب أسرار | `_central` ~سطر 471 | `test_get_file_*` |
| put_file | عالٍ (كتابة/رفع) | `fs_write` | قيود امتداد تنفيذية | `_central` ~سطر 491 | `test_put_file_*` |
| mouse_move / mouse_abs / mouse_click / scroll | متوسط (تحكم إدخال) | `app_control` | لا | `_central` | `test_input_actions` |
| type_text | متوسط (إدخال نص) | `app_control` | لا | `_central` ~سطر 528 | `test_type_text_*` |
| key_combo | متوسط | `app_control` | لا (قائمة combos مسموحة) | `_central` ~سطر 533 | fail-closed matrix |
| clip_get | **خصوصية** (محتوى الحافظة) | `privacy_read` | لا | `_central` ~سطر 537 | `test_clip_get_*` |
| clip_set | متوسط (تعديل حافظة) | `app_control` | لا | `_central` ~سطر 542 | `test_clipboard` |
| macro_list | منخفض (قراءة أسماء) | بلا بوابة (موثقة) | لا | — | `test_macros_*` |
| macro_save | متوسط (كتابة ماكرو) | `app_control` | تحقق خطوات قبل البوابة | `_central` ~سطر 556 | `test_macro_save_*` |
| macro_delete | متوسط (حذف ماكرو) | `app_control` | لا | `_central` ~سطر 564 | `test_macros_*` |
| macro_run | عالٍ (تنفيذ خطوات) | `app_control` | **بلا تجاوز**: فحص شامل + كل خطوة عبر `run()` (يعيد الفحص) | `_central` ~سطر 574 | `test_macro_run_*` |
| kill_process | عالٍ | `app_control` | توكن مرتبط بالاسم + حماية نظام | `_central` ~سطر 431 | `test_kill_*` |
| shutdown / restart / sleep (power) | عالٍ | `app_control` | توكن مرحلتين + `cancel_power` | `_central` ~سطر 603 | `test_power_*` |
| lock | منخفض | بلا بوابة (موثقة) | لا | — | `test_safe_actions_*` |
| volume_up / volume_down / mute | منخفض | بلا بوابة (موثقة) | لا | — | `test_safe_actions_*` |
| play_pause / next / prev | منخفض | بلا بوابة (موثقة) | لا | — | `test_safe_actions_*` |
| open_app | متوسط-عالٍ | `app_control` | لا | `_central` ~سطر 625 | `test_safe_actions_*` |
| open_url | متوسط | `browser` | قصر على http/https | `_central` ~سطر 629 | `test_rejects_*` |
| screenshot | **خصوصية عالية** | `privacy_read` | لا | `_central` ~سطر 633 | `test_screenshot_*` |
| cancel_power | منخفض (أمان — إلغاء) | بلا بوابة (موثقة عمدًا) | لا | — | `test_power_*` |

## القرارات الموثقة

1. **قراءات الملفات عن بُعد → `privacy_read` وليس `fs_read`**: `fs_read` ليس في `APPROVAL_REQUIRED` (سياسة
   low-risk الافتراضية تسمح به) فكانت الفحوص تمر بلا فرض فعلي. القراءة عن بُعد لمحتوى ملفات المستخدم
   حساسة-الخصوصية، و`privacy_read` (medium، ضمن APPROVAL_REQUIRED) يفرض موافقة/انتهاء/إبطال/طوارئ فعليًا.
   `fs_read` يبقى مستوى القراءة المحلية منخفض المخاطر.
2. **الماكرو لا يتجاوز البوابة**: فحص شامل عبر `_central` عند macro_run + كل خطوة تُنفذ عبر `self.run()`
   فتعيد فحص فعلها الخاص (منع استغلال ماكرو لتجميع أفعال محمية).
3. **توكن التأكيد المحلي طبقة إضافية فقط**: الفحص المركزي عند نقطة التنفيذ بعد نجاح التوكن؛ توكن صالح
   لا ينفذ شيئًا إذا كانت الموافقة المركزية مبتلة/منتهية/مستهلكة أو الطوارئ فعالة.
4. **`PermissionManager.revoke_permission`** أُضيف (كان مفقودًا)؛ و**إصلاح fail-closed في صلاحية انتهاء**:
   `expires_at` غير قابل للتحليل أو naive → غير صالحة (كان يرمي TypeError غير ملتقط).
5. **ربط بوابات الواجهة القديمة بالمركزي**: `permissions_bridge.py` — لا متجر صلاحيات ثانٍ يختلف عن المركزي.
6. **[تحديث إغلاق الأساس — مُنفَّذ] `open_app`/`open_url` الصادران عن الوكيل بُوبا مركزيًا**: في
   `loky_computer_agent.py::_execute` أصبح كل منهما يستدعي `luna_gate.require(..., origin="agent")`
   فورًا قبل التنفيذ (`app_control`/`browser` — مطابق لقاعدة PcRemote وshell)، fail-closed بلا بوابة.
   مُختبَر بأحد عشر اختبارًا (`TestComputerAgentCentralGating` — محدَّث في دورة الإصلاح النهائية):
   رفض بلا بوابة (open_app/open_url)، تنفيذ بموافقة session، رفض بعد الإبطال، رفض عند انتهاء الصلاحية
   (open_app/open_url)، رفض عند إيقاف الطوارئ — والـAPI الحقيقي (launcher/المتصفح) لا يُستدعى مطلقًا عند الرفض.
   **ما زال مؤجلًا (DEFER)**: بوب إجراءات محاكاة الإدخال (type/click/key/drag) في الوكيل مركزيًا — تغيير
   سلوكي واسع يحتاج قرار مالك (بوابات UI الحالية تمنح `app_control` session عبر الجسر؛ عجز البوابة
   المركزية سيعطّل وظائف الوكيل الأساسية). موثق كعمل لاحق بقرار واضح، وليس ثغرة مكتومة.
7. **بقي خارج الإصلاح العميق (موثق)**: `computer_control.py` (أصل-مستخدم — بوابات الواجهة القائمة + جسر
   المزامنة المركزية)؛ سياسة `shell=True` المقيّدة في الوكيل (BLOCKED_SHELL + بوابة مركزية + تأكيد إرشادي)
   وتحليل أعمق لاستبدالها بتنفيذ وسيطات مهيكلة = عمل لاحق.
8. **بلا بوابة (موثقة عمدًا)**: status/processes/macro_list/lock/volume/mute/media/cancel_power — قراءة
   قياسات أو أفعال أمان/راحة منخفضة المخاطر؛ ليست "غير محمية بالخطأ" بل قرار موثق.

## سيناريوهات الأمن — مغطاة باختبارات جديدة (`tests/test_post_merge_repair.py`)

1. بلا بوابة → DENIED وAPI لا يُستدعى (list_dir/type_text/macro_run/kill_process)
2. موافقة صالحة → تنفيذ (privacy_read/app_control)
3. once → تنفيذ واحد بالضبط ثم DENIED
4. منتهية → DENIED (بما فيها expires_at غير قابل للتحليل — fail-closed)
5. مبطلة → DENIED
6. إيقاف طوارئ → DENIED لكل شيء؛ بعد الإلغاء يرجع التخويل
7. توكن محلي صالح بلا بوابة → DENIED (kill_process)
8. status يبقى يعمل بلا بوابة (سلوك موثق)

---

## تحديث تنفيذ المسارات — 2026-12-05 (فرع `feature/phase1-central-gating-d01-d04`)

هذا التحديث يسجل تنفيذ الإغلاقات التي وثّقها هذا التدقيق، ولا يغيّر أي استنتاج سابق:

- **loky_computer_agent (مدخلات الوكيل):** `_gate_input` تستدعي `luna_gate.require('app_control', …, origin='agent')` قبل كل فعل (click/double_click/right_click/move/type/key/scroll/drag) — D-01. الاختبار: `tests/test_central_gating_phase1.py` (رفض بلا بوابة، صفر آثار جانبية، لا تجاوز بتغيير الأصل، استهلاك/انتهاء الموافقة، الإيقاف الطارئ).
- **shell:** مسار منظّم جديد `{"action":"shell","args":[…]}` يُنفَّذ `shell=False` بعد فحص BLOCKED_SHELL والبوابة — D-02 مرحلة 1. مسار `command` النصي القائم بقي (بوابة + حظر) حتى اكتمال الهجرة. اختبار تكافؤ مقارن بين المسارين موجود في ملف الاختبارات.
- **computer_control (أصل-المستخدم):** `launch_app`/`open_folder`/`_open_website` تمر بـ `_central_user_gate(…, origin='user')` عند نقطة التنفيذ — D-03.
- **lok_partial_features (fs_write):** `create_file` و`approve_file_edit` تمران بـ `luna_gate.require('fs_write', …, origin='user')` قبل الكتابة/الاستبدال — D-03؛ سحب الموافقة يوقف الكتابة فورًا (اختبار يثبت عدم كتابة الملف عند الرفض).
- **luna_gate (D-04):** المرور الانتقالي لأصل-المستخدم بلا بوابة بقي موثقًا ويُسجَّل تحذيرًا لمرة واحدة (`_warn_user_pass_once`).

المتبقي بعد هذا التحديث (كما في التدقيق الأصلي): التحقق اليدوي على أجهزة Windows حقيقية لسلوك TOCTOU/Symlink في مسارات الملفات، وسلوك البوابة تحت الحِمل الفعلي، ونتائج CI على هذا الفرع (لم تُتحقق عند كتابة هذا التحديث). المجموعة المحلية وقت التنفيذ: 1133/1133 PASS (Windows 10 19045.7807، Python 3.14.10).
