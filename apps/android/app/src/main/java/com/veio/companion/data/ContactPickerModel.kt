package com.veio.companion.data

/**
 * اختيار جهة اتصال لهدف (مشاركة/إرسال): ترتيب بالأحدث
 * تفاعلًا وبالأكثر استخدامًا، وتصفية بالمكتومين، وحد نتائج.
 */
class ContactPickerModel {
    data class Contact(val id: String, val name: String, val lastInteractionMs: Long, val useCount: Int, val muted: Boolean = false)

    private val contacts = LinkedHashMap<String, Contact>()

    fun upsert(id: String, name: String, lastInteractionMs: Long, useCount: Int, muted: Boolean = false): Boolean {
        if (id.isBlank() || name.isBlank() || useCount < 0) return false
        contacts[id] = Contact(id, name, lastInteractionMs, useCount, muted)
        return true
    }

    fun suggest(query: String?, limit: Int = 5): List<Contact> {
        require(limit > 0) { "حد غير صالح" }
        val pool = contacts.values.filter { !it.muted }
        val scored = pool.map { c ->
            val matchScore = if (query.isNullOrBlank()) 0
            else when {
                c.name.startsWith(query, ignoreCase = true) -> 2
                c.name.contains(query, ignoreCase = true) -> 1
                else -> -1
            }
            Triple(c, matchScore, c.useCount * 1_000_000_000L + c.lastInteractionMs)
        }.filter { it.second >= 0 }
        return scored.sortedWith(compareByDescending<Triple<Contact, Int, Long>> { it.second }.thenByDescending { it.third })
            .take(limit)
            .map { it.first }
    }

    fun mutedIds(): List<String> = contacts.values.filter { it.muted }.map { it.id }

    fun size(): Int = contacts.size
}
