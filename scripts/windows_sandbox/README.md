# مشغّل الاختبارات المعزولة داخل Windows Sandbox — نظام #1

يعالج مشكلة CI المحجوب بفوترة الحساب: التشغيل على جهازك داخل حاوية تُدمَّر عند الإغلاق.

## الاستخدام (Windows 10/11 Pro مع تفعيل ميزة Windows Sandbox)

```powershell
python scripts/windows_sandbox/sandbox_runner.py --repo . --results .sandbox-results --check --out LUNA-tests.wsb
```

ثم افتح `LUNA-tests.wsb` (نقرة مزدوجة). عند دخول الحاوية: يُبنى venv نظيف داخل مجلد النتائج،
تُثبَّت التبعيات، ويُشغَّل `pytest tests` بدون واجهة رسومية. النتائج تُكتب في
`.sandbox-results\sandbox-results\` على المضيف (`pytest-output.txt` و`exit-code.txt`) وتبقى
بعد تدمير الحاوية. لطباعة الـXML دون كتابة ملف: `--out -`.

## ما يفعله الإطار

- يربط مجلدي المستودع والنتائج فقط (لا شيء آخر من القرص).
- يقفل الحافظة والطابعة والميكروفون والكاميرا وvGPU؛ الشبكة Default لتثبيت التبعيات داخل الحاوية فقط.
- يرفض مسارات reparse/اختصارات عبر حارس path_safety القائم في المشروع.

## حدود صادقة

المولّد واختباراته كُتبا ولم يُشغَّلا آليًا (CI محجوب بفوترة الحساب) — التشغيل الفعلي يتطلب Windows حيًا:

```
python -m pytest tests/test_sandbox_runner_s1.py -v
```
