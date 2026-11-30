# LUNA MASTER — دليل المطور

## البيئة
- Windows 10/11 x64.
- Python 3.11.
- ثبّت الاعتماديات من `requirements-dev.txt` أو شغّل `install_all.bat`.

## أوامر التطوير
```bat
python -m pytest -q
python tools/diagnostics/diagnose_lok.py
python tools/diagnostics/diagnose_loky_setup.py
```

## بناء Windows
```bat
python -m pip install pyinstaller
python -m PyInstaller --clean --noconfirm LUNA.spec
powershell -NoProfile -ExecutionPolicy Bypass -File packaging/windows/smoke_test.ps1 -PackageDirectory dist/LUNA -TimeoutSeconds 30
```

## قبل التعديل
راجع [نظام العمل](../team/TEAM_OPERATING_MODEL_AR.md)، و[معايير اكتمال المهمة](../team/DEFINITION_OF_DONE_AR.md)، و[حالة جاهزية الوصول](../team/ACCESS_READINESS_AR.md).

لا تضع أسرارًا أو بيانات مستخدمين في GitHub. نجاح CI لا يعوض اختبار الأجهزة والخدمات الحقيقية.
