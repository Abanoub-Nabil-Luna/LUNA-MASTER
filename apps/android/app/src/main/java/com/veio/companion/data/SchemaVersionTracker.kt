package com.veio.companion.data

/**
 * متتبع إصدار مخطط التخزين: يقرأ الإصدار المكتوب، ويقرر هل
 * الترحيل مطلوب، ويأمّن الكتابة ذرية الشكل (بلا تكسير نصف قيمة).
 */
class SchemaVersionTracker(
    private val currentAppVersion: Int = 1,
    private val minSupported: Int = 1
) {
    enum class Action { OK, MIGRATE_REQUIRED, TOO_OLD, TOO_NEW }

    fun decide(storedVersion: Int): Action {
        if (storedVersion < minSupported) return Action.TOO_OLD
        if (storedVersion > currentAppVersion) return Action.TOO_NEW
        if (storedVersion < currentAppVersion) return Action.MIGRATE_REQUIRED
        return Action.OK
    }

    /** كتابة الإصدار كسطر نصي واحد بسيط: "version=N". */
    fun encodeVersion(v: Int): String {
        require(v in 0..9999) { "إصدار خارج النطاق" }
        return "version=" + v
    }

    fun decodeVersion(line: String): Int? {
        if (!line.startsWith("version=")) return null
        val n = line.removePrefix("version=").toIntOrNull() ?: return null
        if (n !in 0..9999) return null
        return n
    }

    /** هل نسخة المخزن تصلح للقراءة فقط (بلا كتابة)؟ */
    fun readOnlyMode(storedVersion: Int): Boolean =
        storedVersion > currentAppVersion
}
