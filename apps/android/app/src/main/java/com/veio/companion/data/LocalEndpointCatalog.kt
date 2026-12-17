package com.veio.companion.data

/**
 * كتالوج نقاط النهاية المحلية للرفيق (نظام #21).
 *
 * مصدر واحد للحقائق على جانب العميل: كل مسار يعرفه تطبيق الرفيق، طريقة
 * HTTP، النطاق المطلوب، وحد الجسم. القراءة من هنا تحول "مسارات نصية
 * متناثرة في الكود" إلى عقد قابل للفحص والاختبار — وأي مسار غير معروف
 * يُرفض قبل بناء أي طلب (نفس فلسفة EndpointValidator).
 *
 * المطابقة مع الخادم (loky_link.py في هذا الفرع):
 * - /v1/notify, /v1/memory/search, /v1/history: أساسية.
 * - /v1/voice: نطاق voice:send وحد 6MB للجسم.
 * - /v1/notifications: نطاق notifications:read (غير افتراضي).
 * - /v1/study/sync: نطاق study:sync.
 * - /v1/pc/status: قراءة حالة التحكم بالكمبيوتر (لا فعل).
 * القيم هنا انعكاس قراءة للكود؛ لا تُستخدم لفتح أي باب من طرف العميل.
 */
class LocalEndpointCatalog {

    data class Endpoint(
        val route: String,
        val method: String,
        val requiredScope: String?,
        val maxBodyBytes: Long,
        val description: String
    )

    companion object {
        const val MAX_BODY_DEFAULT = 64L * 1024
        const val MAX_BODY_VOICE = 6L * 1024 * 1024
        const val MAX_BODY_SYNC = 24L * 1024 * 1024

        val CATALOG: List<Endpoint> = listOf(
            Endpoint("/v1/notify", "POST", "chat", MAX_BODY_DEFAULT, "إرسال رسالة شات إلى LUNA"),
            Endpoint("/v1/memory/search", "GET", "memory:read", 0L, "بحث في الذاكرة المشتركة"),
            Endpoint("/v1/history", "GET", "history", 0L, "جلب محفوظات الشات"),
            Endpoint("/v1/voice", "POST", "voice:send", MAX_BODY_VOICE, "رفع رسالة صوتية"),
            Endpoint("/v1/notifications", "GET", "notifications:read", 0L, "جلب إشعارات الرفيق"),
            Endpoint("/v1/study/sync", "GET", "study:sync", 0L, "تصدير بيانات الدراسة"),
            Endpoint("/v1/study/sync", "POST", "study:sync", MAX_BODY_SYNC, "استيراد بيانات الدراسة"),
            Endpoint("/v1/pc/status", "GET", null, 0L, "قراءة حالة التحكم بالكمبيوتر")
        )

        private val INDEX: Map<Pair<String, String>, Endpoint> =
            CATALOG.associateBy { it.route to it.method }
    }

    /** جلب نقطة نهاية معروفة أو null إن كانت غير مسجلة. */
    fun find(route: String, method: String): Endpoint? =
        INDEX[route.trim() to method.trim().uppercase()]

    /** التحقق الصارم: يرمي على مسار/طريقة غير معروفين. */
    fun require(route: String, method: String): Endpoint =
        find(route, method) ?: throw IllegalArgumentException("نقطة نهاية غير معروفة: " + method + " " + route)

    /** هل الجسم ضمن حد النقطة (0 يعني GET بلا جسم)؟ */
    fun bodyAllowed(route: String, method: String, bodyBytes: Long): Boolean {
        val endpoint = find(route, method) ?: return false
        if (bodyBytes < 0) return false
        if (endpoint.maxBodyBytes == 0L) return bodyBytes == 0L
        return bodyBytes <= endpoint.maxBodyBytes
    }

    /** النطاق المطلوب لمسار (أو null إن كان مفتوحًا للقراءة العامة للأجهزة المقترنة). */
    fun requiredScope(route: String, method: String): String? = find(route, method)?.requiredScope

    /** كل المسارات المتاحة لنطاقات ممنوحة — لعرض الحالة في الإعدادات. */
    fun availableFor(grantedScopes: Set<String>): List<Endpoint> =
        CATALOG.filter { it.requiredScope == null || it.requiredScope in grantedScopes }

    fun size(): Int = CATALOG.size
}
