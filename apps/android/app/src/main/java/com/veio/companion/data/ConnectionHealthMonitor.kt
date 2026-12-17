package com.veio.companion.data

/**
 * مراقب صحة الاتصال بخادم VEIO المحلي (نظام #21 — communication_manager).
 *
 * قاطع دارة بثلاث حالات يحمي رفيق Android من كشط خادم متعطل أو شبكة فاقدة:
 * - CLOSED: الحالة الطبيعية؛ تُرسل الطلبات وتُغذّى النافذة المنزلقة بالنتائج.
 * - OPEN: بعد تجاوز عتبة الفشل؛ تُرفض الطلبات fail-closed حتى انقضاء فترة
 *   تبريد صريحة (بلا عدّاد زمني خفي — الزمن يُحقن).
 * - HALF_OPEN: بعد التبريد؛ يمر طلب واحد اختباري (probe)، ونجاحه يعيد CLOSED
 *   وفشله يعيد OPEN بفترة تبريد مضاعفة حتى سقف.
 *
 * النافذة المنزلقة عددية (آخر windowSize نتيجة) وتحتاج قياسًا زمنيًا؟ لا:
 * النافذة زمنية منطقية عبر علامة الزمن المحقون (nowMs) لتجنب جدران الحائط
 * في الاختبارات، والقرارات كلهها دالة نقية في الحالة.
 *
 * أمان: لا شبكة هنا إطلاقًا — هذا نموذج قرار نقّي تستدعيه طبقة الشبكة قبل
 * كل طلب، وتعطيه النتيجة بعده. لا يقرأ ملفات ولا أذونات ولا معرفات أجهزة.
 */
class ConnectionHealthMonitor(
    private val config: Config = Config(),
    private val clock: () -> Long = { System.currentTimeMillis() }
) {
    data class Config(
        /** حجم النافذة المنزلقة (عدد النتائج الأخيرة المؤثرة). */
        val windowSize: Int = 20,
        /** عدد الفشل داخل النافذة الذي يفتح الدارة. */
        val failureThreshold: Int = 5,
        /** نسبة الفشل البديلة (إن تجاوزها داخل النافذة الكاملة تُفتح الدارة). */
        val failureRatio: Double = 0.5,
        /** مدة التبريد الأولى بعد الفتح (ملي ثانية). */
        val cooldownMs: Long = 30_000L,
        /** سقف التبريد بعد فشل البروب المتكرر (تراجع أُسّي). */
        val maxCooldownMs: Long = 5 * 60_000L,
        /** صلاحية نجاح واحد داخل النافذة قبل أن يفقد وقوده (ملي ثانية). */
        val successTtlMs: Long = 60_000L
    ) {
        init {
            require(windowSize > 0) { "حجم النافذة يجب أن يكون موجبًا" }
            require(failureThreshold > 0) { "عتبة الفشل يجب أن تكون موجبة" }
            require(failureRatio > 0.0 && failureRatio < 1.0) { "نسبة الفشل بين 0 و 1 حصريًا" }
            require(cooldownMs > 0) { "التبريد يجب أن يكون موجبًا" }
            require(maxCooldownMs >= cooldownMs) { "سقف التبريد لا يقل عن التبريد الأولي" }
        }
    }

    enum class State { CLOSED, OPEN, HALF_OPEN }

    sealed class Verdict {
        /** اسمح بالطلب (في CLOSED أو بروب HALF_OPEN). */
        object Allow : Verdict()
        /** ارفض محليًا قبل أي I/O — مع مدة الانتظار المقترحة. */
        data class Reject(val retryAfterMs: Long, val state: State) : Verdict()
    }

    private sealed class Cell {
        abstract val atMs: Long
        data class Success(override val atMs: Long) : Cell()
        data class Failure(override val atMs: Long) : Cell()
    }

    private val window = ArrayDeque<Cell>()
    private var state: State = State.CLOSED
    private var openedAtMs: Long = 0L
    private var currentCooldownMs: Long = config.cooldownMs
    private var probeInFlight: Boolean = false

    @Synchronized
    fun current(): State = effectiveState(clock())

    /** قرار ما قبل الطلب: هل يجوز إرسال طلب جديد الآن؟ */
    @Synchronized
    fun permit(): Verdict {
        val now = clock()
        return when (effectiveState(now)) {
            State.CLOSED -> Verdict.Allow
            State.HALF_OPEN -> if (probeInFlight) {
                Verdict.Reject(config.cooldownMs / 4, State.HALF_OPEN)
            } else {
                probeInFlight = true
                Verdict.Allow
            }
            State.OPEN -> Verdict.Reject(cooldownRemainingMs(now), State.OPEN)
        }
    }

    /** تسجيل نجاح الطلب. */
    @Synchronized
    fun recordSuccess() {
        val now = clock()
        when (effectiveState(now)) {
            State.HALF_OPEN -> {
                // البروب الناجح يغلق الدارة ويصفّر كل شيء.
                state = State.CLOSED
                probeInFlight = false
                currentCooldownMs = config.cooldownMs
                window.clear()
            }
            State.CLOSED -> {
                window.addLast(Cell.Success(now))
                trimWindow(now)
            }
            State.OPEN -> { /* نجاح متأخر خارج البروب لا يغيّر حالة مفتوحة. */ }
        }
    }

    /** تسجيل فشل الطلب (خطأ شبكة/توقيت/خادم 5xx). */
    @Synchronized
    fun recordFailure() {
        val now = clock()
        when (effectiveState(now)) {
            State.HALF_OPEN -> reopen(now, doubled = true)
            State.CLOSED -> {
                window.addLast(Cell.Failure(now))
                trimWindow(now)
                if (shouldOpen()) open(now)
            }
            State.OPEN -> { /* فشل متأخر لا يضاعف التبريد إلا عبر البروب. */ }
        }
    }

    /** لقطة تشخيصية بلا سلوك. */
    @Synchronized
    fun snapshot(): Snapshot {
        val now = clock()
        val failures = window.count { it is Cell.Failure }
        val valid = window.size
        return Snapshot(
            state = effectiveState(now),
            windowSize = valid,
            failuresInWindow = failures,
            successRatio = if (valid == 0) 1.0 else (valid - failures).toDouble() / valid,
            cooldownRemainingMs = if (state == State.OPEN) cooldownRemainingMs(now) else 0L,
            currentCooldownMs = currentCooldownMs
        )
    }

    data class Snapshot(
        val state: State,
        val windowSize: Int,
        val failuresInWindow: Int,
        val successRatio: Double,
        val cooldownRemainingMs: Long,
        val currentCooldownMs: Long
    )

    // ---------- الداخلية ----------

    private fun effectiveState(now: Long): State {
        if (state == State.OPEN && cooldownRemainingMs(now) <= 0L) {
            state = State.HALF_OPEN
            probeInFlight = false
        }
        return state
    }

    private fun cooldownRemainingMs(now: Long): Long {
        val elapsed = now - openedAtMs
        return if (elapsed >= currentCooldownMs) 0L else currentCooldownMs - elapsed
    }

    private fun open(now: Long) {
        state = State.OPEN
        openedAtMs = now
        probeInFlight = false
    }

    private fun reopen(now: Long, doubled: Boolean) {
        probeInFlight = false
        if (doubled) {
            currentCooldownMs = minOf(currentCooldownMs * 2, config.maxCooldownMs)
        }
        open(now)
    }

    private fun shouldOpen(): Boolean {
        val failures = window.count { it is Cell.Failure }
        if (failures >= config.failureThreshold) return true
        // النسبة تُحتسب فقط عندما تمتلئ النافذة كاملة (تجنب فتح مبكر على 2/3 عينات).
        if (window.size >= config.windowSize) {
            val ratio = failures.toDouble() / window.size
            if (ratio >= config.failureRatio) return true
        }
        return false
    }

    private fun trimWindow(now: Long) {
        while (window.size > config.windowSize) window.removeFirst()
        // النجاحات القديمة تفقد وقودها: النجاح بعمر أطول من TTL لا يعوّض الفشل.
        while (window.isNotEmpty() && now - window.first().atMs > config.successTtlMs * 10) {
            window.removeFirst()
        }
    }
}
