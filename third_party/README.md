# مكتبة الشيفرات الخارجية — third_party

هذا المجلد يحوي نسخًا مرجعية ومقتطفات من مشروعات خارجية. **ليس مجلدًا لتحميل وحدات التشغيل منه مباشرة**. كل نسخة تحتفظ بترخيصها وبيانات مصدرها قدر الإمكان.

| المجلد | المصدر | الترخيص | نطاق النسخة | حالة LUNA |
|---|---|---|---|---|
| `browser-use/` | [browser-use/browser-use](https://github.com/browser-use/browser-use) | MIT | 148 ملفًا من upstream مع LICENSE وUPSTREAM وLUNA_IMPORT_NOTES | أنماط الوصول الدلالي وحماية التصفح مكيّفة في متصفح LUNA؛ الـREPL وagent loop الأصليان غير مشغّلين |
| `openeidon/` | [Yelt-sk/OpenEidon](https://github.com/Yelt-sk/OpenEidon) | Apache-2.0 | حزمة مصدرية مختارة واختبارات، مع LICENSE وNOTICE وIMPORT_NOTES | مرجع فقط؛ تم تكييف أفكار محددة داخل وحدات LUNA مستقلة |
| `lobsterai/` | [netease-youdao/LobsterAI](https://github.com/netease-youdao/LobsterAI) | MIT | وحدات مختارة من TypeScript/Electron وملاحظات المصدر | مرجع فقط؛ لا يدخل في Python runtime |
| `QwenCleo-ASR/` | [MohammedAly22/QwenCleo-ASR](https://github.com/MohammedAly22/QwenCleo-ASR) | Apache-2.0 | inference wrapper وnormalization وstreaming وCLI وModel Card | مزود اختياري صريح `LOKY_ASR_PROVIDER=qwencleo`؛ يحتاج checkpoint محليًا ولا يغيّر افتراضي Gemini/Whisper |
| `VoiceTuT-TTS/` | [MohammedAly22/VoiceTuT-TTS](https://github.com/MohammedAly22/VoiceTuT-TTS) | Apache-2.0 | inference وnormalization عربية وسجل متحدثين وCLI | مزود TTS اختياري صريح `LOKY_TTS_BACKEND=voicetut`؛ يحتاج checkpoint محليًا و`references.json` |
| `markitdown/` | [microsoft/markitdown](https://github.com/microsoft/markitdown) | MIT | Snapshot مثبت على commit `06dd724d5ea980f03a25de87a02f5d25c68addd3`: 202 من 203 ملفات upstream؛ يشمل core وOCR وMCP وsample-plugin والاختبارات والـfixtures | مرجع مصدر فقط؛ تكامل LUNA عبر حزمة PyPI وadapter مستقل، ولا يتم استيراد كود هذا المجلد إلى runtime |

## تكاملات تشغيلية اختيارية

هذه الوحدات ليست مجرد مراجع، لكنها لا تعمل افتراضيًا ولا تنزّل أوزانًا تلقائيًا:

- **QwenCleo-ASR**: مزود ASR اختياري صريح عبر `LOKY_ASR_PROVIDER=qwencleo` مع `LOKY_QWENCLEO_MODEL_PATH` إلى checkpoint محلي. الافتراضي يظل Gemini ثم Whisper المحلي عند تعذر Gemini. لا يوجد تنزيل أو fallback مخفي في وضع QwenCleo. ملف التثبيت الاختياري `requirements-qwencleo.txt`.
- **VoiceTuT-TTS**: يمر عبر `TTSWorker` و`loky_speech.synthesize_voicetut` عندما تضبط `LOKY_TTS_BACKEND=voicetut` وتحدد `LOKY_VOICETUT_MODEL_PATH` إلى checkpoint محلي يحتوي `reference_speakers/references.json`. الافتراضي يبقى Edge TTS، ولا ينزّل checkpoint تلقائيًا. ملف التثبيت الاختياري `requirements-voicetut.txt`.
- **MarkItDown**: يستخدم `DocumentReader` حزمة MarkItDown الاختيارية للامتدادات المحلية المسموح بها فقط، مع `enable_plugins=False` وحدود حجم/نص. لا تُفعّل تحويلات URL أو ZIP أو خدمات وصف الصور/تفريغ الصوت.
- **Browser Use**: أنماط الوصول الدلالي والحدود الشبكية مكيّفة داخل `modules/core/loky_browser_agent.py`. المصدر الخارجي لا يُشغّل، ولا تُستخدم REPL أو أداة CDP خام.


تُرفض معرّفات Hugging Face البعيدة لهذه المحركات؛ يجب توفير مجلدات الأوزان محليًا أولًا. اختبار Windows الفعلي واختبار صوت حقيقي يظلان مطلوبين قبل اعتبار جودة المحركات الجديدة معتمدة على جهاز المستخدم.

## قواعد مهمة

1. اقرأ `UPSTREAM.md` أو `IMPORT_NOTES.md` أو `LUNA_IMPORT_NOTES.md` في كل مشروع قبل استخدام أي ملف.
2. لا تضف اعتماديات upstream إلى `requirements.txt` لمجرد وجود نسخة مصدرية هنا. الاعتماديات الاختيارية يجب أن تُوثق وتُختبر منفصلة.
3. لا تُشغّل أي كود من هذا المجلد في LUNA دون تكامل صريح واختبارات وبوابة أمان. الاستثناءات التشغيلية الاختيارية الحالية: QwenCleo وVoiceTuT عبر مسارات checkpoints محلية، وMarkItDown عبر حزمة PyPI مع تعطيل plugins. أما Browser Use فالمكيّف التشغيلي هو كود LUNA الأصلي؛ ملفات upstream نفسها لا تُستورد إلى runtime.
4. احتفظ بـLICENSE وNOTICE كما وردت من المصدر، بما في ذلك التراخيص المنفصلة للأوزان والبيانات والمكونات الفرعية.
5. لا تستخدم Browser Use REPL أو OpenEidon shell/REPL كبديل عن عزل نظام التشغيل أو بوابات LUNA. متصفح LUNA يستخدم تكامله الأصلي وبوابة الموافقات، لا تلك الـREPLs.

## إزالة التكرار

كان هناك مجلد ثانٍ `browser-use-upstream/` يحتوي نفس Snapshot المكوّن من 148 ملفًا؛ تمت مطابقة بصمات Git للملفات والمجلدات المشتركة، ثم توحيد النسختين في `browser-use/`. احتُفظ ببيانات الاستيراد الفريدة داخل `browser-use/UPSTREAM.md` وبملاحظات تكييف LUNA في `browser-use/LUNA_IMPORT_NOTES.md`.
