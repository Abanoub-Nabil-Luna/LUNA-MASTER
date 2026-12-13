# خطة فصل الاعتماديات — Core مقابل Optional (تدقيق موثق)

تاريخ التدقيق: بعد دمج PR #193. هذه الوثيقة **تدقيق وقرار مقترح فقط** — لم يُعدَّل
`requirements.txt` ولا `requirements-optional.txt` في هذه الدفعة. تعديل الإعدادات
الافتراضية قرار مالك المشروع ويُنفَّذ في PR مستقل بعد الموافقة.

## 1. الحالة الحالية (أرقام مقاسة)

- `requirements.txt` (Core): **25 حزمة** — PySide6, psutil, sounddevice, python-dotenv,
  groq, faster-whisper, pypdf, python-docx, openpyxl, python-pptx, reportlab, Pillow,
  arabic-reshaper, python-bidi, yt-dlp, sympy, pyautogui, qrcode[pil], numpy, requests,
  mcp==2.3.0, PyYAML.
- `requirements-optional.txt`: **191 سطرًا، 58 حزمة** (بعد استبعاد التعليقات والفراغات).
- تحليل استيراد فعلي (AST على `main.py` + `modules/` + باقي الشجرة): **45 من 58 حزمة
  اختيارية لها مستورد فعلي**؛ 8 حزم بلا أي استيراد في الكود (القسم 4).

## 2. مشكلات موثقة تحتاج قرار مالك

### أ. تكرار بين الملفين (9 حزم في Core وOptional معًا)
pypdf, python-docx, openpyxl, python-pptx, Pillow, sympy, pyautogui, qrcode[pil], mcp.
لأنها في Core فعلًا، السطران الإضافيان في Optional فوضويان ولا يغيّران التثبيت —
يُوصى بحذفها من Optional (حذف سطر، لا تغيير سلوك).

### ب. تكرار داخل requirements-optional.txt نفسه (6 حزم بـ8 أسطر زائدة)
| الحزمة | السطران | الملاحظة |
|---|---|---|
| pywinauto | `>=0.6.9;` و `>=0.6.8;` | نسختان متعارضتان + فاصلة منقوطة عارية بلا شرط بيئي — **صيغة قد ترفضها pip** |
| whisperx | `>=3.3` و `>=3.1` | يكفي الأعلى |
| pyannote-audio | `>=3.1` مرتين | تكرار حرفي |
| openwakeword | `>=0.6,<1` و `>=0.5` | يكفي المدى الأضيق |
| argostranslate | `>=1.9` مرتين | تكرار حرفي |
| fsrs | `>=4.0` مرتين | تكرار حرفي |

### ج. حزم بلا مستورد (تنظيف محتمل بعد تأكيد المالك)
- `vosk`: **لا استيراد لها في أي ملف** (بعد إصلاح إصدار Vosk غير المنشور، بديلها
  faster-whisper في Core). مرشحة للحذف من Optional.
- `ruff`: أداة تطوير (lint) — مكانها `requirements-dev.txt` وليس Optional.
- `tzdata`: تبعية متعدية لـpython-dateutil، لا تُستورد مباشرة — تبقى أو تُذكر كتعليق.

## 3. تصنيف حزم Optional حسب المجال (من الاستيراد الفعلي)

| المجال | الحزم | المستورد الفعلي |
|---|---|---|
| صوت ونطق | whisperx, kokoro-onnx, piper-tts (عبر third_party/openeidon), openwakeword, pyannote-audio, onnxruntime, resemblyzer | loky_speech, lok_wake_word, loky_overlapping_speech, luna_speaker_recognition, loky_turn_detection |
| رؤية وكمبيوتر | opencv-python, mediapipe, mss, pytesseract, rapidocr-onnxruntime | lok_partial_features, loky_gesture_control, loky_computer_agent, loky_control_sessions, lok_capabilities |
| متصفح وبحث | playwright, browser-use, ddgs | loky_browser_agent, loky_browser_use, lok_web |
| مستندات إضافية | pdfplumber, pdf2image, markitdown, xlrd, pypdfium2, defusedxml (skills/xlsx) | lok_capabilities, loky_document_tools, loky_media_study_tools |
| Google/OAuth | google-api-python-client, google-auth-oauthlib, google-auth-httplib2 | luna_google_calendar, luna_oauth |
| ذاكرة متجهة/محلية | fastembed, sqlite-vec, mem0ai, graphiti-core | loky_vector_memory, loky_memory_mem0, loky_memory_graphiti |
| مزودون وتقييم | litellm, deepeval | loky_litellm_backend, loky_deepeval, loky_eval_deepeval |
| ذكاء محلي/تدريب ثقيل | peft, datasets, accelerate, bitsandbytes, duckdb==2.0.1, statsforecast | loky_finetuning, luna_duckdb_analysis, luna_forecasting |
| تحكم Windows | pywinauto | loky_windows_native, loky_windows_uia |
| ترجمة وجدولة تعلم | argostranslate, fsrs | loky_translation, loky_adaptive_scheduler |
| ثيمات خارجية | qt-material, pyqtdarktheme (استيراد محمي في luna_design/external.py) | luna_design |
| MCP | mcp (في Core فعلًا) | loky_mcp_client, luna_oauth |

**قرار مقترح للمالك:** الحزم كلها تظل مثبتة عبر `install_optional.bat` على جهاز
المالك؛ الفصل المقترح هو **تنظيف التكرارات (2أ/2ب) ونقل ruff إلى dev وحذف vosk
الميتة** فقط. لا يُقترح إزالة أي قدرة من التثبيت الاختياري في هذه المرحلة.

## 4. ملاحظة CI

`pip-audit` في workflow البناء يفحص الملفين معًا؛ أي تعديل على الصيغ (مثل إزالة
الفواصل المنقوطة العارية في pywinauto) يجب أن يُختبر محليًا بـ
`python -m pip install --dry-run -r requirements-optional.txt` قبل الدفع.

## 5. سجل التنفيذ (تنظيف التكرارات — بدون تغيير قدرات)

تم تنفيذ القسم المقترح أعلاه في دفعة مستقلة (حذف أسطر فقط + تعليقات توضيحية):

- **2أ — حذف 10 حزم مكررة مع Core من Optional**: pypdf, python-docx, openpyxl,
  python-pptx, Pillow, pyautogui, sympy, qrcode[pil], mcp, faster-whisper.
- **2ب — حذف 7 أسطر مكررة داخل Optional**: whisperx>=3.1 (بقيت >=3.3)،
  pyannote-audio (الثانية)، openwakeword>=0.5 (بقيت >=0.6,<1)،
  argostranslate>=1.9 (الثانية)، fsrs>=4.0 (الثانية)،
  pywinauto>=0.6.8 (الصيغة المعطوبة بالفاصلة المنقوطة العارية — بقيت
  `>=0.6.9; platform_system == "Windows"`)، وruff (موجودة في requirements-dev.txt).
- **vosk: لم تُحذف** — تصنيف «حزمة ميتة» في القسم 2ج كان خاطئًا: الوحدة
  `modules/voice/luna_background_voice.py` تعتمدها كمحمّل كسول محقون (بديل كاشف)،
  ومصفوفة القدرات تفحصها بـ`has_module('vosk')` في lok_partial_features، ودليل
  الإعداد داخل الكود يرشد لتثبيتها. حذفها كان سيكسر مسار قدرة معلنًا.
- tzdata بقيت كما هي (تبعية zoneinfo على Windows).
- النتيجة المقاسة: 191 → 166 سطرًا؛ 58 → 46 حزمة؛ صفر تكرار داخلي؛ صفر تداخل
  مع Core؛ كل سطر يُقبل بـ`packaging.requirements.Requirement` بلا أخطاء.
- قيد CI المذكور في القسم 4 (`pip-audit`/`pip install --dry-run`) يبقى للمالك —
  هذا الـsandbox بلا شبكة تثبيت للحزم الثقيلة؛ الفحص المحلي تم صياغيًا فقط.

## 6. المتبقي لقرار المالك

- حذف أي حزمة من Optional نهائيًا (غير التكرارات أعلاه) — لا يزال معلقًا على
  موافقتك، ولا حاجة له الآن لأن كل الحزم المتبقية لها مستورد فعلي أو مسار قدرة.
- فصل ملفات المجال (voice/vision/browser...) إلى ملفات requirements مستقلة —
  تحسين تنظيمي اختياري، لا أثر له على التثبيت الحالي.
