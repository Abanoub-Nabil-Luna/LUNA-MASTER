package com.veio.companion.data

/**
 * محرر قنوات الإشعارات (نموذج فقط): قناة لكل نوع، أهمية 0-4،
 * تشغيل/إيقاف، وقفل قناة نظام أساسية لا يمكن إيقافها.
 * لا يلمس NotificationManager الفعلي — محاكاة منطقية للواجهة.
 */
class NotificationChannelsEditor {
    data class Channel(val id: String, val label: String, val system: Boolean) {
        var enabled: Boolean = true
        var importance: Int = 3 // 0-4
    }

    private val channels = linkedMapOf(
        "messages" to Channel("messages", "رسائل جديدة", false),
        "attachments" to Channel("attachments", "مرفقات", false),
        "sync" to Channel("sync", "حالة المزامنة", false),
        "system" to Channel("system", "أخطاء النظام", true)
    )

    fun all(): List<Channel> = channels.values.toList()

    fun find(id: String): Channel? = channels[id]

    fun setEnabled(id: String, on: Boolean): Boolean {
        val c = channels[id] ?: return false
        if (c.system && !on) return false // قناة النظام دائمًا
        c.enabled = on
        return true
    }

    fun setImportance(id: String, level: Int): Boolean {
        val c = channels[id] ?: return false
        if (level !in 0..4) return false
        c.importance = level
        return true
    }

    /** ملخص عربي لكل قناة لعرضه في الإعدادات. */
    fun summary(): List<String> =
        channels.values.map {
            it.label + ": " + if (it.enabled) "مفعّلة" else "موقوفة" +
                " (أهمية " + it.importance + ")"
        }

    fun enabledCount(): Int = channels.values.count { it.enabled }
}
