# VEIO Companion for Android

Native Android companion client for VEIO/LUNA. This is a VEIO-owned client and
does not use LobsterAI identity, accounts, service endpoints, telemetry, or
backend services.

## Current scope

- HTTPS-only server origin validation.
- One-time VEIO pairing code exchange.
- Bearer token encrypted with an AES/GCM key stored in Android Keystore.
- Device permission discovery through /v1/device/permissions.
- Chat and chat-history endpoints.
- Display of the per-device PC-control permission and global kill switch.
- Small allowlisted quick-control surface (lock, volume, media).
- Explicit unpair action.

The app intentionally does not support HTTP cleartext, self-signed certificate
bypass, unrestricted keyboard/mouse, file transfer, background polling, or
dangerous power actions in this first client milestone.

## Toolchain

- Android Gradle Plugin 9.5.3
- Gradle 9.6.0
- Built-in Kotlin support from AGP 9, with the Compose compiler plugin 2.4.10
- Jetpack Compose BOM 2026.12.00
- AndroidX Activity Compose 1.13.0
- JDK 17
- Compile/target SDK 37; minimum SDK 26

AGP 9.5 requires Gradle 9.6.0 and supports API 37. The app uses built-in Kotlin
rather than the legacy org.jetbrains.kotlin.android plugin.

## Build

Open this directory in Android Studio with Android SDK Platform 37 installed,
or use the checked-in Gradle wrapper (Gradle 9.6.0 is downloaded and checksum-verified):

    ./gradlew testDebugUnitTest assembleDebug

On Windows PowerShell:

    .\gradlew.bat testDebugUnitTest assembleDebug

The debug APK is generated at:

    app/build/outputs/apk/debug/app-debug.apk

The GitHub Actions workflow builds and tests the app remotely so the Windows
development laptop does not need the Android SDK or a large local Gradle cache.

## Pairing

1. Start VEIO on the Windows computer and prepare a trusted TLS certificate for
   the VEIO link service.
2. Set VEIO_LINK_HOST, VEIO_LINK_TLS_CERTFILE, VEIO_LINK_TLS_KEYFILE, and
   VEIO_LINK_PUBLIC_HOST on the computer.
3. Use a host name present in the certificate SAN. For remote access, prefer
   the computer's Tailscale/MagicDNS name with a trusted certificate.
4. In VEIO desktop, create the one-time pairing code.
5. Enter the HTTPS server origin and pairing code in the app.

The app trusts Android's system certificate authorities. It does not disable
certificate validation. A self-signed certificate will be rejected unless the
device trusts the issuing CA using a supported, owner-managed trust setup.

## Desktop permission flow

New devices start with chat, history, and memory scopes. PC control is not
granted by pairing.

To enable quick PC controls for one paired device, use VEIO desktop:

    فعّل التحكم في الكمبيوتر من الموبايل
    فعّل صلاحية التحكم للموبايل <اسم الجهاز>

To revoke only that device's PC permission:

    وقف صلاحية التحكم للموبايل <اسم الجهاز>

The global PC-control switch and per-device pc:control scope must both be on.

## Remaining work

- Request signing and nonce/sequence replay protection.
- Biometric confirmation for sensitive actions.
- Persistent connection health and controlled background notifications.
- QR camera scanning and secure certificate pinning / owner-managed CA import.
- Granular PC scopes for files, input, screen, and power.
- Android lifecycle, accessibility, emulator, and physical-device verification.
