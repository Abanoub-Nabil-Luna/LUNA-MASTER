package com.veio.companion.data

/**
 * ترتيب تركيز عناصر الشاشة: قائمة مرتبة محصورة، تنقّل تالٍ/
 * سابق، وقفز لعنصر بالمعرف، وحلقة عند النهاية اختيارية.
 */
class FocusOrderModel(private val wrapAround: Boolean = true) {
    private val order = mutableListOf<String>()

    fun setOrder(ids: List<String>): Boolean {
        val clean = ids.filter { it.isNotBlank() }.distinct()
        if (clean.isEmpty() || clean.size > 50) return false
        order.clear()
        order.addAll(clean)
        return true
    }

    fun next(current: String): String? {
        val i = order.indexOf(current)
        if (i < 0) return order.firstOrNull()
        val n = i + 1
        return when {
            n < order.size -> order[n]
            wrapAround -> order.first()
            else -> null
        }
    }

    fun previous(current: String): String? {
        val i = order.indexOf(current)
        if (i < 0) return order.lastOrNull()
        return when {
            i > 0 -> order[i - 1]
            wrapAround -> order.last()
            else -> null
        }
    }

    fun size(): Int = order.size

    fun contains(id: String): Boolean = order.contains(id)

    fun first(): String? = order.firstOrNull()
}
