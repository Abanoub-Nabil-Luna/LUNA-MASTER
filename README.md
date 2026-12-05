# LUNA-MASTER — مساعد ذكاء اصطناعي شخصي لسطح المكتب

LUNA مساعد ذكاء اصطناعي شخصي لتطبيق Windows Desktop مبني بـ Python وPySide6،
بمحادثة نصية وصوتية، مركز دراسة متكامل، استوديو وسائط، تحكم آمن بالكمبيوتر،
وذاكرة منظمة — مع سياسة صدق صارمة: لا تُعد أي ميزة «جاهزة» إلا بأدلة تنفيذ واختبار.

## الحالة الحالية

| المؤشر | القيمة |
|---|---|
| الإصدار | 0.2.0 (انظر `VERSION_INFO_AR.txt` و[CHANGELOG.md](CHANGELOG.md)) |
| الاختبارات | آخر نجاح كامل موثق: 1,157/1,157 في PR #62. تشغيل PR #64 كشف SyntaxError عند جمع الاختبارات في ملفي مزودي النماذج والتوجيه؛ إصلاحهما قيد التحقق في [PR #65](https://github.com/Abanoub-Nabil-Luna/LUNA-MASTER/pull/65). لا تعتبر CI أخضر قبل نجاح التشغيل الجديد |
| حزمة Windows | تُبنى تلقائيًا في GitHub Actions لكل PR |
| المصفوفة | [docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json](docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json) — 237 سجلًا بأدلة |
| تدقيق الأنظمة الستين | [data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json](data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json) — 24 نظامًا بتنفيذ موثق |

## البدء السريع (Windows)

1. نزّل حزمة Windows من artifact آخر تشغيل CI ناجح، أو شغّل من المصدر (الخطوات التالية).
2. انسخ `.env.example` إلى `.env` وأضف مفتاح مزود واحد على الأقل (Groq أو Gemini أو OpenAI). **لا تشارك `.env`.**
3. ثبّت الاعتماديات: `pip install -r requirements.txt`
4. شغّل: `python main.py`

لتشغيل الحزمة الجاهزة راجع [packaging/windows/README_FIRST_AR.txt](packaging/windows/README_FIRST_AR.txt).

## ماذا يستطيع LUNA أن يفعل الآن؟

القائمة الكاملة بالأدلة في [المصفوفة](docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json).
أبرز المناطق العاملة: محادثة بأوامر عربية، مركز دراسة (بطاقات/امتحانات/Cornell/استشهاد صفحات/تقييم مستوى)،
صوت (تسجيل وتشغيل وتفريغ اختياري)، صور عبر مزود خارجي بمفتاح، بحث ويب بميزانية طلبات،
تحكم بالكمبيوتر مع جلسات مسجلة، ذاكرة حوارية ويومية.

## التوثيق

- **دليل المستخدم:** [docs/guides/](docs/guides/) — البدء، مركز الدراسة، أدوات الوسائط والدراسة، ذكاء الويب.
- **دليل المطور:** [docs/guides/DEV_GUIDE_AR.md](docs/guides/DEV_GUIDE_AR.md)
- **فهرس التوثيق:** [docs/README.md](docs/README.md)
- **لوحة الفريق ومعايير الإنجاز:** [docs/team/DEV_BOARD_AR.md](docs/team/DEV_BOARD_AR.md)
- **فهرس أبحاث GitHub والاستيراد:** [docs/research/README.md](docs/research/README.md) — يميز بين ما نُقل كمرجع وما أُعيد تكييفه داخل LUNA.
- **مكتبة المصدر الخارجي وتراخيصه:** [third_party/README.md](third_party/README.md) و`THIRD_PARTY_LICENSES/`.

## الأمان والخصوصية

- المفاتيح في `.env` محليًا فقط — لا تُرفع أبدًا إلى Git.
- `runtime_connected` و`verified` في سجل الأنظمة لا يتحولان إلى `true` إلا بعد ربط تشغيلي موثق واختبار حقيقي.
- العمليات الحساسة تمر عبر بوابة الأمان (`loky_safety_net.py`) مع سجل تدقيق.

## المصدر الخارجي والتراخيص

المراجع المنقولة محفوظة منفصلة عن كود التشغيل داخل `third_party/` و`docs/research/imported/`. لا يعني وجود نسخة مصدرية خارجية أنها مفعلة في LUNA. راجع فهارس المصدر والتراخيص قبل إعادة الاستخدام.

## الترخيص

مشروع خاص — جميع الحقوق محفوظة لصاحب المشروع، مع بقاء تراخيص وإشعارات كل مكوّن خارجي كما هي.
