# -*- coding: utf-8 -*-
"""إثراء تدقيق الأنظمة الستين: مكونات ناقصة + روابط خدمات VEIO حقيقية للـ24 partial."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
AUDIT = BASE / "data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json"

LINKS = {
    "software_engineer": [
        {"service": "ToolRegistry (بوابة أدوات الوكيل)", "module": "modules/core/veio_tool_registry.py", "role": "تسجيل أدوات التنفيذ بمخططات مدققة قبل أي استدعاء"},
        {"service": "سجل مهام الوكلاء الخلفية", "module": "modules/core/veio_background_jobs.py", "role": "تشغيل خطوات البناء والاختبار كوظائف قابلة للإلغاء"},
    ],
    "cognitive_core": [
        {"service": "سجل الأحداث الموحد للجلسات", "module": "modules/core/veio_session_event_store.py", "role": "سياق الجلسة الذي يغذّي التفكير والاسترجاع"},
        {"service": "مُوجّه النماذج", "module": "modules/core/lok_model_router.py", "role": "اختيار النموذج لكل مهمة تفكير"},
    ],
    "agent_orchestrator": [
        {"service": "سجل مهام الوكلاء الخلفية", "module": "modules/core/veio_background_jobs.py", "role": "طوابير وإلغاء ومتابعة المهام طويلة الأمد"},
        {"service": "ToolRegistry", "module": "modules/core/veio_tool_registry.py", "role": "تنفيذ خطوات الوكلاء عبر أدوات مسجلة فقط"},
    ],
    "files_data": [
        {"service": "سجل الأحداث الموحد", "module": "modules/core/veio_session_event_store.py", "role": "أثر عمليات الملفات في سجل الجلسة"},
        {"service": "أدوات المستندات الحالية", "module": "modules/core/loky_document_tools.py", "role": "القراءة/الفهرسة الموجودة التي تُبنى عليها دورة الحياة"},
    ],
    "security_governance": [
        {"service": "البوابة المركزية للصلاحيات", "module": "modules/core/luna_gate.py", "role": "بوابة الموافقة الإلزامية لكل إجراء حساس"},
        {"service": "حارس الاتصال الخارجي", "module": "modules/foundation/outbound_guard.py", "role": "ضبط النطاقات المسموحة قبل أي طلب شبكة"},
    ],
    "internet_research": [
        {"service": "حارس الاتصال الخارجي", "module": "modules/foundation/outbound_guard.py", "role": "الفلتر الأول لكل بحث شبكي"},
        {"service": "سجل الأحداث الموحد", "module": "modules/core/veio_session_event_store.py", "role": "توثيق المصادر التي وُجدت فعليًا"},
    ],
    "study_center": [
        {"service": "أدوات دراسة الوسائط", "module": "modules/study/loky_media_study_tools.py", "role": "تحليل الوسائط التعليمية الموجود"},
        {"service": "مجدول المذاكرة التكيفي", "module": "modules/study/loky_adaptive_scheduler.py", "role": "قوائم المراجعة والتكرار المتباعد"},
    ],
    "media_studio": [
        {"service": "استوديو الصوت", "module": "modules/study/lok_audio_studio.py", "role": "الأساس الحالي لتوسيع الفيديو والتحويل"},
        {"service": "أدوات دراسة الوسائط", "module": "modules/study/loky_media_study_tools.py", "role": "طلبات التحليل الموحدة"},
    ],
    "evolution_personalization": [
        {"service": "سجل الأحداث الموحد", "module": "modules/core/veio_session_event_store.py", "role": "مصدر أنماط الاستخدام للتطور"},
        {"service": "البوابة المركزية للصلاحيات", "module": "modules/core/luna_gate.py", "role": "حراسة أي تعلم يعدّل سلوكًا"},
    ],
    "hardware_intelligence": [
        {"service": "تشخيصات النظام", "module": "modules/core/luna_system_diagnostics.py", "role": "قراءات العتاد الموجودة التي تُوثَّق"},
        {"service": "حارس الحرارة", "module": "modules/core/loky_thermal_guard.py", "role": "رد الفعل عند ارتفاع الحرارة"},
    ],
    "network_intelligence": [
        {"service": "حارس الاتصال الخارجي", "module": "modules/foundation/outbound_guard.py", "role": "بوابة موافقة الشبكة قبل أي probe"},
        {"service": "تشخيصات النظام", "module": "modules/core/luna_system_diagnostics.py", "role": "حالة الواجهات الحالية"},
    ],
    "data_science": [
        {"service": "محرك التوقعات", "module": "modules/core/luna_forecasting.py", "role": "التنبؤ الإحصائي الموجود"},
        {"service": "سجل مهام الخلفية", "module": "modules/core/veio_background_jobs.py", "role": "تشغيل التحليلات الثقيلة خارج المسار الرئيسي"},
    ],
    "workflow_builder": [
        {"service": "مخطط الأتمتة", "module": "modules/core/loky_automation_planner.py", "role": "تحقق صارم + dry-run قبل التنفيذ"},
        {"service": "سجل مهام الخلفية", "module": "modules/core/veio_background_jobs.py", "role": "تشغيل سير العمل كوظيفة قابلة للإلغاء"},
    ],
    "communication_manager": [
        {"service": "مركز الإشعارات", "module": "modules/core/loky_notification_center.py", "role": "توسيع القنوات فوقه بضوابط خصوصية"},
        {"service": "البوابة المركزية للصلاحيات", "module": "modules/core/luna_gate.py", "role": "موافقة صريحة على أي قناة خارجية"},
    ],
    "digital_second_brain": [
        {"service": "الذاكرة الدلالية", "module": "modules/core/loky_memory_plus.py", "role": "الطبقة الحالية للاسترجاع الهجين"},
        {"service": "فهرس الأرشيف", "module": "modules/core/loky_archive_index.py", "role": "بصمات ووسوم المواد المعرفية"},
    ],
    "observability": [
        {"service": "سجل الأخطاء", "module": "modules/core/loky_error_log.py", "role": "المصدر الموحد للأخطاء"},
        {"service": "سجل الأحداث الموحد", "module": "modules/core/veio_session_event_store.py", "role": "ربط الأحداث بزمن الجلسة"},
    ],
    "extension_marketplace": [
        {"service": "التواقيع الإضافية", "module": "modules/core/loky_plugin_signatures.py", "role": "التحقق من أصل الحزمة قبل التحميل"},
        {"service": "زمن تشغيل الإضافات", "module": "modules/core/loky_plugin_runtime.py", "role": "تشغيل محصور بالصلاحيات المعلنة"},
    ],
    "ai_model_intelligence": [
        {"service": "مُوجّه النماذج", "module": "modules/core/lok_model_router.py", "role": "failover الموجود الذي يُختبر بأخطاء حقيقية"},
        {"service": "مزودات LOKY", "module": "modules/core/loky_providers.py", "role": "تعريفات المزودات وحالاتها"},
    ],
    "ux_intelligence": [
        {"service": "مجموعة واجهة LOKY", "module": "lok_ui_kit.py", "role": "مكونات Frost UI القائمة للتعميم على الصفحات"},
        {"service": "رموز التصميم", "module": "luna_design/tokens.py", "role": "توحيد RTL والثيمات والأحجام"},
    ],
    "quality_assurance": [
        {"service": "مختبر الجودة", "module": "modules/core/loky_quality_lab.py", "role": "معايير الفشل والتراجعات"},
        {"service": "مسار CI", "module": ".github/workflows", "role": "تشغيل الاختبارات على Runner حقيقي"},
    ],
    "social_intelligence": [
        {"service": "سياق الحوار", "module": "modules/core/loky_dialogue_context.py", "role": "السياق الفعلي للمحادثة بدل النص المجرد"},
        {"service": "الذاكرة الدلالية", "module": "modules/core/loky_memory_plus.py", "role": "تاريخ العلاقات والمواقف"},
    ],
    "digital_archive": [
        {"service": "فهرس الأرشيف", "module": "modules/core/loky_archive_index.py", "role": "الأساس للوسوم والتصنيف والاحتفاظ"},
        {"service": "أدوات المستندات", "module": "modules/core/loky_document_tools.py", "role": "استخراج المحتوى للفهرسة"},
    ],
    "command_center": [
        {"service": "ToolRegistry", "module": "modules/core/veio_tool_registry.py", "role": "سجل الأدوات الموحد الذي تُربط به أوامر المجموعة الرابعة"},
        {"service": "البوابة المركزية للصلاحيات", "module": "modules/core/luna_gate.py", "role": "بوابة الموافقات قبل تنفيذ الأوامر"},
    ],
    "self_awareness_dashboard": [
        {"service": "سجل الأنظمة", "module": "modules/core/loky_system_registry.py", "role": "حالة التشغيل الحية للأنظمة الستين"},
        {"service": "سجل الأخطاء", "module": "modules/core/loky_error_log.py", "role": "آخر الأخطاء لعرضها في اللوحة"},
    ],
}

MISSING = {
    "software_engineer": [
        "مشغّل اختبارات معزول آليًا داخل Windows Sandbox (تشغيل حقيقي على Windows فقط).",
        "ربط دورة patch→build→test كاملة داخل بيئة واحدة موثقة.",
    ],
    "cognitive_core": [
        "ربط ThinkingEngine بمسار المحادثة الافتراضي (حاليًا للأوامر الصريحة فقط).",
        "توثيق تحقق الإجابات (grounding) في ردود المحادثة.",
    ],
    "agent_orchestrator": [
        "طوابير أولويات وإلغاء تعاوني للطلبات المدعومة.",
        "استمرار حالة المهام بعد التعطل (استرجاع من سجل الأحداث).",
    ],
    "files_data": [
        "إدارة دورة حياة الأرشيف والاحتفاظ فوق الفهرسة الحالية.",
        "فحص حدود المسارات عند الاستيراد من مصادر خارجية.",
    ],
    "security_governance": [
        "تخزين الأسرار عبر Windows Credential Manager/DPAPI (يحتاج جهاز Windows).",
        "سياسة ثقة حزم/إضافات كاملة (تواقيع + أصل الحزمة).",
    ],
    "internet_research": [
        "اختبار شبكة حقيقي على الجهاز (البيئة الحالية بلا شبكة).",
        "فصل صريح بين المصدر المفتوح فعليًا واستنتاج النموذج، وفهرسة النتائج.",
    ],
    "study_center": [
        "قراءة Word/PPT، حل مسائل خطوة بخطوة مع تحقق حسابي، خطط مذاكرة موسعة.",
    ],
    "media_studio": [
        "استوديو فيديو (تحليل مقاطع) وتحويل صيغ موسع مع رسائل نقص FFmpeg/LibreOffice.",
    ],
    "evolution_personalization": [
        "تعلم من تصحيحات المستخدم بحراسة كاملة (بلا تخزين أسرار).",
        "ربط الملف الشخصي بالذاكرة المشروعة بالمستخدم فقط.",
    ],
    "hardware_intelligence": [
        "اختبار قراءات المستشعرات والحرارة على أجهزة Windows فعلية (كثير من الأجهزة لا توفرها).",
    ],
    "network_intelligence": [
        "اختبار حالة الواجهات وسلوك TCP probe على Windows خلف موافقة الشبكة.",
    ],
    "data_science": [
        "رسوم/توزيعات ارتباطات ومقارنات مجموعات، وربط استيراد ملفات المستخدم بواجهة مرئية.",
    ],
    "workflow_builder": [
        "منشئ سير عمل مرئي فوق محرك الأتمتة مع معاينة الخطوات قبل التنفيذ.",
    ],
    "communication_manager": [
        "قنوات إشعارات نظام/صوت بضوابط خصوصية؛ قنوات الرسائل الخارجية بقرار مالك صريح.",
    ],
    "digital_second_brain": [
        "استرجاع هجين موحد (BM25 + متجهات) ومخطط معرفة لا يخترع علاقات غير مثبتة.",
    ],
    "observability": [
        "جمع زمن الإقلاع والصفحات واستعمال الموارد في سجل موحد وعرضه في لوحة VEIO.",
    ],
    "extension_marketplace": [
        "حراسة الإضافات قبل التحميل (صلاحيات + أصل الحزمة) ثم اكتشاف الإضافات محليًا.",
    ],
    "ai_model_intelligence": [
        "اختبار failover بأخطاء مزودات حقيقية (401/403/429/500) وعرض المزود والنموذج الفعليين.",
    ],
    "ux_intelligence": [
        "تعميم Frost UI على كل الصفحات واختبار RTL/الإنجليزية وأحجام الشاشات على Windows.",
    ],
    "quality_assurance": [
        "تشغيل CI على Runner حقيقي (محجوب حاليًا بفوترة الحساب) ثم baseline أمني ومعايير تراجع.",
    ],
    "social_intelligence": [
        "ربط تحليل المواقف بالسياق الفعلي للمحادثة بدل النص وحده.",
    ],
    "digital_archive": [
        "سجل عناصر أرشيف + وسوم وتصنيف + واجهة استرجاع + سياسة احتفاظ/حذف قابلة للتدقيق.",
    ],
    "command_center": [
        "ربط أوامر المجموعة الرابعة بسجل الأدوات الموحد وبوابة الموافقات.",
    ],
    "self_awareness_dashboard": [
        "ربط لوحة القدرات بحالة التشغيل الحية (وقت التشغيل، آخر أخطاء المراقبة).",
    ],
}

data = json.loads(AUDIT.read_text(encoding="utf-8"))
updated = 0
for s in data["systems"]:
    sid = s["id"]
    if s["implementation_state"] == "partial" and sid in MISSING:
        assert sid in LINKS, sid
        s["missing_components_ar"] = MISSING[sid]
        s["veio_service_links"] = LINKS[sid]
        updated += 1
    elif sid in MISSING:
        raise SystemExit(f"state mismatch for {sid}: enrichment targets partial systems only")

data["method_ar"] += " الأنظمة الجزئية موثقة بمكوناتها الناقصة (missing_components_ar) وروابطها بخدمات VEIO الحقيقية (veio_service_links)؛ الحقلان لا يرقّيان النظام ولا يغيّران حالته."

AUDIT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"enriched {updated} partial systems with missing components + VEIO links")
