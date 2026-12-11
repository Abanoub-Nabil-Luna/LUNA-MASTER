# تقرير دفعة: تمييز المتحدثين + تهيئة النماذج — إغلاق needs_setup

**التاريخ:** 2026-12-11
**الحالة قبل الدفعة:** `speaker_recognition` و `model_finetuning` = needs_setup
**الحالة بعد الدفعة:** الاثنتان = ready (منفَّذة ومختبرة offline؛ التحقق النهائي بالمايك/الكرت على جهاز المالك)
**النتيجة:** العدّادات **69 ready / 7 partial / 1 needs_setup** — العنصر الوحيد المتبقي (spatial_hologram) يحتاج عتاد عرض هولوغرام فعليًا لا لابتوب.

## 1) CAP-speaker_recognition — وحدة جديدة

**المصدر المعتمد:** [resemblyzer](https://github.com/resemble-ai/resemblyzer) (Apache-2.0) — متجهات d-vector بعد 256؛ بديل متوافق محليًا: pyannote embedding (MIT) الموجود أصلًا لميزة ملاحظات الاجتماعات.

**الملفات:**
- `modules/voice/luna_speaker_recognition.py` — تسجيل بصمات (enrollment) بحد أدنى 3 عينات + تمييز/تحقق بجيبية التشابه + مخزن JSON محلي بحذف نهائي.
- `tests/test_luna_speaker_recognition.py` — **18 اختبارًا offline** بمتجهات وهمية: خصائص الجيبية، التطبيع والمتوسط، بوابة الموافقة الصريحة، الحد الأدنى للعينات، رفض الأسماء والأبعاد غير الصالحة، الاستمرارية وإصلاح الملف التالف، تمييز أقرب متحدث/مجهول/العتبة، الصدق بدون resemblyzer، الحذف النهائي.

**قواعد الصدق:**
- البصمة (متجه أرقام) على الجهاز فقط — لا شبكة ولا سحابة، ولا يخرج أي مقطع صوتي.
- التسجيل بلا موافقة صريحة = حالة `error_consent_required` — لا التفاف.
- التمييز تلميح تخصيص («أهلًا يا أبونوب») وليس تحقق هوية أمنيًا — مذكور في كل نتيجة.
- الحذف `remove(name)` يمسح البصمة نهائيًا من الملف المحلي.

## 2) CAP-model_finetuning — تغطية اختبارية للوحدة الموجودة

اكتشفنا أن `modules/core/loky_finetuning.py` كان مُنفَّذًا بالكامل (تحقق JSONL مع كشف الأسرار، تقرير بيئة، `prepare_run` صادق، و`train_lora` حقيقي بـ peft) لكن **بدون أي اختبارات ولا ربط بالسجل** — فكانت حالته needs_setup بحق لغياب أدلة قابلة للفحص.

**الملفات:**
- `tests/test_loky_finetuning.py` — **9 اختبارات offline**: قبول/رفض أزواج instruction-output وprompt-completion، رفع ملف مفقود/لاحقته خاطئ، إبلاغ الأسطر غير الصالحة، إيقاف الأمثلة الشبيهة بالأسرار (`sk-…`)، صدق تقرير البيئة، رفض `prepare_run` بلا تبعيات تدريب أو بمعرفات نماذج خاطئة (`../`)، ورفض `train_lora` الصامت قبل بيئة جاهزة — **لا يُنشأ أي مجلد محول عند الرفض**.

## 3) السجلات المُحدَّثة (سلسلة المصدر الواحد)

1. `modules/core/lok_capabilities.py` FEATURES → الاثنتان ready.
2. `data/catalogs/LOKY_UNIFIED_226_MAP_AR.json` — مُعاد توليده (سطرا الحالة فقط).
3. `data/catalogs/CAPABILITY_STATUS_AR.json` — **69/7/1**.
4. `docs/reports/FEATURE_TRACEABILITY_MATRIX_*` — مُعاد بناؤها.

## 4) الإعداد على جهاز المالك (اختياري، مرة واحدة)

- تمييز المتحدثين: `python -m pip install resemblyzer` ثم سجّل 3 عينات (5 ثوانٍ لكل عينة) باسمك باحتكار موافقة. اختياري: `LUNA_SPEAKER_THRESHOLD`.
- Fine-tuning: ثبّت torch لمنصتك أولًا ثم قسم `CAP-model_finetuning` في `requirements-optional.txt`؛ QLoRA يتطلب كرت NVIDIA (CUDA). التدريب لا يبدأ أبدًا إلا بتأكيد صريح بعد `prepare_run`.
