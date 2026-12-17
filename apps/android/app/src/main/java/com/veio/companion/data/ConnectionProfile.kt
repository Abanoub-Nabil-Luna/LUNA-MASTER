package com.veio.companion.data

/**
 * ملفات اتصال الرفيق (نظام #21).
 *
 * الرفيق يتصل بخادم LUNA المحلي من ثلاث بيئات مختلفة القيود: داخل البيت
 * (LAN)، عبر Tailscale من خارج البيت، أو عبر نفق محلي على الجهاز نفسه
 * (adb reverse في اختبار الجهاز). كل بيئة لها قواعد مختلفة: أي عنوان
 * يُقبل، هل التوقيع إلزامي، هل تسمح المزامنة الخلفية بالعمل.
 *
 * القرار الأمني الجوهري: التوصيل التلقائي للمضيف ممنوع خارج القائمة —
 * المستخدم يضيف المضيف صراحة، ولا يُقبل إلا عنوان loopback أو شبكة
 * خاصة أو نطاق Tailscale، مع رفض صريح للعناوين العامة.
 */
class ConnectionProfile(
    val name: String,
    val host: String,
    val port: Int,
    val environment: Environment,
    val requireSigning: Boolean = true
) {
    enum class Environment { LOCAL_LAN, TAILSCALE, LOOPBACK }

    init {
        require(name.isNotBlank()) { "اسم الملف غير فارغ" }
        require(name.length <= 40) { "اسم الملف ≤ 40 حرفًا" }
        require(port in 1..65535) { "المنفذ بين 1 و 65535" }
        require(isAllowedHost(host)) { "المضيف غير مسموح: " + host }
    }

    /** عنوان القاعدة للطلبات (بدون مسار). */
    fun baseUrl(): String = "http://" + host + ":" + port

    /**
     * قواعد قبول المضيف: loopback، شبكة خاصة RFC1918، أو Tailscale
     * (100.64.0.0/10). أي عنوان آخر (عناوين عامة) مرفوض fail-closed.
     * نطاقات .localhost تُقبل كأسماء loopback منطقية.
     */
    companion object {
        fun isAllowedHost(host: String): Boolean {
            val trimmed = host.trim().lowercase()
            if (trimmed.isEmpty()) return false
            if (trimmed == "localhost" || trimmed.endsWith(".localhost")) return true
            if (trimmed == "127.0.0.1" || trimmed.startsWith("127.")) return true
            if (trimmed == "::1") return true
            if (trimmed.endsWith(".ts.net") || trimmed.endsWith(".ts.local")) return true
            val octets = trimmed.split('.')
            if (octets.size == 4 && octets.all { it.toIntOrNull() in 0..255 }) {
                val first = octets[0].toInt()
                val second = octets[1].toInt()
                // RFC1918 + نطاق Tailscale 100.64.0.0/10 (100.64..100.127).
                if (first == 10) return true
                if (first == 172 && second in 16..31) return true
                if (first == 192 && second == 168) return true
                if (first == 100 && second in 64..127) return true
            }
            return false
        }

        fun loopback(port: Int = 8765): ConnectionProfile =
            ConnectionProfile("محلي", "127.0.0.1", port, Environment.LOOPBACK)

        fun tailscale(host: String, port: Int = 8765): ConnectionProfile =
            ConnectionProfile("Tailscale", host, port, Environment.TAILSCALE)
    }

    /** هل المزامنة الخلفية مسموحة في هذه البيئة؟ (التوقيع شرط إضافي) */
    fun backgroundSyncAllowed(): Boolean = requireSigning

    /** وصف تشخيصي قصير. */
    fun describe(): String = name + " → " + baseUrl() + " (" + environment.name + ")"
}
