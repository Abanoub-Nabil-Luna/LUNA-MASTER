package com.veio.companion.data

/**
 * بوابة ترجمة الرسائل: لا ترجمة تلقائية أبدًا — فقط بنقرة
 * صريحة، لرسائل ضمن سقف طول، مع تخزين آخر نتيجة لكل رسالة
 * وسقف تخزين. لا شبكة هنا: القرار فقط، والتنفيذ في طبقة أخرى.
 */
class MessageTranslationGateModel(
    private val maxSourceChars: Int = 2_000,
    private val cacheCap: Int = 30
) {
    init {
        require(maxSourceChars in 50..10_000 && cacheCap in 1..200) { "حدود غير منطقية" }
    }

    private val cache = LinkedHashMap<String, String>() // messageId → الترجمة

    /** هل الرسالة مؤهلة للترجمة؟ (طول ضمن السقف) */
    fun eligible(text: String): Boolean =
        text.isNotBlank() && text.length <= maxSourceChars

    /** هل يظهر زر «ترجم»؟ (مؤهلة ولا ترجمة مخزنة) */
    fun showTranslateButton(messageId: String, text: String): Boolean =
        eligible(text) && !cache.containsKey(messageId)

    /** تخزين نتيجة ترجمة (بعد نقرة المستخدم ونجاح التنفيذ خارجيًا). */
    fun storeResult(messageId: String, translated: String): Boolean {
        require(translated.isNotBlank()) { "الترجمة فارغة" }
        if (!cache.containsKey(messageId) && cache.size >= cacheCap) {
            val eldest = cache.entries.iterator()
            eldest.next(); eldest.remove()
        }
        cache[messageId] = translated
        return true
    }

    /** جلب الترجمة المخزنة إن وجدت. */
    fun translatedOf(messageId: String): String? = cache[messageId]

    /** إلغاء (إخفاء الترجمة) لرسالة. */
    fun dismiss(messageId: String): Boolean =
        cache.remove(messageId) != null

    /** نص تلميح الخصوصية تحت الزر. */
    fun privacyNote(): String =
        "الترجمة بنقرة صريحة فقط، وتبقى محليًا"
}
