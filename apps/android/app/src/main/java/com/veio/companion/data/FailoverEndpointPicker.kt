package com.veio.companion.data

/**
 * اختيار نقطة نهاية محلية بديلة: قائمة مرشحين محصورة
 * (كلها localhost بمنافذ مختلفة)، تجربة بالترتيب، وترجيح
 * الأخيرة الناجحة. لا يولد عناوين خارجية أبدًا.
 */
class FailoverEndpointPicker(
    candidates: List<String> = listOf("127.0.0.1:8765", "127.0.0.1:8766", "localhost:8765")
) {
    private val list = candidates.filter { it.contains("127.0.0.1") || it.contains("localhost") }.distinct()
    private var preferredIndex = 0
    private var attempts = 0

    init {
        require(list.isNotEmpty()) { "قائمة مرشحين فارغة" }
    }

    fun current(): String = list[preferredIndex.coerceIn(0, list.size - 1)]

    fun next(): String? {
        if (preferredIndex + 1 >= list.size) return null
        preferredIndex++
        return current()
    }

    fun onCurrentSuccess() {
        attempts = 0
    }

    /** فشل الحالي: بعد 3 محاولات متتالية ينتقل للبدل تلقائيًا. */
    fun onCurrentFailure(): Boolean {
        attempts++
        if (attempts >= 3) {
            attempts = 0
            return next() != null
        }
        return false
    }

    fun candidatesCount(): Int = list.size

    /** هل كل المرشحين محليون (ضمان أمني)؟ */
    fun allLocal(): Boolean = list.all { it.contains("127.0.0.1") || it.contains("localhost") }
}
