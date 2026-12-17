package com.veio.companion.data

/**
 * طابور النسخ الصوتي المحلي: مسودات صوتية بانتظار تحويلها نصًا (محليًا،
 * بلا خدمة سحابية). كل عنصر له حالة مغلقة وعناية بالفشل والدوران.
 */
class VoiceTranscriptionQueue(
    private val maxEntries: Int = 50
) {
    enum class Status { PENDING, DONE, FAILED }

    data class Entry(
        val id: String,
        val draftName: String,
        val durationMs: Long,
        val status: Status,
        val transcriptChars: Int = 0,
        val failureReason: String? = null
    )

    private val entries = LinkedHashMap<String, Entry>()

    /** يضيف مسودة للطابور: رفض البطيئة جدًا (>10 دقائق مطابق للخادم) والمكررة. */
    fun enqueue(id: String, draftName: String, durationMs: Long): String? {
        if (durationMs > 600_000L) return "المسودة أطول من الحد (10 دقائق)"
        if (durationMs <= 0) return "مدة غير صالحة"
        if (id in entries) return "عنصر مكرر"
        entries[id] = Entry(id, draftName, durationMs, Status.PENDING)
        trim()
        return null
    }

    fun markDone(id: String, transcriptChars: Int): Boolean {
        val e = entries[id] ?: return false
        if (e.status != Status.PENDING) return false
        entries[id] = e.copy(status = Status.DONE, transcriptChars = transcriptChars)
        return true
    }

    fun markFailed(id: String, reason: String): Boolean {
        val e = entries[id] ?: return false
        if (e.status != Status.PENDING) return false
        entries[id] = e.copy(status = Status.FAILED, failureReason = reason.take(200))
        return true
    }

    fun pending(): List<Entry> = entries.values.filter { it.status == Status.PENDING }

    fun done(): List<Entry> = entries.values.filter { it.status == Status.DONE }

    fun failed(): List<Entry> = entries.values.filter { it.status == Status.FAILED }

    fun all(): List<Entry> = entries.values.toList()

    fun size(): Int = entries.size

    /** إعادة جدولة الفاشلة: تعيدها PENDING (بحد محاولات غير متتبع هنا عمدًا — الميزانية أعلى). */
    fun retryFailed(): Int {
        var n = 0
        for ((k, e) in entries) {
            if (e.status == Status.FAILED) {
                entries[k] = e.copy(status = Status.PENDING, failureReason = null)
                n++
            }
        }
        return n
    }

    /** مسح المكتمل: يحفظ الطابور صغيرًا. */
    fun clearDone(): Int {
        val before = entries.size
        entries.values.removeAll { it.status == Status.DONE }
        return before - entries.size
    }

    private fun trim() {
        while (entries.size > maxEntries) {
            // أهجر أقدم مكتمل، وإلا أقدم PENDING.
            val oldestDone = entries.entries.firstOrNull { it.value.status == Status.DONE }
            val victim = oldestDone?.key ?: entries.keys.first()
            entries.remove(victim)
        }
    }
}
