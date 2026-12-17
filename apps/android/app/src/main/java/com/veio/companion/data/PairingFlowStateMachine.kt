package com.veio.companion.data

/** حالات تدفق الاقتران (نظام #21). */
enum class PairingState { ENTER_CODE, AWAITING_RESULT, PAIRED, COOLDOWN }

/** أوامر صريحة للمستضيف (واجهة/شبكة) — الآلة نفسها بلا IO. */
sealed class PairingEffect {
    data class SubmitCode(val normalizedCode: String) : PairingEffect()
    data class ShowError(val message: String) : PairingEffect()
    object ResetForm : PairingEffect()
}

data class PairingOutcome(
    val effects: List<PairingEffect> = emptyList(),
    val material: SigningMaterial? = null
)

/**
 * آلة حالة اقتران جهاز جديد (نظام #21 + نظام #6): تطبّق أبجدية الخادم
 * (6 حروف بلا O/0/I/1)، وترتيب الانتقالات الصارم، وهدوء إلزامي بعد رفض
 * 429 (محاولات كثيرة) قبل السماح بإعادة المحاولة، وتُسلّم مادة التوقيع
 * مرة واحدة عند النجاح لبناء RequestSigner. بلا شبكة ولا IO.
 */
class PairingFlowStateMachine(
    private val cooldownMs: Long = 30_000L,
    private val nowMs: () -> Long = { System.currentTimeMillis() }
) {
    init {
        require(cooldownMs >= 0L) { "مدة الهدوء لا تكون سالبة." }
    }

    var state: PairingState = PairingState.ENTER_CODE
        private set

    private var cooldownUntilMs: Long = 0L

    /** إرسال رمز: يطبّع ثم ينتقل لانتظار النتيجة، أو يرفض برسالة عربية. */
    fun submit(raw: String): PairingOutcome {
        if (state == PairingState.AWAITING_RESULT) {
            return error("انتظار نتيجة الاقتران جارٍ بالفعل.")
        }
        if (state == PairingState.PAIRED) {
            return error("الجهاز مقترن بالفعل.")
        }
        if (state == PairingState.COOLDOWN && nowMs() < cooldownUntilMs) {
            return error("محاولات كثيرة؛ انتظر قليلًا قبل إعادة المحاولة.")
        }
        val code = normalizePairCode(raw)
        if (!isValidCode(code)) {
            return error("الرمز غير صالح: 6 حروف من أبجدية الاقتران وبلا O/0/I/1.")
        }
        state = PairingState.AWAITING_RESULT
        return PairingOutcome(effects = listOf(PairingEffect.SubmitCode(code)))
    }

    /** نجاح من الخادم: يسلّم مادة التوقيع مرة واحدة وينتقل إلى PAIRED. */
    fun onSuccess(keyId: String, key: String): PairingOutcome {
        if (state != PairingState.AWAITING_RESULT) return PairingOutcome()
        if (keyId.isBlank() || key.isBlank()) {
            state = PairingState.ENTER_CODE
            return PairingOutcome(effects = listOf(PairingEffect.ShowError("استجابة اقتران ناقصة؛ حاول مجددًا."), PairingEffect.ResetForm))
        }
        state = PairingState.PAIRED
        return PairingOutcome(material = SigningMaterial(keyId.trim(), key.trim()))
    }

    /** فشل من الخادم/الشبكة: 429 يفرض هدوءًا؛ غيره يعيد الحقل للإدخال. */
    fun onFailure(httpStatus: Int?): PairingOutcome {
        if (state != PairingState.AWAITING_RESULT) return PairingOutcome()
        return if (httpStatus != null && httpStatus == 429) {
            state = PairingState.COOLDOWN
            cooldownUntilMs = nowMs() + cooldownMs
            PairingOutcome(
                effects = listOf(
                    PairingEffect.ShowError("محاولات الاقتران كثيرة؛ انتظر قبل إعادة المحاولة."),
                    PairingEffect.ResetForm
                )
            )
        } else {
            state = PairingState.ENTER_CODE
            val reason = when (httpStatus) {
                400 -> "رمز الاقتران منتهي أو غير صحيح؛ اطلب رمزًا جديدًا من الكمبيوتر."
                403 -> "الاقتران مغلق من جهة الكمبيوتر."
                null -> "تعذر الوصول إلى خادم VEIO."
                else -> "فشل الاقتران (HTTP " + httpStatus + ")."
            }
            PairingOutcome(effects = listOf(PairingEffect.ShowError(reason), PairingEffect.ResetForm))
        }
    }

    /** إلغاء انتظار: يعيد الحقل للإدخال. */
    fun cancel(): PairingOutcome {
        if (state != PairingState.AWAITING_RESULT) return PairingOutcome()
        state = PairingState.ENTER_CODE
        return PairingOutcome(effects = listOf(PairingEffect.ResetForm))
    }

    /** لحظة جاهزية إعادة المحاولة بعد الهدوء — صفر إن لا هدوء ساري. */
    fun cooldownReadyAtMs(): Long = if (state == PairingState.COOLDOWN) cooldownUntilMs else 0L

    private fun error(message: String): PairingOutcome =
        PairingOutcome(effects = listOf(PairingEffect.ShowError(message)))

    companion object {
        const val SERVER_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        const val CODE_LENGTH = 6

        /** تطبيع رمز الاقتران: حالة كبيرة، إزالة الفواصل، وحذف محارف خارج الأبجدية. */
        fun normalizePairCode(raw: String): String {
            val cleaned = raw.uppercase().replace(Regex("[^A-Z0-9]"), "")
            return cleaned.filter { SERVER_ALPHABET.indexOf(it) >= 0 }
        }

        fun isValidCode(code: String): Boolean =
            code.length == CODE_LENGTH && code.all { SERVER_ALPHABET.indexOf(it) >= 0 }
    }
}
