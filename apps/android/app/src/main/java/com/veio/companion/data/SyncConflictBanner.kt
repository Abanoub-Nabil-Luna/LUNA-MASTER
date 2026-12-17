package com.veio.companion.data

/**
 * لافتة تعارض المزامنة: تُعرض مرة لكل تعارض غير محلول، مع
 * قرار المحاولة (نسخة الرفيق أم الخادم) وحد انتظار المستخدم.
 */
class SyncConflictBanner {
    data class Conflict(val itemId: String, val field: String, val serverValue: String, val deviceValue: String)

    private val open = LinkedHashMap<String, Conflict>() // key=itemId|field

    fun report(c: Conflict): Boolean {
        if (c.itemId.isBlank() || c.field.isBlank()) return false
        open[key(c)] = c
        return true
    }

    /** يجب عرض اللافتة الآن؟ (بعد فترة هدوء قصيرة عن آخر عرض). */
    fun shouldShow(key: String, lastShownMs: Long, nowMs: Long, cooldownMs: Long = 30_000): Boolean =
        open.containsKey(key) && nowMs - lastShownMs >= cooldownMs

    fun resolve(key: String, useServer: Boolean): Conflict? {
        val c = open.remove(key) ?: return null
        return c
    }

    fun openCount(): Int = open.size

    fun openKeys(): List<String> = open.keys.toList()

    private fun key(c: Conflict) = c.itemId + "|" + c.field
}
