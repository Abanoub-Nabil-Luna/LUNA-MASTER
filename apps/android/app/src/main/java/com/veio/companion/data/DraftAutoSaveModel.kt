package com.veio.companion.data

/**
 * الحفظ التلقائي للمسودة: بعد سكون الكتابة مددة معينة تُحفظ
 * المسودة مرة واحدة. القرار مغلق والوقت يُمرر من الخارج —
 * لا مؤقتات حقيقية داخل النموذج.
 */
class DraftAutoSaveModel(
    private val debounceMillis: Long = 1_500L,
    private val maxDraftChars: Int = 20_000
) {
    enum class State { IDLE, TYPING, PENDING_SAVE, SAVED }

    var state: State = State.IDLE
        private set

    private var lastKeystrokeAt: Long = 0L
    private var lastSavedAt: Long = 0L
    private var savedLength: Int = 0

    init {
        require(debounceMillis >= 0L) { "زمن السكون سالب" }
        require(maxDraftChars > 0) { "حد المسودة غير موجب" }
    }

    /** ضغطة مفتاح جديدة: يعيد إلى وضع الكتابة ويعيد جدولة الحفظ. */
    fun onKeystroke(nowMillis: Long, draftLength: Int): State {
        require(nowMillis >= 0L) { "زمن سالب" }
        require(draftLength >= 0) { "طول مسود سالب" }
        lastKeystrokeAt = nowMillis
        state = if (draftLength > maxDraftChars) State.IDLE else State.TYPING
        return state
    }

    /** هل حان موعد الحفظ؟ (سكون كافٍ + طول ضمن الحد + تغيّر عن آخر حفظ) */
    fun shouldSaveNow(nowMillis: Long, draftLength: Int): Boolean {
        if (state != State.TYPING) return false
        if (draftLength > maxDraftChars) return false
        if (draftLength == savedLength && lastSavedAt >= lastKeystrokeAt) return false
        return nowMillis - lastKeystrokeAt >= debounceMillis
    }

    /** تسجيل عملية حفظ ناجحة. */
    fun onSaved(nowMillis: Long, draftLength: Int): State {
        lastSavedAt = nowMillis
        savedLength = draftLength
        state = State.SAVED
        return state
    }

    /** تجاوز المسودة يدويًا: مسح الحالة دون حفظ. */
    fun onCleared(nowMillis: Long): State {
        lastKeystrokeAt = nowMillis
        savedLength = 0
        state = State.IDLE
        return state
    }

    /** النص القصير للعرض أسفل حقل الإدخال. */
    fun statusText(draftLength: Int): String = when (state) {
        State.IDLE -> "لا مسودة"
        State.TYPING -> "يكتب…"
        State.PENDING_SAVE -> "سيُحفظ تلقائيًا"
        State.SAVED -> if (draftLength == 0) "فارغة" else "حُفظت المسودة"
    }
}
