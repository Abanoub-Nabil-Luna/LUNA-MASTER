# LUNA SECURITY ARCHITECTURE — معمارية الأمن والصلاحيات

> التاريخ: 2026-12-04 · المصدر: `modules/foundation/permissions.py`
> الحالة: **منفّذ ومُختبَر** (20 اختبارًا في `tests/test_foundation_security_infra.py`).
> السياق: العيب D5 في التدقيق — «لا صلاحيات مركزية» كان حرجًا قبل أي وكيل مستقل.

## 1. مستويات الصلاحيات (PERMISSION_LEVELS — 8)

| المستوى | المعنى | المخاطرة (`RISK_LEVELS`) |
|---|---|---|
| `none` | قراءة حالة داخلية | info |
| `fs_read` | قراءة ملفات | info |
| `fs_write` | كتابة/حذف ملفات | **موفَق عليها** |
| `app_control` | فتح/تحكم تطبيقات | **موفَق عليها** |
| `browser` | أتمتة متصفح | **موفَق عليها** |
| `shell` | تنفيذ أوامر نظام | **موفَق عليها** |
| `network` | نقل بيانات خارجي | **موفَق عليها** |
| `memory_write` | تعديل ذاكرة المستخدم | **موفَق عليها** |

`APPROVAL_REQUIRED = {'fs_write', 'memory_write', 'shell', 'app_control', 'browser', 'network'}`.

## 2. نظام الموافقات (ApprovalManager)

```python
from permissions import PermissionManager, PermissionDenied

pm = PermissionManager()
pm.authorize("shell", "تنفيذ أمر git status")   # يرفع PermissionDenied بلا موافقة
pm.grant_session("shell", "جلسة عمل git", expires_in=1800)
pm.authorize("shell", "...")                     # الآن يُسمح (يستهلك موافقة once عند الطلب)
pm.revoke_session("shell")                       # إبطال فوري
pm.reset_session()                               # إيقاف طوارئ — إبطال كل شيء
```

ضمانات مُنفَّذة:
- **مصدر الحقيقة الوحيد = موافقة حية**: `is_allowed` يستهلك الموافقة (`consume`) — موافقة `once` تُستهلك مرة واحدة، وموافقة `session` تنتهي بـ`expires_at` أو بالإبطال.
- **سجل تدقيق** (`audit_log`) لكل منح/إبطال/استهلاك.
- **إيقاف طوارئ** (`reset_session`) يبطل كل الموافقات دفعة واحدة.

## 3. القواعد الإلزامية للوكلاء القادمين (طبقة C)

1. **ممنوع** إنشاء تجاوز صلاحيات خاص — كل فعل حساس يمر عبر `PermissionManager`.
2. كل مهمة تُعلن `permissions` المطلوبة في `Task.permissions` قبل التشغيل.
3. فعل يحتاج موافقة → حالة `WAITING_FOR_APPROVAL` + حدث `task.needs_approval`.
4. الرفض (`resolve_approval(denied)`) → إلغاء المهمة، لا محاولة بديلة خفية.

## 4. الأسرار (تصميم — غير منفّذ في هذه المرحلة)

- `modules/foundation/logging_setup.py` يخفي الأسرار من السجلات فعليًا (`redact`): أنماط `sk-`/`gsk_`/`ghp_`، `api_key=`/`token=`/`secret=`/`password=`.
- تخزين أسرار Windows الآمن (Credential Manager / keyring): **تصميم فقط** — لا مكتبة أُضيفت.
- ممنوع أي مفتاح في الشيفرة أو الاختبارات أو الأرشيفات — مفروض بمراجعة PR.

## 5. ما لم يُنفَّذ بعد (صراحةً)

| البند | الحالة |
|---|---|
| عزل ملفات فعلي (sandbox مسارات) | تصميم فقط |
| تنفيذ أوامر مقيّد فعلي (restricted shell) | تصميم فقط |
| عزل عمليات (process isolation) | تصميم فقط |
| مخزن أسرار Windows | تصميم فقط |
| ربط الوحدات القديمة (computer_control وغيرها) بالبوابة المركزية | تصميم فقط — خطوة في LUNA_ROADMAP.md |
