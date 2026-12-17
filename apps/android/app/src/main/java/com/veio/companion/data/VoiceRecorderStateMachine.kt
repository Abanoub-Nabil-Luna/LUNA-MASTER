package com.veio.companion.data

/**
 * آلة حالة تسجيل الرسالة الصوتية (نظام #21) — نقية بلا MediaRecorder ولا
 * أذونات Android: تستقبل الأحداث، تقرر الانتقالات، وتصدر أوامر صريحة
 * للمستضيف (يبدئ/يوقف المسجل الفعلي على الجهاز). حدود الخادم مطبقة هنا:
 * حد أقصى 10 دقائق (MAX_VOICE_MS) يوقف التسجيل آليًا، ولا يبدأ تسجيل
 * من غير حالة خاملة، وانقطاع إذن الميكروفون أثناء التسجيل يوقفه فورًا.
 * لا يملك هذا الصنف أي بايتات صوت؛ المستضيف يقرأ من مسجله ويستدعي
 * AttachmentUploadChecks.prepareVoice للتجهيز.
 */
enum class VoiceRecorderState { IDLE, RECORDING, READY }

sealed class VoiceRecorderEffect {
    object StartRecorder : VoiceRecorderEffect()
    object StopRecorder : VoiceRecorderEffect()
    data class ShowError(val message: String) : VoiceRecorderEffect()
}

data class VoiceRecording(
    val durationMs: Long,
    val mime: String = "audio/ogg"
)

data class VoiceRecorderOutcome(
    val effects: List<VoiceRecorderEffect> = emptyList(),
    val recording: VoiceRecording? = null
)

class VoiceRecorderStateMachine(
    private val maxDurationMs: Long = MAX_DURATION_MS,
    private val nowMs: () -> Long = { System.currentTimeMillis() }
) {
    companion object {
        const val MAX_DURATION_MS = 10L * 60 * 1000
    }

    init {
        require(maxDurationMs > 0L) { "المدة القصوى يجب أن تكون موجبة." }
    }

    var state: VoiceRecorderState = VoiceRecorderState.IDLE
        private set

    private var startedAtMs: Long = 0L

    val isRecording: Boolean
        get() = state == VoiceRecorderState.RECORDING

    /** المدة المنقضية داخل التسجيل (مقصوصة عند الحد) — صفر خارج التسجيل. */
    fun elapsedMs(): Long {
        if (state != VoiceRecorderState.RECORDING) return 0L
        return clampDuration(nowMs() - startedAtMs)
    }

    fun start(): VoiceRecorderOutcome {
        return when (state) {
            VoiceRecorderState.RECORDING -> VoiceRecorderOutcome(
                effects = listOf(VoiceRecorderEffect.ShowError("التسجيل جارٍ بالفعل."))
            )
            else -> {
                state = VoiceRecorderState.RECORDING
                startedAtMs = nowMs()
                VoiceRecorderOutcome(effects = listOf(VoiceRecorderEffect.StartRecorder))
            }
        }
    }

    /** نداء دوري من المستضيف: يوقف آليًا عند تجاوز الحد الأقصى. */
    fun tick(): VoiceRecorderOutcome {
        if (state != VoiceRecorderState.RECORDING) return VoiceRecorderOutcome()
        if (nowMs() - startedAtMs >= maxDurationMs) {
            return finish(maxDurationMs)
        }
        return VoiceRecorderOutcome()
    }

    /** إيقاف يدوي من المستخدم: يعيد التسجيل الجاهز للإرسال. */
    fun stop(): VoiceRecorderOutcome {
        if (state != VoiceRecorderState.RECORDING) {
            return VoiceRecorderOutcome(
                effects = listOf(VoiceRecorderEffect.ShowError("لا يوجد تسجيل جارٍ."))
            )
        }
        return finish(clampDuration(nowMs() - startedAtMs))
    }

    /** إلغاء: يرمي ما سُجل ولا يعيد شيئًا. */
    fun discard(): VoiceRecorderOutcome {
        return when (state) {
            VoiceRecorderState.RECORDING -> {
                state = VoiceRecorderState.IDLE
                startedAtMs = 0L
                VoiceRecorderOutcome(effects = listOf(VoiceRecorderEffect.StopRecorder))
            }
            VoiceRecorderState.READY -> {
                state = VoiceRecorderState.IDLE
                VoiceRecorderOutcome()
            }
            VoiceRecorderState.IDLE -> VoiceRecorderOutcome()
        }
    }

    /** انقطاع/تحديث إذن الميكروفون — أثناء التسجيل يوقف فورًا. */
    fun onMicPermission(granted: Boolean): VoiceRecorderOutcome {
        if (granted) return VoiceRecorderOutcome()
        return if (state == VoiceRecorderState.RECORDING) {
            val outcome = finish(0L)
            VoiceRecorderOutcome(
                effects = outcome.effects + VoiceRecorderEffect.ShowError("إذن الميكروفون انتهى؛ توقف التسجيل."),
                recording = null
            )
        } else {
            VoiceRecorderOutcome(
                effects = listOf(VoiceRecorderEffect.ShowError("التسجيل الصوتي يحتاج إذن الميكروفون."))
            )
        }
    }

    private fun finish(durationMs: Long): VoiceRecorderOutcome {
        val recording = VoiceRecording(durationMs = durationMs)
        state = VoiceRecorderState.READY
        startedAtMs = 0L
        return VoiceRecorderOutcome(
            effects = listOf(VoiceRecorderEffect.StopRecorder),
            recording = recording
        )
    }

    private fun clampDuration(value: Long): Long = value.coerceIn(0L, maxDurationMs)
}
