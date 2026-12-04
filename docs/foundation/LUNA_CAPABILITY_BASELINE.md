# LUNA CAPABILITY BASELINE — خط أساس القدرات وحالة تحققها

> التاريخ: 2026-12-04 · القاعدة: كل قدرة = **ZERO VERIFIED** حتى يُذكر دليل اختبار فعلي.
> المنهجية: مطابقة وحدات `modules/` الفعلية (67 ملفًا في 5 حزم) مع ملفات `tests/` (87 ملفًا).
> التنفيذ المرجعي: `PYTHONPATH=".:modules/core:modules/study:modules/learning:modules/ui:modules/company" python3 -m pytest tests/ -q` → **943 ناجحًا / 0 فاشل**.

## 1. وحدات ذات تغطية اختبار مباشرة (دليل موجود)

| القدرة | الوحدة | الدليل (اختبار) | حالة التحقق |
|---|---|---|---|
| توجيه النماذج | `lok_model_router.py` | `test_model_router.py`, `test_router_images.py` | ✅ مُختبَرة (وحدة) |
| حلقة الوكلاء | `loky_agent_loop.py` | `test_agent_loop.py` (+legacy) | ✅ مُختبَرة (وحدة) |
| ذاكرة حوارية/يومية | `loky_dialog_memory.py`, `loky_daily_memory.py` | `test_dialog_memory.py`, `test_daily_memory.py` | ✅ مُختبَرة (وحدة) |
| تدقيق محادثات | `loky_chat_audit.py` | `test_chat_audit.py` | ✅ مُختبَرة |
| تسجيل أخطاء | `loky_error_log.py` | `test_error_log.py` | ✅ مُختبَرة |
| أدوات مستندات | `loky_document_tools.py` | `test_document_tools_exports.py`, `test_format_converter.py` | ✅ مُختبَرة |
| تضمينات (embeddings) | `loky_embeddings.py` | `test_web_intelligence.py` جزئيًا | ⚠️ مُختبَرة جزئيًا |
| صوت/كلام | `loky_speech.py` (modules/learning) | `test_speech.py`, `test_phase6_voice.py` | ✅ مُختبَرة (وحدة — لا تحقق عتاد مايك فعلي) |
| wake-word | `lok_wake_word.py` | `test_wake_word_source.py` | ⚠️ حماية مصدر فقط |
| تحكم الحاسوب | `computer_control.py`, `loky_computer_agent.py` | `test_phase5_control.py`, `test_pc_remote*.py`, `test_wol_and_remote.py` | ⚠️ وحدة — **بلا بوابة صلاحيات مركزية** (D5) |
| بحث ويب | `lok_web.py` | `test_web_budget.py`, `test_web_intelligence.py` | ✅ مُختبَرة (وحدة) |
| رؤية (Gemini) | `test_gemini_vision_auth.py` | تحقق مصادقة فقط | ⚠️ جزئي |
| دراسة | `modules/study` | `test_phase7_study.py`, `test_study_center_plus.py`, `test_study_options_end_to_end.py` | ✅ مُختبَرة |
| واجهة/ثيمات | `luna_design/`, `lok_ui_kit.py` | `test_identity.py`, `test_glass.py`, `test_design_system.py`, عقد تخطيط/صفحات/تنقل | ✅ مُختبَرة (عقود مصدر) |
| لوحة أوامر Ctrl+K | `modules/ui/command_palette.py` | `test_command_palette.py` | ✅ مُختبَرة |
| حماية المهام والصلاحيات والأحداث (الجديد) | `modules/foundation/` | `test_foundation_contracts.py` (20), `test_foundation_events_tasks.py` (24), `test_foundation_security_infra.py` (20) | ✅ مُختبَرة |

## 2. وحدات بلا دليل تحقق كافٍ (تُعامَل كغير موثقة)

| القدرة | الوحدة | السبب |
|---|---|---|
| ذاكرة موسّعة | `loky_memory_plus.py` | لا ملف اختبار مخصص — جزء من مجموعات عامة فقط |
| ذكاء عاطفي | `loky_emotional_intelligence.py` | لا ملف اختبار مخصص |
| محرك اجتماعي | `loky_social_engine.py` | `test_social_engine.py` موجود لكن نطاقه جزئي |
| تحكم عن بُعد PC | `loky_pc_remote.py` | اختبارات بروتوكول فقط — **بلا تحقق طرف-لطرف على Windows** (D10) |
| ضبط دقيق (finetuning) | `loky_finetuning.py` | لا ملف اختبار مخصص |
| تقييم ذاتي | `loky_eval.py`, `test_persona_eval.py` | نطاق محدود |
| أتمتة يومية | `lok_automations.py` | `test_phase5_automations.py` — جزئي |
| التكاملات الخارجية | — | `test_integrations.py` — يتحقق من توفر المكتبات لا من التشغيل الفعلي |

## 3. ما لا يمكن التحقق منه في هذه البيئة (صراحةً)

- **تشغيل فعلي على Windows** (بيئة التطوير هنا Linux headless، Python 3.12، بلا Qt رسومية) — التحقق الوحيد هو CI `windows-latest`.
- **عتاد حقيقي**: مايكروفون، سماعات، TTS فعلي، WOL فعلي.
- **استدعاءات مزوّدين حقيقية** — الاختبارات تستخدم بروتوكولات مزيّفة، وهذا صحيح ومقصود.

## 4. خلاصة

- 943 اختبارًا تعمل — لكن الرقم وحده **ليس دليل قدرة**؛ الدليل هو تطابق وحدة ↔ اختبار.
- الخط الأكثر ضعفًا: قدرات التحكم/الوكالة بلا بوابة صلاحيات مركزية (عولجت العقدة الأساسية في `modules/foundation/permissions.py`، والربط بالوحدات القديمة مرحلة قادمة في LUNA_ROADMAP.md).
- أي ادعاء مستقبلي عن قدرة يجب أن يستشهد بصف من هذا الجدول أو يحدّثه.
