package com.veio.companion.data

/**
 * مخزن جلسات الشات المحلي للرفيق (نظام #21).
 *
 * الرسائل التي يكتبها/يستقبلها الرفيق تحتاج ذاكرة محلية تعمل بلا شبكة:
 * حالة إرسال صريحة لكل رسالة، بحث نصي سريع، وحد صارم للذاكرة (LRU بسعة
 * cap) حتى لا تنفخ التطبيق. لا حفظ دائم هنا — الطبقة العليا تسلسل عبر
 * UploadQueuePersistence إن أرادت، وهذا الصف نموذج حالة نقي.
 *
 * الخصوصية: كل البيانات في الذاكرة داخل التطبيق، ولا يخرج منها شيء إلى
 * أي سجل تشخيصي (DeviceEventsJournal يسجل الأحداث فقط بلا نصوص رسائل).
 */
class ChatSessionStore(
    private val capacity: Int = 500
) {
    companion object {
        const val MAX_TEXT_CHARS = 4000
    }

    init {
        require(capacity in 50..5000) { "سعة الجلسة بين 50 و 5000" }
    }

    enum class Direction { OUTGOING, INCOMING }

    enum class MessageState { SENDING, SENT, FAILED, READ }

    data class Message(
        val id: String,
        val direction: Direction,
        val text: String,
        val atMs: Long,
        val state: MessageState,
        val attachmentCount: Int = 0
    )

    private val messages = ArrayDeque<Message>()
    private var counter = 0L

    /** إضافة رسالة صادرة (تُحفظ بحالة SENDING حتى تأكيد الخادم). */
    @Synchronized
    fun addOutgoing(text: String, atMs: Long, attachmentCount: Int = 0): Message {
        val clean = text.trim()
        require(clean.isNotEmpty()) { "نص الرسالة غير فارغ" }
        require(clean.length <= MAX_TEXT_CHARS) { "نص الرسالة ≤ 4000 حرفًا (مطابق MAX_TEXT)" }
        require(attachmentCount >= 0 && attachmentCount <= 4) { "عدد المرفقات بين 0 و 4" }
        return add(Message(nextId(), Direction.OUTGOING, clean, atMs, MessageState.SENDING, attachmentCount))
    }

    /** إضافة رسالة واردة من LUNA (تُحفظ SENT فورًا). */
    @Synchronized
    fun addIncoming(text: String, atMs: Long): Message {
        val clean = text.trim()
        require(clean.isNotEmpty()) { "نص الرسالة غير فارغ" }
        require(clean.length <= MAX_TEXT_CHARS) { "نص الرسالة ≤ 4000 حرفًا" }
        return add(Message(nextId(), Direction.INCOMING, clean, atMs, MessageState.SENT))
    }

    /** تأكيد إرسال (بعد 200 من الخادم). */
    @Synchronized
    fun markSent(id: String): Message = transition(id, MessageState.SENT, setOf(MessageState.SENDING))

    /** فشل إرسال (بعد استثناء شبكة/توقيت). */
    @Synchronized
    fun markFailed(id: String): Message = transition(id, MessageState.FAILED, setOf(MessageState.SENDING))

    /** قراءة الطرف الآخر للرسالة (رد وصل). */
    @Synchronized
    fun markRead(id: String): Message = transition(id, MessageState.READ, setOf(MessageState.SENT, MessageState.READ))

    /** آخر الرسائل (الأحدث آخرًا) بحد — للعرض في الشاشة. */
    @Synchronized
    fun recent(limit: Int = 50): List<Message> {
        val bounded = limit.coerceIn(1, capacity)
        return messages.takeLast(bounded).map { it.copy() }
    }

    /** الرسائل الفاشلة (إعادة محاولة الطابور). */
    @Synchronized
    fun failed(): List<Message> = messages.filter { it.state == MessageState.FAILED }.map { it.copy() }

    /** بحث نصي حرفي (بلا فهرس) — كافٍ لحدود السعة. */
    @Synchronized
    fun search(query: String, limit: Int = 20): List<Message> {
        val needle = query.trim()
        if (needle.isEmpty()) return emptyList()
        return messages.filter { needle in it.text }.takeLast(limit.coerceIn(1, 100)).map { it.copy() }
    }

    @Synchronized
    fun size(): Int = messages.size

    @Synchronized
    fun clear() = messages.clear()

    // ---------- الداخلية ----------

    private fun add(message: Message): Message {
        messages.addLast(message)
        while (messages.size > capacity) messages.removeFirst()
        return message.copy()
    }

    private fun transition(id: String, to: MessageState, allowedFrom: Set<MessageState>): Message {
        val index = messages.indexOfFirst { it.id == id }
        if (index < 0) throw IllegalArgumentException("لا توجد رسالة بهذا المعرف.")
        val current = messages[index]
        if (current.state !in allowedFrom) {
            throw IllegalStateException("انتقال حالة غير مسموح: " + current.state.name + " → " + to.name)
        }
        val updated = current.copy(state = to)
        messages[index] = updated
        return updated.copy()
    }

    private fun nextId(): String {
        counter += 1
        return "msg-" + counter
    }
}
