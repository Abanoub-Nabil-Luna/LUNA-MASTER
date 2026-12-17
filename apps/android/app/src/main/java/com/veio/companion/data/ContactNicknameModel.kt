package com.veio.companion.data

/**
 * أسماء مستعارة لجهات الاتصال (محلي فقط): تعيين لقب معروف
 * لمعرف، مع قواعد لقب (2..30 حرفًا) وأسقف، ويُستخدم في
 * العرض بدل الاسم الأصلي. مغلق وقابل للاختبار.
 */
class ContactNicknameModel(
    private val maxNicknames: Int = 200
) {
    init {
        require(maxNicknames in 10..5_000) { "سقف معقول" }
    }

    private val nicknames = HashMap<String, String>()

    /** تعيين لقب؛ يعيد false للقواعد المخالفة. */
    fun setNickname(contactId: String, nickname: String): Boolean {
        require(contactId.isNotBlank()) { "معرف جهة الاتصال مطلوب" }
        val n = nickname.trim()
        if (n.length < 2 || n.length > 30) return false
        if (nicknames.size >= maxNicknames && !nicknames.containsKey(contactId)) return false
        nicknames[contactId] = n
        return true
    }

    /** الاسم المعروض: اللقب أو الأصلي. */
    fun displayName(contactId: String, original: String): String =
        nicknames[contactId] ?: original

    /** إزالة لقب. */
    fun clearNickname(contactId: String): Boolean =
        nicknames.remove(contactId) != null

    /** بحث باللقب (تطابق جزئي غير حساس لحالة الأحرف اللاتينية). */
    fun findByNickname(query: String): List<String> {
        val q = query.trim().lowercase()
        if (q.isEmpty()) return emptyList()
        return nicknames.filter { it.value.lowercase().contains(q) }.keys.toList()
    }

    fun count(): Int = nicknames.size

    /** مسح كل الألقاب (خصوصية). */
    fun clearAll(): Int {
        val n = nicknames.size
        nicknames.clear()
        return n
    }
}
