# مكتبة الشيفرات الخارجية — third_party

هذا المجلد يحوي نسخًا مرجعية ومقتطفات من مشروعات خارجية. **ليس مجلدًا لتحميل وحدات التشغيل منه مباشرة**. كل نسخة تحتفظ بترخيصها وبيانات مصدرها قدر الإمكان.

| المجلد | المصدر | الترخيص | نطاق النسخة | حالة LUNA |
|---|---|---|---|---|
| `browser-use/` | [browser-use/browser-use](https://github.com/browser-use/browser-use) | MIT | 148 ملفًا من upstream مع LICENSE وUPSTREAM وLUNA_IMPORT_NOTES | مرجع فقط؛ لا يتم تشغيل agent loop أو Python REPL الأصلي |
| `openeidon/` | [Yelt-sk/OpenEidon](https://github.com/Yelt-sk/OpenEidon) | Apache-2.0 | حزمة مصدرية مختارة واختبارات، مع LICENSE وNOTICE وIMPORT_NOTES | مرجع فقط؛ تم تكييف أفكار محددة داخل وحدات LUNA مستقلة |
| `lobsterai/` | [netease-youdao/LobsterAI](https://github.com/netease-youdao/LobsterAI) | MIT | وحدات مختارة من TypeScript/Electron وملاحظات المصدر | مرجع فقط؛ لا يدخل في Python runtime |
| `QwenCleo-ASR/` | [MohammedAly22/QwenCleo-ASR](https://github.com/MohammedAly22/QwenCleo-ASR) | Apache-2.0 | inference wrapper وnormalization وstreaming وCLI وModel Card | مرجع/خيار تجريبي؛ لا أوزان ولا تفعيل افتراضي |
| `VoiceTuT-TTS/` | [MohammedAly22/VoiceTuT-TTS](https://github.com/MohammedAly22/VoiceTuT-TTS) | Apache-2.0 | inference وnormalization عربية وسجل متحدثين وCLI | مرجع/خيار تجريبي؛ لا أوزان أو صوت مرجعي |
| `MarkItDown/` | [microsoft/markitdown](https://github.com/microsoft/markitdown) | MIT | README وLICENSE فقط | توثيق وترخيص مرجعيان؛ راجع `requirements-optional.txt` لاعتمادية الحزمة |

## قواعد مهمة

1. اقرأ `UPSTREAM.md` أو `IMPORT_NOTES.md` أو `LUNA_IMPORT_NOTES.md` في كل مشروع قبل استخدام أي ملف.
2. لا تضف اعتماديات upstream إلى `requirements.txt` لمجرد وجود نسخة مصدرية هنا. الاعتماديات الاختيارية يجب أن تُوثق وتُختبر منفصلة.
3. لا تُشغّل أي كود من هذا المجلد في LUNA دون تكامل صريح واختبارات وبوابة أمان.
4. احتفظ بـLICENSE وNOTICE كما وردت من المصدر، بما في ذلك التراخيص المنفصلة للأوزان والبيانات والمكونات الفرعية.
5. لا تستخدم Browser Use REPL أو OpenEidon shell/REPL كبديل عن عزل نظام التشغيل أو بوابات LUNA.

## إزالة التكرار

كان هناك مجلد ثانٍ `browser-use-upstream/` يحتوي نفس Snapshot المكوّن من 148 ملفًا؛ تمت مطابقة بصمات Git للملفات والمجلدات المشتركة، ثم توحيد النسختين في `browser-use/`. احتُفظ ببيانات الاستيراد الفريدة داخل `browser-use/UPSTREAM.md` وبملاحظات تكييف LUNA في `browser-use/LUNA_IMPORT_NOTES.md`.
