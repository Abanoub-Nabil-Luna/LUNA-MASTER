package com.veio.companion.data

/**
 * سياسة الإرسال الآلي للصوت: بعد التسجيل، هل يرسل مباشرة أم يبقى مسودة
 * بانتظار مراجعة المالك؟ قرار مغلق بمعاملات (الشبكة، البطارية، طول
 * التسجيل، إعداد المستخدم). لا إرسال آلي إلا بموافقة صريحة.
 */
class VoiceAutoSendPolicy {

    data class Inputs(
        val userEnabledAutoSend: Boolean,
        val durationMs: Long,
        val screenOn: Boolean,
        val chargerPlugged: Boolean,
        val batteryPercent: Int,
        val networkMetered: Boolean
    )

    data class Decision(val autoSend: Boolean, val reason: String)

    fun decide(i: Inputs): Decision = when {
        !i.userEnabledAutoSend ->
            Decision(false, "الإرسال الآلي معطل في الإعدادات")
        i.durationMs < 500 ->
            Decision(false, "تسجيل قصير جدًا — يبقى مسودة للمراجعة")
        i.durationMs > 600_000 ->
            Decision(false, "تسجيل أطول من الحد (10 دقائق) — يبقى مسودة")
        i.networkMetered && !i.chargerPlugged && i.batteryPercent <= 25 ->
            Decision(false, "بيانات الجوال مع بطارية منخفضة — الإرسال مؤجل")
        else ->
            Decision(true, "الشروط مهيأة — إرسال مباشر")
    }

    /** قرار النسخ الآلي (تحويل نص) — مستقل عن الإرسال. */
    fun shouldTranscribe(durationMs: Long, transcriptionEnabled: Boolean): Decision = when {
        !transcriptionEnabled -> Decision(false, "النسخ الآلي معطل")
        durationMs > 300_000 -> Decision(false, "تسجيل طويل — النسخ اليدوي أفضل")
        else -> Decision(true, "نسخ آلي مناسب")
    }
}
