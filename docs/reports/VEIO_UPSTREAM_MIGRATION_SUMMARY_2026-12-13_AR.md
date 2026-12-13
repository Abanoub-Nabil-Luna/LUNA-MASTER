# تقرير تجميعي لنقل وتحسين أنظمة VEIO — 13 ديسمبر 2026

**المستودع:** `Abanoub-Nabil-Luna/LUNA-MASTER`  
**الفرع:** `main`  
**قاعدة العمل:** نقل انتقائي موثق، وتحسين الأنظمة الموجودة بدل إنشاء نسخ runtime متكررة.

## 1. ملخص الملفات المرجعية المنقولة

أضيفت **46 ملفًا مرجعيًا tracked** في خمس حزم جديدة. كل حزمة تحتفظ بترخيصها، ومصدرها المثبت، وملف manifest لبصمات Git، وملاحظات تحدد حدود استخدامها.

| الحزمة | الملفات tracked | المصدر | الترخيص | حالة التشغيل |
|---|---:|---|---|---|
| `third_party/ufo-reference/` | 14 | microsoft/UFO — commit `eae3c0a8d168c47cb10df0652e293e092eda1078` | MIT | مرجع فقط |
| `third_party/windows-mcp-reference/` | 14 | CursorTouch/Windows-MCP — commit `81f7d27831ea49aaeccfac983270823d3b21fadb` | MIT | مرجع فقط |
| `third_party/stagehand-reference/` | 6 | browserbase/stagehand — commit `51350c7584017628b3d17f92b9698c73066c8b5e` | MIT | مرجع فقط |
| `third_party/crawl4ai-reference/` | 7 | unclecode/crawl4ai — commit `4e4bab5d44a7557eb403f137ec589833368a3e38` | Apache-2.0 | مرجع فقط |
| `third_party/openadapt-reference/` | 5 | OpenAdaptAI/OpenAdapt — commit `a0c1b2dc6e03a78440938d79d4cf4f6e6ba77123` | MIT | مرجع فقط |
| **الإجمالي** | **46** | 5 مشاريع | محفوظ | لا توجد تبعيات runtime جديدة |

تتضمن الحزم ملفات المصدر المختارة، وملفات الترخيص الأصلية، و`IMPORT_NOTES.md` و`UPSTREAM_BLOB_MANIFEST.tsv`. تم تحديث `third_party/README.md`.

## 2. تحسينات مدمجة داخل VEIO

### Windows UI Automation

الملفات:
- `modules/core/agents/loky_windows_native.py`
- `modules/services/agent_tools.py`
- `tests/test_windows_native.py`
- `tests/test_windows_native_selection.py`

التغييرات:
- رفض مسارات UIA الغامضة بدل تنفيذ إجراء على أول عنصر متشابه.
- تفضيل تطابق العنوان الدقيق إذا كان فريدًا، وفرض حد أقصى للعناصر في مستوى الشجرة.
- التحقق من ظهور العنصر وتفعيله قبل التفاعل.
- عدم قراءة قيم حقول التحرير والمستندات والنصوص أثناء استعراض الشجرة.
- حجب أسماء الحقول الحساسة ورفض الكتابة إليها، بما يشمل كلمات المرور ورموز OTP والتوكنات ومفاتيح API وبيانات الدفع.
- إضافة أداة `screen_read_selection` لقراءة التحديد الحالي فقط عبر UIA TextPattern من العنصر الذي يملك تركيز لوحة المفاتيح. تتطلب موافقة `privacy_read`، ولا تستخدم الحافظة، ولا تقرأ كامل الحقل، وبحد أقصى 4,000 حرف. لا تعمل كخدمة مراقبة تلقائية.

### إعادة تشغيل جلسات التحكم

الملفات:
- `modules/core/agents/loky_control_sessions.py`
- `tests/test_loky_control_sessions_replay_safety.py`

التغييرات:
- التحقق من الروابط العامة قبل إعادة فتحها، ورفض الشبكات المحلية/الخاصة.
- إخفاء query وfragment من المعاينات والموافقات وسجلات إعادة التشغيل.
- تسجيل النتيجة كـ`COMPLETED_UNVERIFIED` بدل الإيحاء بأن الهدف النهائي تحقق دون فحص مستقل.
- تسجيل الإيقاف اليدوي كـ`STOPPED_BY_USER`.
- الحفاظ على قائمة الأفعال الآمنة وبوابة الصلاحيات المركزية.

## 3. ما كان موجودًا مسبقًا ولم نكرره

مراجعة المسارات الحالية أظهرت أن VEIO لديه بالفعل:

- Computer Agent وBrowser Agent وUIA وControl Sessions.
- Office COM bridge لملفات Word وExcel وPowerPoint المفتوحة، مع موافقات وحدود قراءة/كتابة.
- فاحص OOXML آمن يرفض تعديل الحزم ذات الماكرو/التوقيع/التعليقات/التغييرات المتعقبة/المحتوى الخارجي الذي لا يمكن الحفاظ عليه.
- LUNA Desktop Companion وواجهة Qt العائمة، والسحب والإفلات، وTray.
- MarkItDown وDocling adapters.
- Mem0 وGraphiti adapters.
- QwenCleo-ASR وVoiceTuT-TTS وopenWakeWord وSherpa VAD وPipecat وLiveKit adapters، مع نماذج اختيارية محلية.

وكانت مراجع LobsterAI موجودة بالفعل تحت `third_party/lobsterai/` (482 ملفًا tracked في جرد هذه المراجعة)، بما فيها أجزاء Desktop Companion وcommand safety وOffice. لذلك لم تُنسخ مرة أخرى. كما لم تُنقل حزم LobsterAI المنفصلة ذات الترخيص غير الملائم مثل `SKILLs/docx` و`SKILLs/pptx` و`SKILLs/xlsx`.

## 4. قرارات التوافق والأمان

- لم تُضف حزم UFO أو Windows-MCP أو Stagehand أو Crawl4AI أو OpenAdapt إلى متطلبات تثبيت VEIO.
- Windows-MCP upstream يتطلب Python 3.14+ ويصف وصولًا مباشرًا للنظام دون عزل؛ لذلك حُفظت مراجع UIA/tree فقط ولم يُدمج runtime كامل.
- Stagehand مرجع TypeScript؛ لم يُستبدل به محرك Playwright/Python الموجود.
- Crawl4AI مرجع استخراج؛ لم يُشغّل متصفحًا ثانيًا ولم تُنزّل نماذج.
- OpenAdapt مرجع record/compile/replay؛ لم يُفعّل محرك replay آخر ولم تُرفع قيود VEIO الحالية.
- لم يتم استبدال نموذج LUNA avatar. تقرير إغلاق 13 ديسمبر يوضح أن Aria ما زال محليًا بسبب عدم وجود ترخيص مصدر معلن؛ Rocketbox MIT يظل الأفاتار الموزع حتى حسم الترخيص والقبول البصري.

## 5. التحقق والاختبارات

**لا أزعم نجاح الاختبارات.** تمت إضافة/تحديث اختبارات UIA وReplay وselection، لكن لم يتم تشغيلها داخل بيئة Windows من عملية النقل هذه.

آخر تشغيل GitHub Actions على commit `ebf1d7cd4efd7ee8f7d67f89aedecb5f3f9fb69a` أعاد:
- Linux Quality gates: failure.
- Secret scanning: failure.
- Windows validation/build: failure، مع تخطي package job.

عند فحص وظائف التشغيل، كانت `steps=null` و`logs_url=null`، أي لم تتوفر أدلة على تنفيذ خطوات الاختبار نفسها. لذلك يلزم إصلاح/استعادة runner أو تشغيل محلي قبل نسبة فشل أو نجاح إلى الكود.

الأوامر الموصى بها على بيئة المشروع:

```powershell
python -m pytest -q tests/test_windows_native.py tests/test_windows_native_selection.py
python -m pytest -q tests/test_loky_control_sessions_replay_safety.py tests/test_loky_browser_extraction.py
python -m pytest -q tests/test_loky_office_com.py
python -m ruff check modules/core/agents/loky_windows_native.py modules/services/agent_tools.py modules/core/agents/loky_control_sessions.py tests/test_windows_native_selection.py tests/test_loky_control_sessions_replay_safety.py
```

ثم يلزم قبول يدوي على Windows 10 يشمل UIA، تحديد النص في التطبيقات المدعومة، Word/Excel/PowerPoint الحقيقي، أداء الجهاز، وعمليات الواجهة العائمة.

## 6. سجل الدفعات

- نقل مراجع UFO وWindows-MCP: `be1c601d0b57ec835587ada2b9363e55f68d1159`
- تقوية UIA والحقول الحساسة: `8a7c8a15576631516f38a2813447f6f8dd0b7161`
- نقل Stagehand وCrawl4AI وOpenAdapt: `235db4ef142b7dd4c0c6ac76f948ae38e11122c6`
- تقوية Replay والتحقق غير المؤكد: `51a8f8e304063c533b1627a7a82469931aa3701b`
- إضافة تحديد النص الصريح عبر UIA: `ebf1d7cd4efd7ee8f7d67f89aedecb5f3f9fb69a`

**الحكم:** تم نقل المراجع الخارجية الانتقائية ودمج تحسينات UIA/Replay/selection داخل ملفات VEIO القائمة. لم يتم تثبيت محركات متوازية أو تبعيات ضخمة. الإغلاق النهائي لهذه الدفعة مشروط بتشغيل الاختبارات الفعلية وقبول Windows على الجهاز المستهدف.
