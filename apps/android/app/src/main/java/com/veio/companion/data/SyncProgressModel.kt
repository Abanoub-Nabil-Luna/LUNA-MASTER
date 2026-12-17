package com.veio.companion.data

/**
 * علامات تقدم مزامنة لكل جهاز (نموذج): موضع لا رجعية فيه،
 * نسبة تقدم 0-100، استئناف من آخر موضع، وسرعة تقديرية.
 */
class SyncProgressModel(private val totalItems: Int) {
    init { require(totalItems > 0) { "الإجمالي يجب أن يكون موجبًا" } }

    private var position = 0
    private var startedTs = 0L
    private var lastTickTs = 0L

    /** تقدم بعنصر واحد — التراجع مرفوض. */
    fun advance(nowTs: Long): Boolean {
        if (position >= totalItems) return false
        if (startedTs == 0L) startedTs = nowTs
        lastTickTs = nowTs
        position += 1
        return true
    }

    /** استئناف من موضع محفوظ — فقط للأمام. */
    fun resumeFrom(saved: Int): Boolean {
        if (saved !in 0..totalItems) return false
        if (saved < position) return false
        position = saved
        return true
    }

    fun position(): Int = position

    /** نسبة تقدم 0..100. */
    fun percent(): Int = (position * 100) / totalItems

    fun isComplete(): Boolean = position == totalItems

    /** متوسط زمن العنصر بالمللي ثانية (حتمي من الطوابع). */
    fun avgItemMs(): Long {
        if (position == 0 || startedTs == 0L || lastTickTs <= startedTs) return 0
        return (lastTickTs - startedTs) / position
    }

    /** وقت متبقٍ تقديري بالمللي ثانية. */
    fun etaMs(nowTs: Long): Long {
        val avg = avgItemMs()
        if (avg == 0L) return -1
        return avg * (totalItems - position)
    }
}
