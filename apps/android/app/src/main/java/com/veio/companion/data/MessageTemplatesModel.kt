package com.veio.companion.data

/**
 * قوالب رسائل جاهزة: فئات، نص مع عناصر نائبة {name} و{time}،
 * تعبئة آمنة، ومنع نص فارغ بعد التعبئة.
 */
class MessageTemplatesModel {
    data class Template(val id: String, val category: String, val body: String)

    private val list = mutableListOf(
        Template("t1", "تحية", "مرحبًا {name}، كيف حالك؟"),
        Template("t2", "تحية", "صباح الخير {name}!"),
        Template("t3", "موعد", "أذكّرك بموعدنا الساعة {time}."),
        Template("t4", "شكر", "شكرًا لك {name} على مساعدتك."),
        Template("t5", "متابعة", "هل وصلتك رسالتي السابقة، {name}؟")
    )

    fun all(): List<Template> = list.toList()

    fun byCategory(category: String): List<Template> =
        list.filter { it.category == category }

    fun categories(): List<String> = list.map { it.category }.distinct()

    fun find(id: String): Template? = list.firstOrNull { it.id == id }

    /** تعبئة العناصر النائبة بقيم ممررة؛ العناصر غير المتوفرة تُحذف. */
    fun fill(id: String, values: Map<String, String>): String? {
        val t = find(id) ?: return null
        var out = t.body
        for ((k, v) in values) out = out.replace("{" + k + "}", v)
        // حذف أي عنصر نائب متبقٍ
        out = Regex("\\{[a-zA-Z_]+\\}").replace(out, "")
        return out.trim()
    }

    fun add(id: String, category: String, body: String): Boolean {
        if (id.isBlank() || body.isBlank()) return false
        if (list.any { it.id == id }) return false
        list.add(Template(id, category.ifBlank { "عام" }, body))
        return true
    }

    fun remove(id: String): Boolean = list.removeAll { it.id == id }
}
