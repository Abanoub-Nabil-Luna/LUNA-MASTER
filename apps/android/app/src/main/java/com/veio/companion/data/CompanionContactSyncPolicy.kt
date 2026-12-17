package com.veio.companion.data

/**
 * سياسة مزامنة جهات الاتصال: **لا مزامنة جهات اتصال أبدًا** — قرار
 * خصوصية صلب. الصف يوثق القرار ويوفر الردود المغلقة لأي محاولة
 * مستقبلية، ويعرض للمستخدم ماذا **لا** يفعل التطبيق.
 */
class CompanionContactSyncPolicy {

    enum class Request { SYNC_ALL, SYNC_FAVORITES, LOOKUP_SINGLE, STATUS }

    data class Response(val granted: Boolean, val reason: String)

    /** كل طلبات مزامنة جهات الاتصال مرفوضة — بلا استثناء حتى بموافقة. */
    fun respond(r: Request): Response = when (r) {
        Request.SYNC_ALL -> Response(false, "التطبيق لا يرفع جهات اتصالك إلى أي مكان — قرار ثابت في التصميم")
        Request.SYNC_FAVORITES -> Response(false, "حتى المفضلة لا تُرفع — لا حاجة لها في أي وظيفة")
        Request.LOOKUP_SINGLE -> Response(false, "البحث في جهات الاتصال محلي على الهاتف فقط ولا يغادر الجهاز")
        Request.STATUS -> Response(false, "حالة المزامنة: معطلة نهائيًا بالتصميم — راجع بيان الخصوصية")
    }

    /** بيان الخصوصية القصير لشاشة الإعدادات. */
    fun statement(): String =
        "التطبيق يقرأ جهات الاتصال فقط لتسمية المرسل محليًا على جهازك، " +
            "ولا يرفعها ولا يشاركها مع أي طرف، بما في ذلك خادمك المحلي."

    /** ماذا يحدث لو حاول صف قديم (قبل هذا القرار) مزامنة؟ منع صامت مسجل. */
    fun blockLegacySync(): String = "legacy_contact_sync_blocked"
}
