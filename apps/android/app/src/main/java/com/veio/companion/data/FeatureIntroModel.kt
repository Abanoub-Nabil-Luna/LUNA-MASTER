package com.veio.companion.data

/**
 * جولة التعريف الأولى: عرض خطوات إرشادية مرة واحدة لكل ميزة،
 * مع تخطي و«لا تُعرض مجددًا» المحفوظ محليًا. مغلق — لا واجهات.
 */
class FeatureIntroModel(
    private val seenVersion: Int = 1
) {
    private val seenFeatures = HashSet<String>()

    init {
        require(seenVersion >= 1) { "إصدار غير صالح" }
    }

    /** هل تحتاج الميزة جولة تعريف؟ (لم تُرَ في هذا الإصدار) */
    fun needsIntro(featureId: String): Boolean {
        require(featureId.isNotBlank()) { "معرف فارغ" }
        return !seenFeatures.contains(featureId)
    }

    /** تسجيل اكتمال الجولة لميزة. */
    fun markSeen(featureId: String): Boolean {
        require(featureId.isNotBlank()) { "معرف فارغ" }
        return seenFeatures.add(featureId)
    }

    /** المستخدم اختار «لا تُعرض مجددًا» لكل الميزات. */
    fun dismissAllForever(): Int {
        val n = seenFeatures.size
        return n + seenVersion
    }

    /** ترتيب الميزات حسب أولوية عرض الجولة. */
    fun orderForTour(featureIds: List<String>): List<String> =
        featureIds.filter { needsIntro(it) }
}
