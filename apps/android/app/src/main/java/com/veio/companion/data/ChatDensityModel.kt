package com.veio.companion.data

/**
 * كثافة عرض المحادثة: مضغوط/مريح/واسع — فراغات بين الفقاعات
 * وأحجام مصغرات المرفقات، بقيم محصورة. مغلق وقابل للاختبار.
 */
class ChatDensityModel {
    enum class Mode { COMPACT, COMFORT, ROOMY }

    private var mode: Mode = Mode.COMFORT

    fun setMode(m: Mode) { mode = m }
    fun current(): Mode = mode

    /** الفراغ الرأسي بين فقاعتين بالنقاط. */
    fun bubbleGapDp(): Int = when (mode) {
        Mode.COMPACT -> 2
        Mode.COMFORT -> 6
        Mode.ROOMY -> 12
    }

    /** أبعاد المصغرة المرفقة بالفقاعة. */
    fun thumbnailMaxDp(): Int = when (mode) {
        Mode.COMPACT -> 96
        Mode.COMFORT -> 140
        Mode.ROOMY -> 180
    }

    /** هل تُخفى الطوابع الزمنية الصغيرة؟ (مضغوط فقط) */
    fun hideInlineTimestamps(): Boolean = mode == Mode.COMPACT

    /** تسمية عربية للوضع. */
    fun label(): String = when (mode) {
        Mode.COMPACT -> "مضغوط"
        Mode.COMFORT -> "مريح"
        Mode.ROOMY -> "واسع"
    }

    /** الدورة: مضغوط → مريح → واسع → مضغوط. */
    fun cycle(): Mode {
        mode = when (mode) {
            Mode.COMPACT -> Mode.COMFORT
            Mode.COMFORT -> Mode.ROOMY
            Mode.ROOMY -> Mode.COMPACT
        }
        return mode
    }
}
