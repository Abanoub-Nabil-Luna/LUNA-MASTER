package com.veio.companion.data

/**
 * سياسة التوقيع المسبق للطلبات (نظام #21 / #6 security_governance).
 *
 * هذه الطبقة لا توقع بنفسها (التوقيع الفعلي عقد RequestSigning) — بل تحكم
 * متى وأين التوقيع إلزامي، وتبني "النص القانوني" المطابق للخادم
 * (loky_link_security.py):
 *
 *   METHOD\nPATH\nTIMESTAMP\nNONCE\nSEQUENCE\nSHA256(BODY)
 *
 * وترفض مسبقًا ما لا يستحق وصولًا للشبكة: مسار بلا /v1/، طريقة غير
 * معروفة، جسم أكبر من حد النقطة (LocalEndpointCatalog)، أو بروفايل
 * اتصال بلا توقيع مطلوب في بيئة تفرضه.
 */
class SignedRequestPolicy(
    private val catalog: LocalEndpointCatalog = LocalEndpointCatalog(),
    private val clock: () -> Long = { System.currentTimeMillis() },
    private val nonceSource: () -> String = { java.util.UUID.randomUUID().toString().replace("-", "") }
) {
    /** طلب مقدم للتوقيع. */
    data class Request(
        val method: String,
        val route: String,
        val bodyBytes: Long,
        val profile: ConnectionProfile
    )

    /** النص القانوني والترويسات (بلا قيمة التوقيع — يبنيها RequestSigning). */
    data class SigningSpec(
        val canonicalText: String,
        val method: String,
        val route: String,
        val timestamp: Long,
        val nonce: String
    )

    sealed class Precheck {
        data class Sign(val spec: SigningSpec) : Precheck()
        data class Reject(val reason: String) : Precheck()
    }

    /** تقييم ما قبل التوقيع: كل الفحوصات قبل لمس الشبكة. */
    fun precheck(request: Request): Precheck {
        val method = request.method.trim().uppercase()
        if (method !in setOf("GET", "POST")) return Precheck.Reject("طريقة غير مدعومة")
        val route = request.route.trim()
        if (!route.startsWith("/v1/")) return Precheck.Reject("مسار خارج نطاق الرفيق")
        val endpoint = catalog.find(route, method)
            ?: return Precheck.Reject("نقطة نهاية غير معروفة")
        if (request.bodyBytes < 0) return Precheck.Reject("حجم جسم سالب")
        if (endpoint.maxBodyBytes == 0L && request.bodyBytes != 0L) {
            return Precheck.Reject("نقطة بلا جسم")
        }
        if (endpoint.maxBodyBytes > 0L && request.bodyBytes > endpoint.maxBodyBytes) {
            return Precheck.Reject("جسم أكبر من حد النقطة")
        }
        val now = clock()
        val nonce = nonceSource()
        val canonical = listOf(
            method,
            route,
            now.toString(),
            nonce,
            "0" // التسلسل يملؤه SequenceStore في RequestSigning وقت الاستدعاء.
        ).joinToString("\n")
        return Precheck.Sign(SigningSpec(canonical, method, route, now, nonce))
    }

    /** هل التوقيع مطلوب في هذا البروفايل؟ (حسم موحد للواجهة والعامل الخلفي). */
    fun signingRequired(profile: ConnectionProfile): Boolean = profile.requireSigning

    /** ترويسات التوقيع بأسمائها القانونية (القيم من RequestSigning). */
    fun headerNames(): List<String> = listOf(
        "X-VEIO-Key-Id", "X-VEIO-Timestamp", "X-VEIO-Nonce", "X-VEIO-Sequence", "X-VEIO-Signature"
    )
}
