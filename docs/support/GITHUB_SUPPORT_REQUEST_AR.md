# طلب GitHub Support — إزالة cached Git objects الخاصة ببيانات LUNA

افتح [GitHub Support Portal](https://support.github.com/contact) من حساب مالك المستودع، ثم أرسل طلبًا متعلقًا بإزالة بيانات خاصة من Git history.

## نص الطلب المقترح

مرحبًا فريق GitHub Support،

أحتاج مساعدة في إزالة cached views والكائنات غير المرتبطة من مستودع خاص بعد إعادة كتابة تاريخه لإزالة بيانات تشغيل شخصية.

- Repository: `Abanoub-Nabil-Luna/LUNA-MASTER`
- Visibility: Private
- Branch currently published: `main`
- First commit created immediately after the history rewrite: `6adad4b37933628163af45fd29613577a437cf15` (subsequent commits only update documentation)
- First affected commit for `study_data/` and `self_improvement_data/`: `e1db2ad7a3c48ee7266f1e3d8ac4ae861d86537d`
- First affected commit for `lok_data/`: `30f3030a5aac1183cc2356c7b03b85e9fd9e7464`
- Affected paths: `lok_data/`, `study_data/`, `self_improvement_data/`
- Pull requests: 0
- Forks: 0
- Remaining branch refs after cleanup: `main` only

تم استخدام `git-filter-repo` لإزالة هذه المسارات من التاريخ القابل للوصول عبر `main`، ثم تم Force Push للتاريخ المنقح. تحقق Git داخل عملية التنقية من عدم بقاء هذه المسارات في كائنات تاريخ `main`. ومع ذلك، ما زالت بعض الـCommits القديمة تعرض عند فتحها مباشرةً بالـSHA.

أرجو:
1. إزالة cached views لهذه الـCommits.
2. تنفيذ server-side garbage collection لإزالة Git objects غير المرتبطة إذا أمكن.
3. التحقق مما إذا كانت هناك internal refs أخرى تحتاج إزالة.

هذه الملفات كانت تحتوي سجلات محادثات/مرفقات، وبيانات دراسة، وإعدادات ربط أجهزة، وسجلات مولدة؛ لم تكن مطلوبة في المستودع المشترك. لا أرفق محتوى هذه الملفات في الطلب.

شكرًا لكم.

## ملاحظات
- لا ترفع ملف النسخة الاحتياطية الكامل إلى Support إلا إذا طلبه الفريق صراحةً.
- لا تضع مفاتيح API أو محتوى المحادثات أو تقارير الدراسة داخل نص الطلب.
- سجّل رقم التذكرة ورد Support في Issue #10.
