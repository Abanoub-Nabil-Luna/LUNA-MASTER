package com.veio.companion.data

/**
 * مدير مسودات الرسائل الصوتية (نظام #21).
 *
 * بين انتهاء التسجيل ونجاح الرفع للمسار /v1/voice قد يغلق المستخدم الشاشة
 * أو تنقطع الشبكة. هذا الصف يحفظ المسودة في الذاكرة بحالة صريحة، ويطبق
 * القواعد ذاتها التي يطبقها الخادم (حد 10 دقائق مطابق MAX_VOICE_MS)،
 * ويسمح بجولة واحدة فقط من "جاهز → مرفوع" (لمنع رفع مزدوج)، مع سجل
 * مسودات محدود (LRU بسعة cap) يطرد الأقدم.
 *
 * لا ملفات ولا شبكة: البايتات الفعلية تبقى عند طبقة التسجيل؛ هنا الهوية
 * والحالة والحدود. كل رسالة رفض عربية واضحة.
 */
class VoiceDraftManager(
    private val config: Config = Config()
) {
    data class Config(
        /** أقصى مدة رسالة صوتية — مطابق لثابت الخادم MAX_VOICE_MS. */
        val maxDurationMs: Long = 10 * 60 * 1000L,
        /** أقصى حجم خام قبل base64 (مطابق MAX_VOICE_B64 بعد فك الترميز). */
        val maxRawBytes: Long = 4L * 1024 * 1024,
        /** أقصى عدد مسودات محفوظة. */
        val capacity: Int = 8
    ) {
        init {
            require(maxDurationMs > 0) { "أقصى مدة موجبة" }
            require(maxRawBytes > 0) { "أقصى حجم موجب" }
            require(capacity > 0) { "سعة موجبة" }
        }
    }

    enum class DraftState { RECORDING, READY, UPLOADED, CANCELLED }

    data class Draft(
        val id: String,
        val durationMs: Long,
        val sizeBytes: Long,
        val mime: String,
        val state: DraftState,
        val createdAtMs: Long
    )

    private val drafts = LinkedHashMap<String, Draft>()
    private var counter = 0L

    /**
     * بدء مسودة تسجيل. يعيد معرفها.
     */
    @Synchronized
    fun start(nowMs: Long): String {
        counter += 1
        val id = "draft-" + counter
        drafts[id] = Draft(
            id = id,
            durationMs = 0L,
            sizeBytes = 0L,
            mime = "audio/ogg",
            state = DraftState.RECORDING,
            createdAtMs = nowMs
        )
        evictOverflow()
        return id
    }

    /** إنهاء التسجيل: مسودة تنتقل من RECORDING إلى READY بقيمها النهائية. */
    @Synchronized
    fun finish(id: String, durationMs: Long, sizeBytes: Long, mime: String): Draft {
        val draft = requireExisting(id)
        if (draft.state != DraftState.RECORDING) {
            throw IllegalStateException("لا يمكن إنهاء مسودة ليست قيد التسجيل.")
        }
        if (durationMs <= 0) throw IllegalArgumentException("مدة التسجيل يجب أن تكون موجبة.")
        if (durationMs > config.maxDurationMs) {
            throw IllegalArgumentException("الرسالة الصوتية أطول من 10 دقائق.")
        }
        if (sizeBytes <= 0) throw IllegalArgumentException("حجم التسجيل يجب أن يكون موجبًا.")
        if (sizeBytes > config.maxRawBytes) {
            throw IllegalArgumentException("حجم الرسالة الصوتية يتجاوز 4 ميجابايت.")
        }
        val cleanMime = mime.trim().lowercase()
        if (cleanMime !in setOf("audio/ogg", "audio/mp4", "audio/mpeg", "audio/webm")) {
            throw IllegalArgumentException("نوع الصوت غير مدعوم.")
        }
        val updated = draft.copy(durationMs = durationMs, sizeBytes = sizeBytes, mime = cleanMime, state = DraftState.READY)
        drafts[id] = updated
        return updated
    }

    /** تعليم مسودة جاهزة كمرفوعة — مرة واحدة فقط. */
    @Synchronized
    fun markUploaded(id: String): Draft {
        val draft = requireExisting(id)
        if (draft.state != DraftState.READY) {
            throw IllegalStateException("الرفع مسموح فقط من حالة جاهز.")
        }
        val updated = draft.copy(state = DraftState.UPLOADED)
        drafts[id] = updated
        return updated
    }

    /** إلغاء مسودة (أثناء التسجيل أو بعد الجاهزية قبل الرفع). */
    @Synchronized
    fun cancel(id: String): Draft {
        val draft = requireExisting(id)
        if (draft.state == DraftState.UPLOADED) {
            throw IllegalStateException("لا يُلغى ما رُفع بالفعل.")
        }
        val updated = draft.copy(state = DraftState.CANCELLED)
        drafts[id] = updated
        return updated
    }

    @Synchronized
    fun get(id: String): Draft? = drafts[id]?.let { Draft(it.id, it.durationMs, it.sizeBytes, it.mime, it.state, it.createdAtMs) }

    /** المسودات الجاهزة للرفع (الأحدث أولًا). */
    @Synchronized
    fun ready(): List<Draft> =
        drafts.values.filter { it.state == DraftState.READY }.sortedByDescending { it.createdAtMs }

    /** عدد المسودات الحية (غير الملغاة والمرفوعة تُعد تاريخًا). */
    @Synchronized
    fun liveCount(): Int = drafts.values.count { it.state == DraftState.RECORDING || it.state == DraftState.READY }

    @Synchronized
    fun size(): Int = drafts.size

    private fun requireExisting(id: String): Draft =
        drafts[id] ?: throw IllegalArgumentException("لا توجد مسودة بهذا المعرف.")

    private fun evictOverflow() {
        while (drafts.size > config.capacity) {
            val oldest = drafts.entries.minByOrNull { it.value.createdAtMs } ?: return
            drafts.remove(oldest.key)
        }
    }
}
