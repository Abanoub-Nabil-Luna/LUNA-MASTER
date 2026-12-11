# تقرير دفعة: CAP-background_voice — التحدث دون فتح الواجهة

**التاريخ:** 2026-12-11
**الالتزام:** تبني أقوى أساس مفتوح المصدر وتطويره بدل البناء من الصفر
**الحالة قبل الدفعة:** `needs_setup`
**الحالة بعد الدفعة:** `ready` (منفَّذة ومختبرة offline؛ التحقق النهائي بالمايك على جهاز المالك)

## ما الذي تبنّيناه من GitHub

| المصدر | الرخصة | ما أخذناه |
| --- | --- | --- |
| [openWakeWord](https://github.com/dscripka/openWakeWord) | Apache-2.0 | مسار كشف النماذج: درجة استيقاظ لكل إطار، ONNX، معتمد في Home Assistant |
| [Platypush](https://github.com/blacklight/platypush) (voice assistant helper) | MIT | نمط خط الأنابيب الإنتاجي: أرضية ضوضاء تكيفية + hysteresis + تصويت نافذة منزلقة + patience frames |
| [Vosk](https://github.com/alphacep/vosk-api) | Apache-2.0 | مسار النصّ الجزئي المحلي للعربية دون أي تدريب |

## ما الذي طوّرناه فوقها

1. **مساران متوازيان للاستيقاظ:** درجة openWakeWord أو مطابقة نصّية عربية مطبَّعة (لونا/لونة/لوني/hey luna/يا لونا…) بحدود كلمات — يغطي العربية دون تدريب أي نموذج.
2. **حماية أرضية الضوضاء:** إطارات الطاقة العالية لا تُمتصّ أبداً في الأرضية التكيفية (EMA alpha=0.05)، مع عتبتَي دخول/خروج hysteresis (ratio 3.0/2.0).
3. **Spike trigger:** إطار يتجاوز ضعفي عتبة الدخول يُفعّل الكشف فوراً دون انتظار تصويت النافذة — استجابة سريعة دون حساسية زائدة.
4. **فصل hangover عن الطاقة الخام:** إطارات ما بعد الكلام الهادية تُحفظ ضمن الأمر الملتقط لكنها تُحسب صبراً (patience) — لا انحباس في حالة الالتقاط.
5. **آلة حالات صادقة:** سكون → استيقاظ → التقاط → إصدار → cooldown تنتهي تلقائياً إلى idle؛ الأوامر الأقصر من الحد الأدنى تُبلَّغ `command_too_short` ولا تُنفَّذ.
6. **استبدال `audioop` المحذوف في Python 3.13:** حساب RMS خالص عبر `struct`.

## قواعد الصدق (غير قابلة للتفاوض)

- كل الإطارات الصوتية تبقى على الجهاز — لا شبكة ولا سحابة في أي مسار.
- بدون التبعيات الاختيارية أو الميكروفون: الحالة `unavailable_needs_setup` مع دليل الإعداد — لا استماع وهمي ولا أحداث ملفّقة.
- الوحدة لا تنفّذ أي أمر نظام بنفسها: تُصدر أحداثاً (`wake_detected`/`command_captured`) تستهلكها طبقة التطبيق، والتنفيذ قرار المستخدم دائماً.
- لا توصيل في `main.py` قبل اختبار جهاز المالك (نمط LOKY-046 #136).

## الملفات

- `modules/voice/luna_background_voice.py` — الوحدة الكاملة (~300 سطر).
- `tests/test_luna_background_voice.py` — **17 اختباراً offline** بنماذج ومصادر وهمية: التطبيع، مطابقة التنويعات (مع رفض "بلونة" و"الوان")، RMS، VAD، أرضية الضوضاء، دورة آلة الحالات كاملة، الأمر القصير، الحد الأقصى، cooldown، أحداث listener عبر VAD/transcript/model، فشل المصدر.
- `requirements-optional.txt` — قسم جديد: `openwakeword>=0.5` + `vosk>=1.9` + `sounddevice>=0.4`.

## السجلات المُحدَّثة (سلسلة المصدر الواحد)

1. `modules/core/lok_capabilities.py` FEATURES → `background_voice: ready`.
2. `data/catalogs/LOKY_UNIFIED_226_MAP_AR.json` — مُعاد توليده عبر `UnifiedArchitecture.from_project(...).export()` (تغيّر سطر الحالة فقط).
3. `data/catalogs/CAPABILITY_STATUS_AR.json` — العدّادات: **67 ready / 7 partial / 3 needs_setup**.
4. `docs/reports/FEATURE_TRACEABILITY_MATRIX_*` — مُعاد بناؤها عبر `tools/build_feature_matrix.py`.

## الإعداد على جهاز المالك (مرة واحدة)

1. `python -m pip install -r requirements-optional.txt` (قسم background_voice).
2. منح التطبيق إذن الميكروفون من إعدادات Windows الخصوصية.
3. اختياري: `LUNA_WAKE_PHRASE` (افتراضي «لونا») و `LUNA_WAKE_THRESHOLD` (افتراضي 0.5).
