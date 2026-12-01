@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo تم إنشاء ملف .env. أضف مفتاح مزود الذكاء الاصطناعي الذي تستخدمه ثم شغّل LUNA.
  start "" notepad.exe ".env"
  pause
)
start "" "%~dp0LUNA.exe"
