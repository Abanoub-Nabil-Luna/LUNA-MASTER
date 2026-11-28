# إصلاح صور المحادثة

- صورة المستخدم: `assets/chat_avatars/user_avatar.png`.
- صورة LOKY: `assets/chat_avatars/loky_avatar.png`.
- تم ربط الصورتين فعليًا بدالة `render_message_html` في `lok_ui_kit.py`.
- تُضمّن الصور داخل HTML بصيغة data URI حتى تظهر داخل `QTextBrowser` دون الاعتماد على مسارات نسبية.
- عند غياب صورة أو تعذر قراءتها يظهر رمز بديل بدل اختفاء الرسالة.
- لتغيير أي صورة، استبدل الملف بالاسم نفسه ثم أعد تشغيل البرنامج.
