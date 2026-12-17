package com.veio.companion.data

/**
 * آلة حالات «اضغط مطولًا للتسجيل»: سكون ← تجهيز ← تسجيل،
 * ثم إرسال أو إلغاء (سحب لمنطقة الإلغاء) أو قفل (سحب لأعلى).
 * كل الحدود والزمن تُمرر من الخارج — آلة خالصة قابلة للاختبار.
 */
class RecordGestureModel(
    private val armMillis: Long = 150,
    private val lockSlideMillis: Long = 1_000
) {
    enum class State { IDLE, ARMING, RECORDING, CANCELLED, SENT, LOCKED }

    init {
        require(armMillis >= 0 && lockSlideMillis >= 0) { "حدود غير سالبة" }
    }

    var state: State = State.IDLE
        private set

    private var pressStart = -1L

    /** بدء الضغط. */
    fun onPressDown(nowMillis: Long): State {
        require(nowMillis >= 0) { "زمن سالب" }
        pressStart = nowMillis
        state = State.ARMING
        return state
    }

    /** سحب الإصبع أثناء الضغط: موضع نسبة أفقية/رأسية. */
    fun onDrag(nowMillis: Long, verticalRatio: Double, horizontalRatio: Double): State {
        require(verticalRatio >= 0.0 && horizontalRatio >= 0.0) { "نسب سالبة" }
        if (state != State.ARMING && state != State.RECORDING) return state
        state = when {
            verticalRatio > 1.0 -> State.LOCKED
            horizontalRatio > 1.0 -> State.CANCELLED
            nowMillis - pressStart >= armMillis + lockSlideMillis -> State.RECORDING
            else -> state
        }
        return state
    }

    /** رفع الإصبع: إرسال إن كان يسجل، أو إلغاء إن لم يكتمل التجهيز. */
    fun onPressUp(nowMillis: Long): State {
        require(nowMillis >= 0) { "زمن سالب" }
        state = when (state) {
            State.RECORDING -> State.SENT
            State.ARMING -> State.CANCELLED
            State.LOCKED -> State.LOCKED // مقفل: الرفع لا يرسل
            else -> State.IDLE
        }
        if (state == State.SENT || state == State.CANCELLED) pressStart = -1L
        return state
    }

    /** إرسال صريح بعد القفل (زر إرسال في الوضع المقفل). */
    fun sendFromLock(): State {
        if (state != State.LOCKED) return state
        state = State.SENT
        pressStart = -1L
        return state
    }

    /** عودة إلى السكون بعد أي نهاية (إرسال/إلغاء). */
    fun settle(): State {
        if (state == State.SENT || state == State.CANCELLED) state = State.IDLE
        return state
    }

    /** هل يجب عرض مؤشر الموجة الآن؟ */
    fun showWaveform(): Boolean = state == State.RECORDING || state == State.LOCKED

    /** هل منطقة الإلغاء نشطة؟ (يسجل ويسحب يسارًا) */
    fun cancelZoneActive(): Boolean =
        (state == State.RECORDING || state == State.ARMING)
}
