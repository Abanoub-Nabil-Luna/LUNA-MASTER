package com.veio.companion.data

/**
 * منظم دفعات الرفع: يقسم عناصر إلى دفعات بعدد أقصى، مع
 * استئناف من دفعة فاشلة (فشل الدفعة لا يلغي البقية)، وتقرير
 * تقدم بالنسبة المئوية.
 */
class UploadBatchOrganizer(private val batchItems: Int = 8) {
    init {
        require(batchItems in 1..100) { "حجم دفعة خارج النطاق" }
    }

    fun batches(ids: List<String>): List<List<String>> {
        if (ids.isEmpty()) return emptyList()
        return ids.chunked(batchItems)
    }

    /** الدفعات المتبقية بعد فشل دفعة معينة (تبدأ منها). */
    fun remainingAfterFailure(batches: List<List<String>>, failedIndex: Int): List<List<String>> {
        if (failedIndex < 0 || failedIndex >= batches.size) return batches
        return batches.drop(failedIndex)
    }

    fun progressPercent(doneBatches: Int, totalBatches: Int): Int {
        require(totalBatches >= 0 && doneBatches >= 0) { "قيم سالبة" }
        if (totalBatches == 0) return 100
        if (doneBatches > totalBatches) return 100
        return (doneBatches * 100) / totalBatches
    }

    fun canRetry(failures: Int, maxRetries: Int = 3): Boolean = failures <= maxRetries
}
