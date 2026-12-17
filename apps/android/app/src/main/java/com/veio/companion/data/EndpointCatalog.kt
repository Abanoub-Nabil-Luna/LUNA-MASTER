package com.veio.companion.data

/**
 * كتالوج نقاط النهاية المحلية للرفيق: مسارات localhost فقط،
 * تحقق صارم أن لا شيء خارج 127.0.0.1، وأن الطرق معروفة.
 * يسدّ جسرًا بين VeioApiClient وأي خادم محلي مستقبلي.
 */
object EndpointCatalog {
    const val LOCAL_HOST = "127.0.0.1"
    const val DEFAULT_PORT = 8765

    data class Endpoint(val path: String, val method: String, val maxBodyBytes: Long)

    val endpoints = listOf(
        Endpoint("/api/companion/ping", "GET", 0),
        Endpoint("/api/companion/attachment", "POST", 10 * 1024 * 1024L),
        Endpoint("/api/companion/messages/sync", "POST", 512 * 1024L),
        Endpoint("/api/companion/status", "GET", 0)
    )

    fun find(path: String): Endpoint? = endpoints.firstOrNull { it.path == path }

    /** تحقق عنوان: localhost فقط — أي عنوان آخر مرفوض قطعًا. */
    fun validateHost(host: String, port: Int): Boolean {
        if (host != LOCAL_HOST && host != "localhost") return false
        return port in 1024..65535
    }

    /** تحقق طلب كامل قبل الإرسال: مسار معروف + طريقة مطابقة + حجم ضمن السقف. */
    fun validateRequest(path: String, method: String, bodyBytes: Long): Boolean {
        val e = find(path) ?: return false
        if (e.method != method) return false
        return bodyBytes in 0..e.maxBodyBytes
    }

    /** بناء عنوان كامل من مسار آمن (يرفض المسارات الخارجية). */
    fun buildUrl(host: String, port: Int, path: String): String? {
        if (!validateHost(host, port)) return null
        if (find(path) == null) return null
        return "http://" + host + ":" + port + path
    }
}
