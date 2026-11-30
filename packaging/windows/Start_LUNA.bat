@echo off
chcp 65001 >nul
cd /d "%~dp0"
title LUNA Frost Desktop

if not exist ".env" (
  if not exist ".env.example" (
    echo ملف .env.example غير موجود. أعد تنزيل الحزمة كاملة.
    pause
    exit /b 1
  )
  copy ".env.example" ".env" >nul
  if errorlevel 1 (
    echo تعذر إنشاء ملف .env.
    pause
    exit /b 1
  )
  echo.
  echo تم إنشاء ملف .env وفتحه في المفكرة.
  echo أضف مفاتيح الخدمات التي تستخدمها فقط، ثم احفظ الملف.
  echo بعد إغلاق المفكرة شغّل Start_LUNA.bat مرة أخرى.
  start /wait "" notepad.exe ".env"
  pause
  exit /b 0
)

if not exist "LUNA.exe" (
  echo لم يتم العثور على LUNA.exe. تأكد أنك فككت ضغط مجلد LUNA كاملًا.
  pause
  exit /b 1
)

start "" "%~dp0LUNA.exe"
