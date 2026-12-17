package com.veio.companion.data

/**
 * مجدول تذكيرات: تذكيرات متكررة بفاصل زمني محصور، مع حد
 * أقصى للعدد وسكوت ليلي اختياري. قرار البقاء/الإظهار مغلق
 * ومُختبر — الجدولة الحقيقية على الجهاز تبقى لاحقًا.
 */
class ReminderScheduler(
    private val maxActive: Int = 20,
    private val minIntervalMs: Long = 5 * 60_000L,
    private val quietStartMin: Int = 23 * 60,
    private val quietEndMin: Int = 7 * 60
) {
    data class Reminder(val id: String, val title: String, val intervalMs: Long, val nextAtMs: Long, val repeat: Boolean)

    private val items = LinkedHashMap<String, Reminder>()

    fun add(id: String, title: String, intervalMs: Long, nowMs: Long, repeat: Boolean): Boolean {
        if (id.isBlank() || title.isBlank()) return false
        if (intervalMs < minIntervalMs) return false
        if (items.size >= maxActive && !items.containsKey(id)) return false
        items[id] = Reminder(id, title, intervalMs, nowMs + intervalMs, repeat)
        return true
    }

    fun remove(id: String): Boolean = items.remove(id) != null

    /** المستحقات الآن مع سكوت ليلي: المستحق خلال الفترة الهادئة يُؤجل لصباحها. */
    fun dueAt(nowMs: Long): List<Reminder> {
        val out = mutableListOf<Reminder>()
        for ((_, r) in items) {
            if (r.nextAtMs > nowMs) continue
            val next = if (isQuietAt(r.nextAtMs)) nextQuietEnd(r.nextAtMs) else r.nextAtMs
            out.add(r.copy(nextAtMs = next))
        }
        return out
    }

    /** إعادة جدولة بعد إظهار التذكير. */
    fun reschedule(id: String, atMs: Long): Boolean {
        val r = items[id] ?: return false
        if (!r.repeat) { items.remove(id); return true }
        items[id] = r.copy(nextAtMs = atMs + r.intervalMs)
        return true
    }

    fun isQuietAt(ms: Long): Boolean {
        val min = ((ms / 60_000) % 1440).toInt()
        return if (quietStartMin <= quietEndMin) min in quietStartMin..quietEndMin
        else min >= quietStartMin || min <= quietEndMin
    }

    private fun nextQuietEnd(ms: Long): Long {
        var t = ms
        while (isQuietAt(t)) t += 60_000
        return t
    }

    fun activeCount(): Int = items.size
}
