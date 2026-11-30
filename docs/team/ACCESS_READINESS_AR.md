# جاهزية الوصول للمستودع قبل دعوة الموظفين

## الحالة الحالية

**تنظيف الفروع والتاريخ المنقح اكتمل، لكن الوصول للموظفين ما زال متوقفًا على مسح GitHub cached objects وحماية main.**

## ما تم إنجازه
- تم حفظ نسخة احتياطية خاصة من بيانات التشغيل الـ22، ونسخة Git bundle كاملة قبل إعادة الكتابة.
- أُخرجت مجلدات `lok_data/` و`study_data/` و`self_improvement_data/` من كل التاريخ القابل للوصول عبر `main` باستخدام `git-filter-repo`.
- تحقق أمر `git rev-list --objects main` داخل Workflow من خلو تاريخ main المنقح من هذه المسارات.
- تم Force Push للتاريخ المنقح باستخدام lease على SHA القديم.
- حُذفت فروع الصيانة المؤقتة، وأزيلت Artifacts الاحتياطية المؤقتة من GitHub.
- فحص الفروع أكد وجود `main` فقط، ولا توجد Pull Requests أو forks.
- شجرة `main` الحالية لا تحتوي ملفات بيانات تشغيل متتبعة.
- تمت إضافة Guard إلى CI يمنع إضافة بيانات التشغيل إلى Git مستقبلًا.

## متابعة GitHub Support
عند طلب Commit قديم مباشرة بالـSHA، لا يزال GitHub يعرض بعض الكائنات القديمة. هذه cached/unreachable objects وليست ضمن تاريخ `main` الحالي. يلزم طلب GitHub Support لإزالة cached views وتشغيل server-side garbage collection عند قبولهم الحالة.

التفاصيل ومعرفات أقدم commits في [Issue #10](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/issues/10).

لا تضف الموظفين قبل إغلاق هذه المتابعة؛ فإعادة كتابة التاريخ وحدها لا تضمن إزالة النسخ المخزنة مؤقتًا على GitHub أو النسخ المحلية القديمة.

## حماية فرع main
فرع `main` لا يزال غير محمي. يلزم Rule تستهدف `main` وتشترط Pull Request ونجاح فحص CI، وتمنع Force Push وحذف الفرع.

[Issue #9 — إعداد حماية main](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/issues/9).

بحسب توثيق GitHub الحالي، Branch protection وRulesets للمستودعات الخاصة تتطلب GitHub Pro أو Team أو Enterprise؛ GitHub Free يتيحها للمستودعات العامة. لن نحوّل هذا المستودع إلى Public لمجرد تفعيل الحماية. راجع [توافر القواعد حسب الخطة](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets).

## النسخ الاحتياطية
النسخة الاحتياطية الكاملة محفوظة خارج GitHub، وتشمل Git bundle قبل التنظيف وأرشيف بيانات التشغيل. لا ترفعها إلى المستودع ولا تشاركها مع الموظفين.

## قرار الوصول
**لا ترسل دعوات متعاونين قبل إغلاق Issue #10 وIssue #9.** بعد ذلك ابدأ بأقل صلاحيات لازمة، واطلب من كل موظف استنساخ المستودع من جديد؛ يمنع استخدام أي clone قديم أو إعادة دمج تاريخ سابق.
