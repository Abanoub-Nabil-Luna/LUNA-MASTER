package com.veio.companion.data

/**
 * بوابة مستوى الصوت (نظام #21).
 *
 * أثناء تسجيل رسالة صوتية يحتاج الرفيق مؤشر مستوى لطيفًا وكشف صمت ذاتيًا
 * (لإيقاف التسجيل تلقائيًا عندما يترك المستخدم زر التسجيل نصف مضغوط).
 * هنا النمذجة النقية: عينات PCM كأعداد صحيحة → مستوى 0..100 عبر RMS
 * بقياس dB مبسط، وعتبة كتم، وعدّاد إطارات صامتة متتالية لقرار التوقف.
 *
 * لا صوت حقيقي ولا أذونات هنا: طبقة التسجيل تمرر الإطارات، وهذا الصف
 * يقرر فقط. الزمن غير معني — العد بالإطارات.
 */
class VoiceLevelGate(
    private val config: Config = Config()
) {
    data class Config(
        /** عتبة الصمت على مقياس 0..100. */
        val silenceLevel: Int = 8,
        /** عدد الإطارات الصامتة المتتالية (بمعدل 50ms) قبل قرار التوقف. */
        val autoStopFrames: Int = 40,
        /** سقف قيمة إطار مفرد قبل القص (حماية من قفزات عشوائية). */
        val frameClamp: Int = 100,
        /** تسريع/تباطؤ المقياس: مستوى RMS dB يُحوَّل بميل هذا المعامل. */
        val dbScale: Double = 2.2
    ) {
        init {
            require(silenceLevel in 0..100) { "عتبة الصمت بين 0 و 100" }
            require(autoStopFrames > 0) { "عدد إطارات التوقف موجب" }
            require(frameClamp in 1..100) { "سقف الإطار بين 1 و 100" }
            require(dbScale > 0.0) { "مقياس dB موجب" }
        }
    }

    /** مستوى إطار واحد (0..100) من عينات PCM موقّعة. */
    fun frameLevel(samples: IntArray): Int {
        if (samples.isEmpty()) return 0
        var sumSquares = 0.0
        for (sample in samples) {
            val s = sample.toDouble()
            sumSquares += s * s
        }
        val rms = Math.sqrt(sumSquares / samples.size)
        // تطبيع: 32767 (أقصى PCM16) → dB نسبي → مقياس 0..100 بالقص.
        if (rms <= 0.0) return 0
        val db = 20.0 * Math.log10(rms / 32767.0) // ≤ 0
        val level = (100.0 + db * config.dbScale * -1.0).let { mapped ->
            // عند rms=32767: db=0 → level=100. كل هبوط 1dB يخفض ~dbScale نقطة.
            mapped
        }
        return level.toInt().coerceIn(0, config.frameClamp)
    }

    /** هل مستوى الإطار صامت؟ */
    fun isSilent(level: Int): Boolean = level < config.silenceLevel

    /**
     * متتبع صمت متتالٍ: أطعمه مستويات الإطارات بالترتيب، وهو يقرر متى
     * استحققت المونولوج التوقف التلقائي. reset عند بدء تسجيل جديد.
     */
    inner class SilentTracker {
        private var consecutiveSilent = 0

        /** أطعم إطارًا واحدًا؛ يعيد true عند بلوغ قرار التوقف التلقائي. */
        fun onFrame(level: Int): Boolean {
            if (isSilent(level)) {
                consecutiveSilent++
            } else {
                consecutiveSilent = 0
            }
            return consecutiveSilent >= config.autoStopFrames
        }

        fun silentCount(): Int = consecutiveSilent

        fun reset() {
            consecutiveSilent = 0
        }
    }

    fun silentTracker(): SilentTracker = SilentTracker()
}
