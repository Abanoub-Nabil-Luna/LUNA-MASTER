package com.veio.companion.data

/**
 * واسم مذكرة صوتية (نموذج): وسوم محصورة العدد والطول،
 * اقتراح من قائمة جاهزة، وفلترة بوسم. بلا تحليل صوتي.
 */
class VoiceMemoTagger {
    private val maxTagsPerMemo = 5
    private val maxTagLen = 24

    private val suggestions = listOf("مهم", "مراجعة", "اجتماع", "فكرة", "متابعة", "عاجل")
    private val byMemo = mutableMapOf<String, LinkedHashSet<String>>()

    /** إضافة وسم لمذكرة: قص الطول، حد العدد، منع التكرار. */
    fun tag(memoId: String, tag: String): Boolean {
        if (memoId.isBlank() || tag.isBlank()) return false
        val t = tag.trim().take(maxTagLen)
        val set = byMemo.getOrPut(memoId) { LinkedHashSet() }
        if (set.size >= maxTagsPerMemo && t !in set) return false
        return set.add(t)
    }

    fun tagsOf(memoId: String): List<String> =
        byMemo[memoId]?.toList() ?: emptyList()

    fun untag(memoId: String, tag: String): Boolean =
        byMemo[memoId]?.remove(tag.trim()) == true

    fun forget(memoId: String): Boolean = byMemo.remove(memoId) != null

    /** اقتراحات لم تستخدم بعد في هذه المذكرة. */
    fun suggestFor(memoId: String): List<String> =
        suggestions.filter { it !in tagsOf(memoId) }

    /** مذكرات تحمل وسمًا معينًا. */
    fun memosWithTag(tag: String): List<String> =
        byMemo.filter { it.value.contains(tag.trim()) }.keys.toList()

    fun memoCount(): Int = byMemo.size
}
