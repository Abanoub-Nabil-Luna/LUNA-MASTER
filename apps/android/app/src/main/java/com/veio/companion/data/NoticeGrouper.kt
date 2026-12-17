package com.veio.companion.data

/**
 * مجمّع إشعارات للعرض: يحول عدّادًا كبيرًا لنفس النوع إلى
 * «3 إشعارات مماثلة»، ويقرر إظهار الملخص أو البنود.
 */
class NoticeGrouper(private val summaryThreshold: Int = 3) {
    init {
        require(summaryThreshold >= 2) { "عتبة ملخص غير منطقية" }
    }

    data class Group(val kind: String, val count: Int, val latestText: String, val latestAtMs: Long)

    fun group(notices: List<InAppNotificationCenter.Notice>): List<Group> {
        val byKind = LinkedHashMap<String, MutableList<InAppNotificationCenter.Notice>>()
        for (n in notices.sortedByDescending { it.atMs }) {
            byKind.getOrPut(n.kind) { mutableListOf() }.add(n)
        }
        return byKind.map { (kind, list) ->
            Group(kind, list.size, list.first().text, list.first().atMs)
        }
    }

    /** طريقة العرض لكل مجموعة: بنود منفصلة أو ملخص. */
    fun displayMode(group: Group): String =
        if (group.count >= summaryThreshold) "ملخص: " + group.count + " إشعارات " + group.kind
        else "بنود"

    fun needsSummary(count: Int): Boolean = count >= summaryThreshold
}
