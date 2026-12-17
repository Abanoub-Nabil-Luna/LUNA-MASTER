package com.veio.companion.data

/**
 * خنق مستهلك البيانات حسب البطارية (نظام #21).
 *
 * "محدودة بالبطارية" ليست فقط توقيتًا (SyncScheduler) بل حجمًا: في وضع
 * البيانات المنخفضة أو بطارية ضعيفة تُصغَّر الدفعة المسموح رفعها، ويُؤجل
 * ما فوق الباقي لدورة قادمة. القرار نقي وموثق — طبقة الرفع تمرر الحجم
 * المطلوب وتأخذ ما سمح له الخنق.
 */
class BatteryAwareThrottle(
    private val config: Config = Config()
) {
    data class Config(
        /** حد البطارية المنخفضة. */
        val lowBatteryPercent: Int = 25,
        /** كمية المزامنة الأسبوعية الافتراضية للدفعة (بايت). */
        val normalChunkBytes: Long = 512L * 1024,
        /** حجم الدفعة في وضع البيانات المنخفضة. */
        val lowDataChunkBytes: Long = 128L * 1024,
        /** حجم الدفعة عند بطارية منخفضة بلا شاحن. */
        val lowBatteryChunkBytes: Long = 64L * 1024
    ) {
        init {
            require(lowBatteryPercent in 0..100) { "حد البطارية بين 0 و 100" }
            require(normalChunkBytes > 0 && lowDataChunkBytes > 0 && lowBatteryChunkBytes > 0) { "أحجام الدفعات موجبة" }
        }
    }

    /** كم بايتًا يُسمح برفعه في هذه الدورة؟ */
    fun allowedChunkBytes(battery: SyncScheduler.BatteryState, settings: CompanionSettingsModel): Long {
        var chunk = config.normalChunkBytes
        if (settings.lowDataMode) chunk = config.lowDataChunkBytes
        if (!battery.charging && battery.percent <= config.lowBatteryPercent) {
            chunk = minOf(chunk, config.lowBatteryChunkBytes)
        }
        // سقف صريح بحد بيانات المستخدم إن أضخم من ذاك الحد الأقصى المعقول.
        val cap = settings.dataLimitMb.toLong() * 1024 * 1024 / 10
        return minOf(chunk, cap)
    }

    /** هل هذا الحجم يُمرر دفعة واحدة أم يُقسم؟ يعيد عدد الأجزاء (≥1). */
    fun partsFor(totalBytes: Long, battery: SyncScheduler.BatteryState, settings: CompanionSettingsModel): Int {
        require(totalBytes > 0) { "الحجم موجب" }
        val chunk = allowedChunkBytes(battery, settings)
        return ((totalBytes + chunk - 1) / chunk).toInt().coerceAtLeast(1)
    }

    /** تحذير نصي مختصر للواجهة عند الخنق الحالي (أو null إن لا خنق). */
    fun activeConstraint(battery: SyncScheduler.BatteryState, settings: CompanionSettingsModel): String? {
        if (settings.lowDataMode) return "وضع البيانات المنخفضة"
        if (!battery.charging && battery.percent <= config.lowBatteryPercent) return "بطارية منخفضة"
        return null
    }
}
