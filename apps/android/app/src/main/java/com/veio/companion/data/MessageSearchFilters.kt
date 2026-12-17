package com.veio.companion.data

/**
 * مرشحات بحث الرسائل: نوع (نص/مرفق/صوت)، له مرفق، نطاق تاريخ،
 * غير مقروء. القرار مغلق لكل رسالة — بلا تعبيرات معقدة.
 */
class MessageSearchFilters {
    enum class KindFilter { ALL, TEXT, ATTACHMENT, VOICE }

    var kind: KindFilter = KindFilter.ALL
        private set
    var hasAttachmentOnly: Boolean = false
        private set
    var unreadOnly: Boolean = false
        private set
    private var fromMs: Long = 0
    private var toMs: Long = Long.MAX_VALUE

    fun setKind(k: KindFilter) { kind = k }
    fun setAttachmentOnly(v: Boolean) { hasAttachmentOnly = v }
    fun setUnreadOnly(v: Boolean) { unreadOnly = v }
    fun setDateRange(from: Long, to: Long): Boolean {
        if (from < 0 || to < from) return false
        fromMs = from
        toMs = to
        return true
    }

    data class Msg(val id: String, val isText: Boolean, val isVoice: Boolean, val attachmentCount: Int, val unread: Boolean, val atMs: Long)

    fun matches(m: Msg): Boolean {
        if (m.atMs < fromMs || m.atMs > toMs) return false
        if (unreadOnly && !m.unread) return false
        if (hasAttachmentOnly && m.attachmentCount == 0) return false
        return when (kind) {
            KindFilter.ALL -> true
            KindFilter.TEXT -> m.isText
            KindFilter.VOICE -> m.isVoice
            KindFilter.ATTACHMENT -> m.attachmentCount > 0
        }
    }

    fun apply(list: List<Msg>): List<Msg> = list.filter { matches(it) }

    fun reset() {
        kind = KindFilter.ALL
        hasAttachmentOnly = false
        unreadOnly = false
        fromMs = 0
        toMs = Long.MAX_VALUE
    }

    fun activeCount(): Int {
        var n = 0
        if (kind != KindFilter.ALL) n++
        if (hasAttachmentOnly) n++
        if (unreadOnly) n++
        if (fromMs > 0 || toMs != Long.MAX_VALUE) n++
        return n
    }
}
