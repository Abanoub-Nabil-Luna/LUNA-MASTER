"""LOKY V5 system catalog and truthful implementation-state registry.

Catalog membership is not evidence of implementation. Runtime status changes only
when an integration is explicitly registered by application code and verified.
"""
from __future__ import annotations

from typing import Any


SYSTEMS: tuple[dict[str, Any], ...] = (
    {'id': 'software_engineer', 'number': 1, 'name': 'Software Engineer', 'name_ar': 'هندسة البرمجيات', 'category': 'أساسي', 'description': 'برمجة المشاريع ومراجعة الكود والاختبارات وإدارة الاعتماديات.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'cognitive_core', 'number': 2, 'name': 'Cognitive Core', 'name_ar': 'العقل والتفكير', 'category': 'أساسي', 'description': 'الاستدلال والتخطيط والنقد الذاتي واتخاذ القرار.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'agent_orchestrator', 'number': 3, 'name': 'Autonomous Agents', 'name_ar': 'الوكلاء المستقلون', 'category': 'أساسي', 'description': 'تنسيق الوكلاء والمهام ومراجعة النتائج.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'computer_control', 'number': 4, 'name': 'Computer Control', 'name_ar': 'التحكم بالكمبيوتر', 'category': 'أساسي', 'description': 'التفاعل المصرح به مع النوافذ والتطبيقات وأدوات سطح المكتب.', 'implementation_state': 'implemented_needs_device_test', 'runtime_connected': False, 'verified': False},
    {'id': 'files_data', 'number': 5, 'name': 'Files & Data', 'name_ar': 'الملفات والبيانات', 'category': 'أساسي', 'description': 'قراءة الملفات وتنظيمها واستخراج البيانات ومعالجتها.', 'implementation_state': 'partial', 'runtime_connected': True, 'verified': False},
    {'id': 'security_governance', 'number': 6, 'name': 'Security Governance', 'name_ar': 'الأمان', 'category': 'أساسي', 'description': 'حماية البيانات والصلاحيات والموافقات وسجلات التدقيق.', 'implementation_state': 'partial', 'runtime_connected': True, 'verified': False},
    {'id': 'internet_research', 'number': 7, 'name': 'Internet & Research', 'name_ar': 'الإنترنت والبحث', 'category': 'أساسي', 'description': 'البحث وجمع المصادر والتحقق من المعلومات.', 'implementation_state': 'partial', 'runtime_connected': True, 'verified': False},
    {'id': 'study_center', 'number': 8, 'name': 'Study Center', 'name_ar': 'الدراسة', 'category': 'أساسي', 'description': 'تحليل المواد التعليمية والتلخيص والاختبارات والتعلم.', 'implementation_state': 'implemented_needs_device_test', 'runtime_connected': False, 'verified': False},
    {'id': 'media_studio', 'number': 9, 'name': 'Media Studio', 'name_ar': 'الوسائط', 'category': 'أساسي', 'description': 'التعامل مع الصور والصوت والفيديو والعروض.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'evolution_personalization', 'number': 10, 'name': 'Evolution & Personalization', 'name_ar': 'التطور والتخصيص', 'category': 'أساسي', 'description': 'التكيف والتخصيص والتعلم من التصحيحات بإشراف المستخدم.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'windows_manager', 'number': 11, 'name': 'Windows System Manager', 'name_ar': 'إدارة ويندوز', 'category': 'توسعة سابقة', 'description': 'إدارة إعدادات النظام والعمليات والخدمات المسموح بها.', 'implementation_state': 'implemented_needs_device_test', 'runtime_connected': False, 'verified': False},
    {'id': 'hardware_intelligence', 'number': 12, 'name': 'Hardware Intelligence Engine', 'name_ar': 'ذكاء العتاد', 'category': 'توسعة سابقة', 'description': 'فهم مواصفات الجهاز ومراقبة الموارد والتوافق.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'network_intelligence', 'number': 13, 'name': 'Network Intelligence System', 'name_ar': 'ذكاء الشبكات', 'category': 'توسعة سابقة', 'description': 'تحليل حالة الشبكة والاتصال وتشخيص المشكلات.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'software_lifecycle', 'number': 14, 'name': 'Software Lifecycle Manager', 'name_ar': 'إدارة دورة حياة البرمجيات', 'category': 'توسعة سابقة', 'description': 'إدارة التثبيت والتحديث والإزالة والتوافق.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': '3d_creation', 'number': 15, 'name': '3D Creation Engine', 'name_ar': 'إنشاء ثلاثي الأبعاد', 'category': 'توسعة سابقة', 'description': 'تنظيم إنشاء الأصول والمشاهد ثلاثية الأبعاد.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'data_science', 'number': 16, 'name': 'Data Science Engine', 'name_ar': 'علوم البيانات', 'category': 'توسعة سابقة', 'description': 'تحليل البيانات والإحصاء والتصورات.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'scientific_research', 'number': 17, 'name': 'Scientific Research Engine', 'name_ar': 'البحث العلمي', 'category': 'توسعة سابقة', 'description': 'تحليل الأوراق العلمية والفرضيات والأدلة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'workflow_builder', 'number': 18, 'name': 'Visual Workflow Builder', 'name_ar': 'منشئ سير العمل المرئي', 'category': 'توسعة سابقة', 'description': 'بناء تدفقات عمل مرئية قابلة للمراجعة.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'project_management', 'number': 19, 'name': 'Project Management Engine', 'name_ar': 'إدارة المشاريع', 'category': 'توسعة سابقة', 'description': 'المهام والمراحل والاعتماديات ومتابعة التقدم.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'finance_management', 'number': 20, 'name': 'Finance Management Engine', 'name_ar': 'الإدارة المالية', 'category': 'توسعة سابقة', 'description': 'تنظيم الميزانيات والمصروفات والتقارير المالية.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'communication_manager', 'number': 21, 'name': 'Communication Manager', 'name_ar': 'إدارة التواصل', 'category': 'توسعة سابقة', 'description': 'تنظيم قنوات التواصل والرسائل والإشعارات.', 'implementation_state': 'partial', 'runtime_connected': True, 'verified': False},
    {'id': 'digital_second_brain', 'number': 22, 'name': 'Digital Second Brain', 'name_ar': 'العقل الرقمي الثاني', 'category': 'توسعة سابقة', 'description': 'ربط الملاحظات والمعرفة واسترجاعها.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'digital_simulation', 'number': 23, 'name': 'Digital Simulation Engine', 'name_ar': 'المحاكاة الرقمية', 'category': 'توسعة سابقة', 'description': 'محاكاة السيناريوهات والنتائج الافتراضية.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'observability', 'number': 24, 'name': 'System Observability Engine', 'name_ar': 'مراقبة الأنظمة', 'category': 'توسعة سابقة', 'description': 'السجلات والمقاييس والتتبع واكتشاف الأعطال.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'extension_marketplace', 'number': 25, 'name': 'Extension Marketplace', 'name_ar': 'متجر الإضافات', 'category': 'توسعة سابقة', 'description': 'اكتشاف الإضافات والتحقق من توافقها وإدارتها.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'ai_model_intelligence', 'number': 26, 'name': 'AI Model Intelligence', 'name_ar': 'ذكاء النماذج', 'category': 'توسعة سابقة', 'description': 'اختيار النماذج وتوجيه الطلبات ومقارنة الأداء والتكلفة.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'computer_vision', 'number': 27, 'name': 'Computer Vision Engine', 'name_ar': 'الرؤية الحاسوبية', 'category': 'توسعة سابقة', 'description': 'فهم الصور والمشاهد والمستندات بصريًا.', 'implementation_state': 'needs_setup', 'runtime_connected': False, 'verified': False},
    {'id': 'local_ai_infrastructure', 'number': 28, 'name': 'Local AI Infrastructure', 'name_ar': 'بنية الذكاء المحلي', 'category': 'توسعة سابقة', 'description': 'إدارة النماذج المحلية والموارد والتشغيل دون اتصال.', 'implementation_state': 'needs_setup', 'runtime_connected': False, 'verified': False},
    {'id': 'ux_intelligence', 'number': 29, 'name': 'User Experience Intelligence', 'name_ar': 'ذكاء تجربة المستخدم', 'category': 'توسعة سابقة', 'description': 'تحسين الواجهة وسهولة الاستخدام وإمكانية الوصول.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'quality_assurance', 'number': 30, 'name': 'Quality Assurance Engine', 'name_ar': 'ضمان الجودة', 'category': 'توسعة سابقة', 'description': 'اختبارات الانحدار والتوافق والجودة ومراجعة الإصدارات.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'life_os', 'number': 31, 'name': 'Life OS', 'name_ar': 'نظام إدارة الحياة', 'category': 'أنظمة جديدة', 'description': 'تنظيم الأهداف والروتين والمهام الشخصية.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'social_intelligence', 'number': 32, 'name': 'Social Intelligence', 'name_ar': 'الذكاء الاجتماعي', 'category': 'أنظمة جديدة', 'description': 'فهم المواقف الاجتماعية وسياق المحادثات.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'creative_intelligence', 'number': 33, 'name': 'Creative Intelligence', 'name_ar': 'الذكاء الإبداعي', 'category': 'أنظمة جديدة', 'description': 'توليد الأفكار وتطوير المفاهيم والمحتوى.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'business_intelligence', 'number': 34, 'name': 'Business Intelligence', 'name_ar': 'ذكاء الأعمال', 'category': 'أنظمة جديدة', 'description': 'تحليل السوق والمشاريع ومؤشرات الأداء.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'digital_security_center', 'number': 35, 'name': 'Digital Security Center', 'name_ar': 'مركز الأمن الرقمي', 'category': 'أنظمة جديدة', 'description': 'مراجعة الخصوصية والحسابات والمخاطر الرقمية.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'smart_home', 'number': 36, 'name': 'Smart Home System', 'name_ar': 'المنزل الذكي', 'category': 'أنظمة جديدة', 'description': 'إدارة أجهزة المنزل المتوافقة بإذن المستخدم.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'knowledge_universe', 'number': 37, 'name': 'Knowledge Universe', 'name_ar': 'كون المعرفة', 'category': 'أنظمة جديدة', 'description': 'بناء معرفة مترابطة قابلة للبحث والاسترجاع.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'time_intelligence', 'number': 38, 'name': 'Time Intelligence', 'name_ar': 'ذكاء الوقت', 'category': 'أنظمة جديدة', 'description': 'تحليل الوقت وتوزيع الأولويات.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'decision_simulator', 'number': 39, 'name': 'Decision Simulator', 'name_ar': 'محاكي القرارات', 'category': 'أنظمة جديدة', 'description': 'مقارنة سيناريوهات القرارات ونتائجها المحتملة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'digital_communication_hub', 'number': 40, 'name': 'Digital Communication Hub', 'name_ar': 'مركز التواصل الرقمي', 'category': 'أنظمة جديدة', 'description': 'تجميع قنوات التواصل مع ضوابط الخصوصية.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'language_intelligence', 'number': 41, 'name': 'Language Intelligence', 'name_ar': 'ذكاء اللغات', 'category': 'أنظمة جديدة', 'description': 'الترجمة والتدريب اللغوي وفهم اللغات المختلطة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'scientific_discovery', 'number': 42, 'name': 'Scientific Discovery', 'name_ar': 'الاكتشاف العلمي', 'category': 'أنظمة جديدة', 'description': 'استكشاف المعرفة العلمية وصياغة أسئلة بحثية.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'world_monitor', 'number': 43, 'name': 'World Monitor', 'name_ar': 'مراقب العالم', 'category': 'أنظمة جديدة', 'description': 'متابعة الأحداث والتغيرات من مصادر موثوقة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'personal_coach', 'number': 44, 'name': 'Personal Coach', 'name_ar': 'المدرب الشخصي', 'category': 'أنظمة جديدة', 'description': 'متابعة الأهداف والتدريب على المهارات.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'digital_identity', 'number': 45, 'name': 'Digital Identity Manager', 'name_ar': 'إدارة الهوية الرقمية', 'category': 'أنظمة جديدة', 'description': 'تنظيم بيانات الهوية الرقمية دون تخزين كلمات المرور.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'accessibility_assistant', 'number': 46, 'name': 'Accessibility Assistant', 'name_ar': 'مساعد إمكانية الوصول', 'category': 'أنظمة جديدة', 'description': 'تسهيل استخدام النظام بوسائل إدخال وإخراج بديلة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'smart_environment', 'number': 47, 'name': 'Smart Environment', 'name_ar': 'البيئة الذكية', 'category': 'أنظمة جديدة', 'description': 'فهم بيانات الحساسات والبيئة المتصلة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'knowledge_teaching', 'number': 48, 'name': 'Knowledge Teaching Engine', 'name_ar': 'محرك تعليم المعرفة', 'category': 'أنظمة جديدة', 'description': 'شرح المعرفة وفق مستوى المتعلم وتقدمه.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'digital_archive', 'number': 49, 'name': 'Digital Archive', 'name_ar': 'الأرشيف الرقمي', 'category': 'أنظمة جديدة', 'description': 'أرشفة المشاريع والوثائق مع فهرسة واسترجاع.', 'implementation_state': 'partial', 'runtime_connected': True, 'verified': False},
    {'id': 'future_prediction', 'number': 50, 'name': 'Future Prediction Engine', 'name_ar': 'محرك التوقعات', 'category': 'أنظمة جديدة', 'description': 'تحليل الاتجاهات وتقديم توقعات احتمالية موضحة الحدود.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'reality_engine', 'number': 51, 'name': 'LOKY Reality Engine', 'name_ar': 'محرك فهم الواقع', 'category': 'أنظمة متقدمة', 'description': 'دمج المدخلات المرئية والبيانات لفهم السياق.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'command_center', 'number': 52, 'name': 'LUNA Command Center', 'name_ar': 'مركز قيادة LUNA', 'category': 'أنظمة متقدمة', 'description': 'لوحة موحدة لحالة الأنظمة والمهام والصلاحيات.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
    {'id': 'autonomous_lab', 'number': 53, 'name': 'LUNA Autonomous Lab', 'name_ar': 'مختبر LUNA المستقل', 'category': 'أنظمة متقدمة', 'description': 'اختبار الوظائف في بيئة معزولة قبل اعتمادها.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'digital_world', 'number': 54, 'name': 'LOKY Digital World', 'name_ar': 'العالم الرقمي', 'category': 'أنظمة متقدمة', 'description': 'إنشاء مساحات رقمية للمشاريع والمحاكاة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'knowledge_fusion', 'number': 55, 'name': 'LOKY Knowledge Fusion', 'name_ar': 'دمج المعرفة', 'category': 'أنظمة متقدمة', 'description': 'دمج المعلومات مع تتبع المصدر والتعارضات.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'personalization_core', 'number': 56, 'name': 'LOKY Personalization Core', 'name_ar': 'نواة التخصيص', 'category': 'أنظمة متقدمة', 'description': 'تخصيص التجربة بناءً على تفضيلات صريحة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'crisis_manager', 'number': 57, 'name': 'LOKY Crisis Manager', 'name_ar': 'مدير الأزمات', 'category': 'أنظمة متقدمة', 'description': 'تنسيق الاستجابة للأعطال والحوادث التقنية.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'collaboration_engine', 'number': 58, 'name': 'LOKY Collaboration Engine', 'name_ar': 'محرك التعاون', 'category': 'أنظمة متقدمة', 'description': 'التعاون بين المستخدمين والأجهزة بصلاحيات محددة.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'innovation_engine', 'number': 59, 'name': 'LOKY Innovation Engine', 'name_ar': 'محرك الابتكار', 'category': 'أنظمة متقدمة', 'description': 'اقتراح تطويرات وتجارب قابلة للتقييم.', 'implementation_state': 'specification_only', 'runtime_connected': False, 'verified': False},
    {'id': 'self_awareness_dashboard', 'number': 60, 'name': 'LOKY Self-Awareness Dashboard', 'name_ar': 'لوحة الوعي الذاتي', 'category': 'أنظمة متقدمة', 'description': 'عرض حالة القدرات والقيود والأخطاء والاختبارات.', 'implementation_state': 'partial', 'runtime_connected': False, 'verified': False},
)

_BY_ID = {item["id"]: item for item in SYSTEMS}
_BY_NAME = {str(item[k]).casefold(): item for item in SYSTEMS for k in ("name", "name_ar", "id")}


def list_systems(category: str | None = None) -> list[dict[str, Any]]:
    """Return catalog entries; optional category filter is case-insensitive."""
    rows = SYSTEMS if category is None else tuple(x for x in SYSTEMS if x["category"].casefold() == category.casefold())
    return [dict(x) for x in rows]


def get_system(query: str) -> dict[str, Any] | None:
    """Find a system by stable id, English name, or Arabic name."""
    key = str(query or "").strip().casefold()
    if not key:
        return None
    if key in _BY_NAME:
        return dict(_BY_NAME[key])
    matches = [x for x in SYSTEMS if key in x["name"].casefold() or key in x["name_ar"].casefold() or key in x["id"].casefold()]
    return dict(matches[0]) if len(matches) == 1 else None


def summary() -> dict[str, int]:
    categories = {x["category"] for x in SYSTEMS}
    return {"total": len(SYSTEMS), "categories": len(categories),
            "specification_only": sum(x["implementation_state"] == "specification_only" for x in SYSTEMS),
            "runtime_connected": sum(bool(x["runtime_connected"]) for x in SYSTEMS),
            "verified": sum(bool(x["verified"]) for x in SYSTEMS)}


STATE_LABELS_AR = {
    'specification_only': 'مواصفة مسجلة فقط؛ لم يتم توصيل تنفيذ تشغيلي موثق أو اختباره بعد.',
    'partial': 'تنفيذ جزئي موثق بالأدلة؛ لم يكتمل وصف النظام كاملًا ولم يُختبر تشغيليًا بالكامل.',
    'implemented_needs_device_test': 'التنفيذ موجود بالأدلة؛ يلزم اختباره على جهاز Windows حقيقي قبل الاعتماد.',
    'needs_setup': 'التنفيذ موجود؛ يتطلب مفتاحًا أو مكتبة أو عتادًا خارجيًا قبل التشغيل.',
    'verified_complete': 'تنفيذ واختبار موثقان بالأدلة.',
    'blocked': 'يوجد مانع حقيقي موضح في ملف التدقيق.',
    'deprecated': 'أُوقفت بقرار موثق مع بديل متوافق.',
}


def status_text(query: str | None = None) -> str:
    if query:
        item = get_system(query)
        if not item:
            return f"لم أتعرف على نظام باسم: {query}. استخدم أمر: أنظمة LOKY"
        state = item['implementation_state']
        label = STATE_LABELS_AR.get(state, state)
        return (f"{item['name']} — {item['name_ar']}\n"
                f"التصنيف: {item['category']}\nالوصف: {item['description']}\n"
                f"الحالة: {label}")
    s = summary()
    groups = {}
    for item in SYSTEMS:
        groups[item["category"]] = groups.get(item["category"], 0) + 1
    group_text = "\n".join(f"• {name}: {count}" for name, count in groups.items())
    return (f"كتالوج LOKY V5 يحتوي {s['total']} نظامًا ضمن {s['categories']} تصنيفات.\n"
            f"{group_text}\n\n"
            f"المواصفات المسجلة: {s['specification_only']} | المتصلة تشغيليًا: {s['runtime_connected']} | المتحققة: {s['verified']}\n"
            "تنبيه: تسجيل النظام في الكتالوج لا يعني أن وظائفه نُفذت أو اختُبرت.")


# ---------------------------------------------------------------------------
# الحالة الحية (النظام 60 — لوحة الوعي الذاتي): تسجيل صريح بلا افتراضات.
# الكتالوج أعلاه ثابت بالأدلة؛ الحالة الحية تُسجَّل فقط عبر register_runtime
# من كود التطبيق، ولا يُحسب "متصلًا" أي نظام لم يُسجَّل صراحة.
# ---------------------------------------------------------------------------
RUNTIME_STATE: dict[str, dict[str, Any]] = {}


def register_runtime(system_id: str, *, connected: bool, since: Any = None) -> None:
    """سجّل حالة تشغيل حية لنظام معروف فقط؛ الكتالوج الثابت لا يتغير."""
    if system_id not in _BY_ID:
        raise KeyError(system_id)
    RUNTIME_STATE[system_id] = {
        "runtime_connected": bool(connected),
        "since": since if connected else None,
    }


def clear_runtime(system_id: str | None = None) -> None:
    """امسح حالة نظام واحد أو كل الحالات الحية (اختبارات/إعادة إقلاع)."""
    if system_id is None:
        RUNTIME_STATE.clear()
    else:
        RUNTIME_STATE.pop(system_id, None)


def live_runtime_count() -> int:
    return sum(1 for row in RUNTIME_STATE.values() if row["runtime_connected"])


def live_runtime_rows() -> list[dict[str, Any]]:
    """صفوف الأنظمة مع الحالة الحية المسجلة (من لم يُسجَّل فغير متصل)."""
    rows = []
    for item in SYSTEMS:
        state = RUNTIME_STATE.get(item["id"], {})
        rows.append({**item,
                     "live_connected": bool(state.get("runtime_connected")),
                     "live_since": state.get("since")})
    return rows
