# LobsterAI Mobile — مرجع عميل Android وiOS

**المصدر:** https://github.com/netease-youdao/LobsterAI  
**الترخيص:** MIT لكل من المستودع وعميلَي Android/iOS، مع تراخيص منفصلة للأصول والحزم المرفقة في upstream. ملفات `LICENSE` الخاصة بالتطبيقين محفوظة هنا.  
**التثبيت:** commit `129c2f0e83e9bdc46fb06c1f61e492a113a9c9d8`.

## لماذا حُفظ؟

المجلد `third_party/lobsterai/` الموجود سابقاً يحتوي مقتطفات Desktop/Agent/Office، لكنه لا يحتوي تطبيقَي الهاتف. هذه الدفعة تضيف ملفات العميل المختارة التي تشرح Jetpack Compose وSwiftUI، قائمة الأجهزة، أوامر التحكم عن بعد، المزامنة في الخلفية، واستعادة جلسات الشبكة.

## الملفات المختارة

### Android
- `source/apps/android/README.md`
- `source/apps/android/app/src/main/java/com/youdao/lobsterai/RemoteDevices.kt`
- `source/apps/android/app/src/main/java/com/youdao/lobsterai/RemoteCommandStore.kt`
- `source/apps/android/app/src/main/java/com/youdao/lobsterai/RemoteBackgroundSyncService.kt`
- `source/apps/android/app/src/main/java/com/youdao/lobsterai/RemoteApprovals.kt`
- `source/apps/android/app/src/main/java/com/youdao/lobsterai/RemoteRealtime.kt`

### iOS
- `source/apps/ios/README.md`
- `source/apps/ios/LobsterAI/Remote/RemoteAPIClient.swift`
- `source/apps/ios/LobsterAI/Remote/RemoteBootstrapCoordinator.swift`
- `source/apps/ios/LobsterAI/Remote/RemoteDeviceService.swift`
- `source/apps/ios/docs/remote-control.md`

## حدود النقل

هذه الملفات **مراجع تصميم ومصدر** فقط، وليست تطبيق VEIO جاهزاً أو موصولاً بخادم VEIO. لا تنقل هوية NetEase/Youdao أو تسجيل الدخول أو Billing أو Telemetry أو API origins الخاصة بهم. لا تنقل assets أو fonts أو مفاتيح أو خدمات مغلقة أو حساباتهم. يجب بناء `VEIORemoteClient` وعقد VEIO versioned مستقل، واستبدال كل طلبات الشبكة بخادم VEIO، وتطبيق WSS/TLS وdevice pairing وcapability scopes وموافقات Luna Gate.

التنفيذ الفعلي لتطبيقي Android وiOS يبقى مرحلة لاحقة بعد تأمين قناة الربط واختبار Windows؛ لا تدّعي أن هذه المراجع تنشئ APK أو IPA.
