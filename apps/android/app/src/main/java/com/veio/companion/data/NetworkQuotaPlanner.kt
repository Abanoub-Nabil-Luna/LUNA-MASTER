package com.veio.companion.data

/**
 * مخطط شبكة الحصص: توزيع ميزانية بايت على دفعات رفع بحجم
 * أقصى محصور، مع أولوية للمرفقات الصغيرة أولًا (إنصاف).
 */
class NetworkQuotaPlanner(
    private val maxBatchBytes: Long = 5L * 1024 * 1024,
    private val maxBatches: Int = 10
) {
    data class Batch(val index: Int, val items: List<String>, val bytes: Long)

    data class UploadItem(val id: String, val bytes: Long)

    fun plan(items: List<UploadItem>): List<Batch> {
        if (items.isEmpty()) return emptyList()
        val sorted = items.sortedBy { it.bytes } // الصغير أولًا
        val batches = mutableListOf<Batch>()
        var current = mutableListOf<UploadItem>()
        var currentBytes = 0L
        for (it in sorted) {
            if (it.bytes > maxBatchBytes) continue // مستحيل ضمن دفعة: يُهمل مع سجل
            if (currentBytes + it.bytes > maxBatchBytes) {
                if (current.isNotEmpty()) {
                    if (batches.size >= maxBatches) break
                    batches.add(Batch(batches.size, current.map { i -> i.id }, currentBytes))
                    current = mutableListOf()
                    currentBytes = 0
                }
            }
            if (batches.size >= maxBatches && current.isEmpty()) break
            current.add(it)
            currentBytes += it.bytes
        }
        if (current.isNotEmpty() && batches.size < maxBatches) {
            batches.add(Batch(batches.size, current.map { i -> i.id }, currentBytes))
        }
        return batches
    }

    fun totalPlannedBytes(batches: List<Batch>): Long = batches.sumOf { it.bytes }

    /** كم عنصرًا أُهمل لصغر السقف؟ */
    fun droppedCount(items: List<UploadItem>): Int =
        items.count { it.bytes > maxBatchBytes }
}
