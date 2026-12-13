# OpenClaw — مرجع اقتران الأجهزة والبوابة الآمنة

**المصدر:** https://github.com/openclaw/openclaw  
**الترخيص:** MIT — ملف الترخيص الأصلي محفوظ في `LICENSE`.  
**التثبيت:** commit `22d552a633888bfb793414c6ca97ff1d30a6aed8`.

## لماذا حُفظ؟

أقوى الأفكار التي نحتاجها هنا هي: هوية جهاز ثابتة، طلب اقتران منفصل عن منح صلاحيات التشغيل، موافقة صريحة من المستخدم، scopes محددة حسب الدور والجهاز، تدوير/إبطال رموز الأجهزة، وتفاوض مصادق عليه عند إنشاء قناة WebSocket.

## المقتطفات المحفوظة

- `source/docs/gateway/pairing.md` — دورة الاقتران ومخزن الأجهزة الموثوقة.
- `source/docs/gateway/protocol/auth.md` — مصادقة الهوية والتعامل مع الاتصالات البعيدة.
- `source/docs/gateway/protocol/handshake.md` — تفاوض البروتوكول أثناء الاتصال.
- `source/docs/gateway/operator-scopes.md` — صلاحيات operator scopes.
- `source/src/infra/device-pairing-approval.kernel.ts` — مرجع قرار الموافقة.
- `source/src/infra/device-pairing-tokens.kernel.ts` — مرجع تدوير وإبطال tokens.
- `source/src/gateway/server/ws-connection/handshake-auth-helpers.ts` — مرجع التحقق من هوية الجهاز في handshake.

## قرار VEIO

مرجع قراءة فقط؛ لا يتم نسخ Gateway كاملة أو تشغيل كود TypeScript داخل VEIO. تُبنى واجهة VEIO مملوكة للمشروع مع TLS/WSS، هوية جهاز موثقة، scopes دقيقة، nonce/sequence لمنع replay، سحب فوري للصلاحيات، وسجل تدقيق منقح. اقتران الجهاز لا يمنحه تلقائياً صلاحية التحكم بالكمبيوتر.
