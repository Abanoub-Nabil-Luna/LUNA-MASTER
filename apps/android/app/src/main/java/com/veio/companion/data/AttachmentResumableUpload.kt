package com.veio.companion.data

/**
 * رفع مرفق قابل للاستئناف (نموذج): تقسيم حجم كلي إلى قطع،
 * تتبع قطع مكتملة، سقف حجم إعادة إرسال، وحالة نهائية.
 * بلا شبكة — محاسبة قطع فقط.
 */
class AttachmentResumableUpload(
    private val totalBytes: Long,
    private val chunkBytes: Int = 256 * 1024
) {
    init {
        require(totalBytes in 1..50 * 1024 * 1024L) { "الحجم 1B..50MB" }
        require(chunkBytes in 1024..1024 * 1024) { "القطعة 1KB..1MB" }
    }

    val chunkCount: Int = ((totalBytes + chunkBytes - 1) / chunkBytes).toInt()

    private val done = HashSet<Int>()

    /** تسجيل إكمال قطعة بالرقم؛ مكرر مقبول بصمت. */
    fun markChunkDone(index: Int): Boolean {
        if (index !in 0 until chunkCount) return false
        done.add(index)
        return true
    }

    fun doneCount(): Int = done.size

    /** هل اكتمل الرفع كله؟ */
    fun isComplete(): Boolean = done.size == chunkCount

    /** أرقام القطع الناقصة بترتيبها — لإعادة الإرسال. */
    fun missingChunks(): List<Int> =
        (0 until chunkCount).filter { it !in done }

    /** إزاحة بايت بداية قطعة. */
    fun chunkOffset(index: Int): Long? =
        if (index in 0 until chunkCount) index.toLong() * chunkBytes else null

    /** حجم قطعة فعلية (الأخيرة قد تكون أصغر). */
    fun chunkSize(index: Int): Int? {
        if (index !in 0 until chunkCount) return null
        val start = index.toLong() * chunkBytes
        val remain = totalBytes - start
        return minOf(chunkBytes.toLong(), remain).toInt()
    }

    /** نسبة تقدم 0..100. */
    fun percent(): Int = (done.size * 100) / chunkCount
}
