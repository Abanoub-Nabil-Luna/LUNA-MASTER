successfully downloaded text file (SHA: 281467ebaa652c75d5c22436f3b2fab9512e6d4f)successfully downloaded text file (SHA: 29bfbb1653479129831e1958931da5157b724f01)# SOURCE REGISTER — Competitor Evolution Research

> مهمة: VEIO PROJECT PREPARATION — PHASE 8 (بحث تطور المنافسين)
> الحالة: UNIT TESTED (مراجعة بشرية للمصادر والأدلة) — ليست "OFFICIALY VERIFIED" لأن معظم المصادر ليست استرجاعًا حيًّا.

## 1. إفصاح منهجية إلزامي — حدود بيئة البحث الفعلية

هذه الوثيقة تسجّل بصدق كيفية جمع كل الأدلة في مجلد `docs/preparation/research/`.

### المصادر المستخدمة فعليًا:

| # | نوع المصدر | الاستخدام | الثقة |
|---|-----------|-----------|-------|
| S1 | معرفة نموذج الذكاء الاصطناعي (تدريب حتى منتصف 2025) | الخطوط الزمنية، قدرات المنتجات، إصدارات رئيسية | MEDIUM — قد تتأخر أو تحتوي أخطاء تفاصيل تواريخ |
| S2 | فحص المستودع المحلي `LUNA-MASTER` (الكود، الوثائق، workflow CI) | مقارنات معمارية، اشتقاق مبادئ التصميم | HIGH — أصل منقوص مباشرة |
| S3 | تقييم هندسي خاص (Vibe) | التصنيفات: Transferable / Opportunity / Needs investigation | قراءة تحليلية وليست حقيقة منتج — مُعلَّمة `INTERPRETATION` |

### المصادر غير المتاحة (لم تُستخدم):

- **لا متصفح ويب حيًّا**: لم يُمكن استرجاع صفحات إصدارات رسمية (release notes / changelogs) وقت كتابة هذه الوثائق.
- **لا استرجاع URLs للتحقق**: كل رابط مذكور في السجلات أدناه هو رابط *مرجعي نمطي معروف* (مسار مستقر مثل `openai.com/index/...` أو `docs.anthropic.com/...`) وليس نسخة مُسترجَعة ومتحقق من محتواها في لحظة الكتابة.
- **لا ملاحظات مجتمع حية** (Reddit / HN / X): مشاعر المستخدمين مُستخلصة من معرفة النموذج وتُعلَّم `COMMUNITY REPORTED — OPINION`.

### آثار هذه الحدود (إلزامي مراعاتها عند أي قرار):

1. **لا تاريخ إصدار دقيق بالمعد النهائي**: التواريخ مذكورة بحدود شهر/سنة فقط حيثما كانت الثقة كافية، مع علامة `DATE: MONTH-CONFIDENT` أو `DATE: APPROX`.
2. **لا يُعتبر أي بند "GENERALLY AVAILABLE" إلا إذا عُرف انتشارًا واسعًا في معرفة النموذج**؛ وإلا صُنّف `LIMITED PREVIEW / EXPERIMENTAL — VERIFY BEFORE BUILDING`.
3. أي ميزة منافس تُخطط للاعتماد عليها **يجب** أن يتحقق المالك/الفريق من وثائقها الرسمية الحية قبل بدء التنفيذ.
4. هذه الوثائق **قاعدة أدلة استراتيجية** وليست شروطًا تعاقدية لسلوك المنتجات الحالي.

## 2. سجل المصادر لكل منتج

لكل منتج: رابط نمطي للبوابة الرسمية (غير مُسترجَع حيًّا) + مستوى الثقة في مادة السجل.

| المنتج | البوابة الرسمية (نمطي، غير مسترجَع) | ثقة الخط الزمني | ثقة القدرات الحالية | ملاحظات |
|---|---|---|---|---|
| ChatGPT / Work Mode | https://openai.com/blog + https://help.openai.com | MEDIUM | MEDIUM | Work Mode معروف كمساحة مهام مع ملفات — تحقق قبل البناء |
| Claude / Cowork | https://www.anthropic.com/news + https://docs.anthropic.com | MEDIUM | MEDIUM | Cowork أحدث إصدار سطح مكتب — تواريخ APPROX |
| Gemini | https://blog.google/products/gemini | MEDIUM | MEDIUM | تحولات الهوية Bard→Gemini موثقة جيدًا |
| Microsoft Copilot | https://blogs.microsoft.com + https://learn.microsoft.com | MEDIUM | MEDIUM | تكامل Windows موثق رسميًا |
| Perplexity / Comet | https://www.perplexity.ai + https://blog.perplexity.ai | MEDIUM | LOW-MEDIUM | Comet أداة حديثة، انتشاره خارج الـpreview غير مؤكد |
| Manus | https://manus.im | MEDIUM-LOW | LOW-MEDIUM | منتج صاعد بسرعة؛ توثيق رسمي أقل |
| Genspark | https://www.genspark.ai | MEDIUM-LOW | LOW | مستندات عامة قليلة |
| Devin | https://devin.ai + https://cognition.ai/blog | MEDIUM | MEDIUM | عروض عامة أول 2024 موثقة |
| Cursor | https://cursor.com + https://cursor.com/changelog | HIGH (changelog مستقر معروف) | MEDIUM-HIGH | أكثر المنتجات إثباتًا في الممارسات |
| Codex | https://openai.com + https://developers.openai.com | MEDIUM | MEDIUM | تطور وكيل سطر أوامر→سحابي موثق جزئيًا |
| Notion AI | https://www.notion.so/releases | MEDIUM | MEDIUM | تطور تدريجي مزمن |
| Figma AI | https://www.figma.com/blog | MEDIUM | MEDIUM | Figma Make أحدث خطوة |
| ElevenLabs | https://elevenlabs.io/blog + https://elevenlabs.io/docs | MEDIUM-HIGH | MEDIUM-HIGH | API مستقر وموثق جيدًا |
| OpenAI Realtime / Voice | https://platform.openai.com/docs/guides/realtime | MEDIUM | MEDIUM | API Realtime موثق تقنيًا |

## 3. علامات الثقة المستخدمة في السجلات

| العلامة | المعنى |
|---|---|
| `OFFICIAL — MONTH-CONFIDENT` | إعلان رسمي معروف، تاريخ الشهر موثوق من معرفة النموذج |
| `OFFICIAL — APPROX` | إعلان رسمي معروف، التاريخ تقريبي (±شهر أو أكثر) |
| `LIMITED PREVIEW / EXPERIMENTAL — VERIFY` | ميزة معروفة كعرض محدود؛ **تحقق من التوفر الحالي قبل أي قرار** |
| `COMMUNITY REPORTED — OPINION` | انطباع مجتمعي، ليس حقيقة تقنية |
| `INTERPRETATION` | قراءة هندسية خاصة بمشروع LUNA، ليست وصفًا للمنتج |
| `TRANSFERABLE` | مبدأ تصميم قابل للنقل إلى VEIO |
| `NEEDS INVESTIGATION` | يحتاج بحثًا تقنيًا إضافيًا قبل التصنيف |
| `INSUFFICIENT EVIDENCE` | الأدلة غير كافية لاستخلاص استنتاج |

## 4. إجراءات التحقق المطلوبة قبل استخدام البحث

قبل اعتماد أي بند من سجلات البحث في خارطة منتج VEIO الفعلية (مرحلة لاحقة منفصلة):

1. فتح البوابة الرسمية للمنتج والتأكد من حالة الميزة (GA / Preview / Deprecated).
2. قراءة changelog/docs الحي ومطابقة التاريخ المسجل.
3. تسجيل تعديل التاريخ أو الحالة في هذا السجل مع بيان التغير.
4. عدم اعتماد أي ميزة `EXPERIMENTAL` كأساس تصميم بدون بديل fallback.

## 5. ملكية وقيود

- لا كود أو assets أو prompts خاصة بالمنافسين نُسخت في هذه الوثائق.
- كل الملاحظات معمارية مُستخلصة من سلوك منتج مُعلن، لا من فحص داخلي.
- هذه الوثائق جزء من مرحلة التحضير فقط ولا تُشكل خارطة منتج VEIO (وفق PART 8 من نص المهمة).


## 6. جرد تراخيص مرشحي التبني (فحص مباشر من GitHub API — 2026-12-08)

تم التحقق من التراخيص والنجوم وآخر دفع مباشرة عبر GitHub API (وليس من مقالات):

| المشروع | الترخيص (spdx) | النجوم | آخر دفع | القرار |
|---|---|---:|---|---|
| browser-use/browser-use | MIT | 122,927 | 2026-12-07 | تبنٍّ — محرك وكيل متصفح |
| microsoft/UFO | MIT | 10,270 | 2026-10-30 | مرجع معماري — Windows UIA |
| mem0ai/mem0 | Apache-2.0 | 70,148 | 2026-12-04 | مدموج فعلًا (LOKY_MEMORY_BACKEND=mem0) |
| getzep/graphiti | Apache-2.0 | 33,391 | 2026-12-08 | مدموج فعلًا (LOKY_MEMORY_BACKEND=graphiti — فحص ترخيص حي 2026-12-08) |
| pipecat-ai/pipecat | BSD-2-Clause | 17,640 | 2026-12-07 | موجود في requirements اختياري |
| livekit/agents | Apache-2.0 | 15,499 | 2026-12-07 | موجود في requirements اختياري |
| pydantic/pydantic-ai | MIT | 21,568 | 2026-12-07 | لا تبنٍّ الآن — البوابة المركزية أهم |
| langchain-ai/langgraph | MIT | 45,937 | 2026-12-07 | نمط checkpoints مُستعار فعلًا |
| confident-ai/deepeval | Apache-2.0 | 19,965 | 2026-12-08 | مدموج فعليًا (جسر تقييم اختياري LOKY_DEEPEVAL=1 جنب promptfoo — فحص ترخيص حي 2026-12-08) |
| BerriAI/litellm | MIT للنواة (ملف LICENSE الرسمي) / مجلد enterprise برخصة BerriAI التجارية | 64,745 | 2026-12-08 | مدموج فعليًا كآخر احتياط (LOKY_PROVIDER_BACKEND=litellm — مراجعة ترخيص حي 2026-12-08؛ enterprise مستبعد صراحة) |
| microsoft/OmniParser | CC-BY-4.0 (كود) / MIT (أوزان v2) | 25,669 | 2026-11-25 | مرجع — تبنٍّ اختياري لاحقًا |

قاعدة الاعتماد: MIT/Apache/BSD مسموح؛ AGPL مرجع قراءة فقط؛ GPLv3 مرفوض.
