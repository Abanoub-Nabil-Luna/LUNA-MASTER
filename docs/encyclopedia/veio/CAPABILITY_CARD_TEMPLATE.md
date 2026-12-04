# Canonical Capability Card Template

> القالب الإلزامي لبطاقة قدرة VEIO · الإصدار 1.0-draft · 2026-12-04
>
> **التزام إلزامي:** كل قدرة في السجل تتبع هذا القالب بأقسامه الـ11. الحقول الآلية في `VEIO_CAPABILITY_REGISTRY.json` (القالب الآلي في `VEIO_CAPABILITY_REGISTRY_SCHEMA.json`). أقسام "مطلوبة" لا تُترك فارغة — المجهول يُكتب صراحة: `unknown` أو `unverified` مع سبب.

---

## القالب

```markdown
### [ID] — [الاسم العربي] / [English Name]

#### 1. Identity (الهوية)
- **ID:** VEIO-CAP-[DOMAIN]-[NNN]  ← ثابت بعد النشر، لا يتغير أبدًا
- **Domain:** [A–N] · **Subdomain:** [اختياري]
- **Parent:** [VEIO-CAP-X-NNN أو none] · **Related:** [قائمة IDs]
- **Legacy IDs:** [LOKY-NNN / capability keys — من الكتالوجات الفعلية فقط]
- **Name AR:** … · **Name EN:** …

#### 2. Purpose (الغرض)
- **التعريف الموجز:** جملة واحدة تحدد ما تفعله القدرة.
- **مشكلة المستخدم:** ما الذي لم يكن ممكنًا/سهلًا قبلها؟
- **لماذا تهم:** القيمة الحقيقية، لا التسويق.
- **الفائدة المتوقعة للمستخدم:** ملموسة وقابلة للوصف.
- **سيناريوهات ممثلة:** 1–3 سيناريوهات من حياة المستخدم.
- **ما لا تفعله:** حدود صريحة تمنع تضخم القدرة.

#### 3. Functional behavior (السلوك الوظيفي)
- **Triggers (الشروط المُحفِّزة):** متى تبدأ القدرة؟
- **Inputs (المدخلات):** أنواعها ومصادرها.
- **Processing (المعالجة):** ماذا يحدث داخليًا على مستوى عالٍ.
- **Outputs (المخرجات):** ما الذي يراه/يحصل عليه المستخدم.
- **Interaction (التفاعل المرئي):** كيف يكتشفها المستخدم ويتحكم بها (UX behavior).
- **Success (سلوك النجاح).**
- **Failure (سلوك الفشل):** ماذا يظهر للمستخدم عند التعذر.
- **Cancellation (سلوك الإلغاء):** كيف يوقفها المستخدم في منتصفها.
- **Recovery (الاسترجاع):** ماذا يحدث بعد فشل/انقطاع — هل تُستأنف أم تُفشل بأمان؟
- **Controls (التحكم والإعدادات):** ما الذي يستطيع المستخدم ضبطه/تعطيله؟

#### 4. Dependencies (التبعيات)
- **Required capabilities:** IDs إلزامية (إن غابت انكسرت القدرة).
- **Optional capabilities:** تحسّن النتيجة دون أن تكون شرطًا.
- **Core systems:** أنظمة LUNA الأساسية المعنية.
- **External integrations:** مزوّدون/خدمات (بدون اختيار نهائي).
- **Models & APIs:** نماذج مناسبة (خيارات، لا قرارات).
- **Required permissions:** نطاقات الأذونات المطلوبة.
- **Data sources / Hardware & OS requirements.**

#### 5. Existing implementation in LUNA (التنفيذ الحالي)
- **Relevant files/functions (verified):** مسارات فعلية تم فحصها.
- **Existing tests:** أين تُغطى بالاختبار.
- **Runtime/UI connection:** هل هي متصلة بمسار تشغيل فعلي.
- **Reusable / Partially implemented / Absent / Untested:** تصنيف صريح.
- ⚠️ وجود ملف أو كلاس **ليس** دليل تنفيذ؛ الإثبات = كود + اختبار + مسار تشغيل.

#### 6. Technical options (الخيارات التقنية)
- **Cloud option(s):** ما هو ممكن، بمزاياه وتكلفته وقيوده.
- **Local option(s):** على الجهاز — نضج ومتطلبات عتاد.
- **Hybrid option(s):** تركيبات محلي/سحابي مع نقاط القرار.
- **Open-source alternatives.**
- **Windows-specific methods.**
- **Trade-offs:** زمن استجابة، تكلفة، خصوصية، صيانة، خطر حبس المزوّد.
- ⚠️ لا اختيار مزوّد نهائي هنا — هذا قرار مالك لاحق.

#### 7. Security & privacy (الأمن والخصوصية)
- **Data classification:** نوع البيانات المعالجة وحساسيتها.
- **Sensitive inputs.**
- **Permission scopes + Approval requirements:** متى يلزم تأكيد المستخدم؟
- **Local vs cloud processing:** ماذا يغادر الجهاز ومتى (إفصاح صريح).
- **Secrets/credentials exposure risk.**
- **Prompt-injection risk + execution boundaries.**
- **Audit requirements:** ما الذي يُسجَّل وأين.
- **Emergency stop / Revocation / Expiration:** سلوكها في هذه القدرة تحديدًا.
- **Retention & deletion:** ما يُحفظ ولإلى متى وكيف يُحذف.

#### 8. Quality & evaluation (الجودة والتقييم)
- **Expected quality.**
- **Measurable criteria:** مؤشرات قابلة للقياس (دقة/زمن/تكلفة/نجاح).
- **Test scenarios + failure cases.**
- **Reliability / Latency / Cost considerations.**
- **Draft acceptance criteria:** معايير قبول مسودة على مستوى القدرة.
  - ⚠️ هذه ليست متطلبات PRD معتمدة من المالك — تُراجع وتُعتمد في مرحلة PRD.

#### 9. Priority & maturity (الأولوية والنضج)
- تقييم 1–5 لكل بُعد من rubric `VEIO_CAPABILITY_PRIORITY_MATRIX.md`:
  user_value · strategic_value · feasibility · complexity · cost · security_risk · dependency_criticality · tech_maturity · research_confidence
- **Recommended priority:** P0/P1/P2/P3/HOLD مع مبرر مختصر.

#### 10. Status (أبعاد الحالة الأربعة — إلزامية ومنفصلة)
- **Evidence status:** VERIFIED_PRODUCTION / OFFICIAL_PREVIEW / RESEARCH_ONLY / COMMUNITY_REPORTED / PARTIALLY_SUPPORTED / INSUFFICIENT_EVIDENCE / NEEDS_INVESTIGATION
- **LUNA implementation status:** VERIFIED_IMPLEMENTED / IMPLEMENTED_NEEDS_DEVICE_TEST / PARTIALLY_IMPLEMENTED / SPECIFICATION_ONLY / NOT_IMPLEMENTED / NOT_AUDITED / LEGACY_OR_DEPRECATED
- **VEIO product decision status:** RESEARCH_CANDIDATE / RECOMMENDED_FOR_OWNER_REVIEW / DEFERRED / NOT_RECOMMENDED  ← (OWNER_APPROVED وREJECTED_BY_OWNER للمالك فقط)
- **Priority tier:** P0 / P1 / P2 / P3 / HOLD

#### 11. Evidence (الأدلة)
- **Phase 2 source-register IDs:** S01–S56 حيث ينطبق.
- **Direct URLs** + تاريخ النشر/الإعلان + تاريخ الملاحظة (2026-12-04).
- **Code/test references:** ملفات وسطور فعلية.
- **Confidence:** high / medium / low.
- **Open uncertainties:** ما لم يُحسم — صراحة.
```

---

## قواعد الملء (Filling rules)

1. **لا قيم مخترعة:** كل رقم/سعر/معيار أداء يحتاج مصدرًا في القسم 11 أو `unknown`.
2. **لا ادعاء تنفيذ بدون دليل:** القسم 5 يذكر ملفات فحصها فريق العمل فعلًا؛ ما لم يُفحص = `NOT_AUDITED`.
3. **لا OWNER_APPROVED:** القرار للمالك؛ التوصيات في القسم 9 لا تتحول لمتطلبات معتمدة تلقائيًا.
4. **المجهول صريح:** الحقول غير المحسومة تُكتب `unknown`/`unverified` مع سبب — لا حشوة ولا تخمين.
5. **اتساق الأسماء:** الاسم العربي والإنجليزي متطابقان حرفيًا بين JSON وMarkdown (تُتحقق آليًا).
6. **التكامل داخل السجل:** كل `dependencies` و`parent` و`related` يشير لمعرّفات موجودة فعلًا (تُتحقق آليًا — لا مراجع معلقة).
7. **legacy_ids حقيقية:** من `LOKY_ARCHITECTURE_MANIFEST_AR.json` / `CAPABILITY_STATUS_AR.json` / كتالوجات أخرى فعلًا — لا معرّفات مُختلقة.
