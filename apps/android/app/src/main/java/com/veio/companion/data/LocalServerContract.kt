package com.veio.companion.data

/**
 * عقد الخادم المحلي للرفيق: أسماء الحقول المسموحة لكل
 * رسالة، التحقق من الهيكل قبل الإرسال، وإصدار العقد.
 * يمنع أي حقل خارج القائمة — سطح هجوم أصغر.
 */
class LocalServerContract {
    data class Schema(val fields: Map<String, String>)

    val version = 1

    private val schemas = mapOf(
        "ping" to Schema(mapOf("ts" to "long")),
        "attachment_meta" to Schema(mapOf(
            "name" to "string", "kind" to "string",
            "bytes" to "long", "conv_id" to "string")),
        "sync_request" to Schema(mapOf(
            "cursor" to "long", "kind" to "string"))
    )

    fun hasSchema(type: String): Boolean = schemas.containsKey(type)

    /** تحقق حمولة: نفس مفاتيح المخطط تمامًا (لا زيادة ولا نقصان). */
    fun validate(type: String, payload: Map<String, String>): List<String> {
        val schema = schemas[type] ?: return listOf("نوع غير معروف: " + type)
        val errors = mutableListOf<String>()
        for (f in schema.fields.keys) {
            if (!payload.containsKey(f)) errors.add("حقل مفقود: " + f)
        }
        for (k in payload.keys) {
            if (!schema.fields.containsKey(k)) errors.add("حقل غير مسموح: " + k)
        }
        return errors
    }

    /** تحقق أنواع مبسط: long = أرقام، string = غير فارغ. */
    fun validateTypes(type: String, payload: Map<String, String>): List<String> {
        val schema = schemas[type] ?: return listOf("نوع غير معروف: " + type)
        val errors = mutableListOf<String>()
        for ((f, t) in schema.fields) {
            val v = payload[f] ?: continue
            when (t) {
                "long" -> if (v.toLongOrNull() == null) errors.add("قيمة غير رقمية: " + f)
                "string" -> if (v.isBlank()) errors.add("قيمة فارغة: " + f)
            }
        }
        return errors
    }

    /** وصف عربي للعقد لعرضه في الشاشة. */
    fun describe(type: String): String? {
        val s = schemas[type] ?: return null
        return "عقد v" + version + " — " + type + ": " +
            s.fields.keys.sorted().joinToString(", ")
    }
}
