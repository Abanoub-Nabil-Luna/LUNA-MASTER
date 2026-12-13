package com.veio.companion.data

import java.net.URI

object EndpointValidator {
    fun normalize(raw: String): String {
        val value = raw.trim().trimEnd('/')
        require(value.isNotBlank()) { "اكتب عنوان خادم VEIO." }
        val uri = try { URI(value) } catch (_: Exception) {
            throw IllegalArgumentException("عنوان الخادم غير صالح.")
        }
        require(uri.scheme.equals("https", ignoreCase = true)) {
            "يلزم HTTPS بشهادة موثوقة. الاتصال HTTP غير المشفر غير مسموح في تطبيق الإصدار."
        }
        require(!uri.host.isNullOrBlank() && uri.userInfo == null) {
            "استخدم اسم مضيف أو عنوان IP صالحًا بدون بيانات دخول داخل الرابط."
        }
        require(uri.rawPath.isNullOrEmpty() || uri.rawPath == "/") {
            "اكتب أصل الخادم فقط، بدون مسار API."
        }
        require(uri.rawQuery == null && uri.rawFragment == null) {
            "عنوان الخادم لا يجب أن يحتوي query أو fragment."
        }
        require(uri.port == -1 || uri.port in 1..65535) { "رقم المنفذ غير صالح." }
        return "https://" + uri.rawAuthority
    }
}
