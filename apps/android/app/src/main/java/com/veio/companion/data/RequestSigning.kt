package com.veio.companion.data

import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/**
 * عقد توقيع طلبات رفيق Android إلى خادم VEIO المحلي (نظام #6 security_governance
 * في كتالوج الـ 60 نظامًا) — مطابق حرفيًا لتنفيذ الخادم في
 * modules/core/integrations/loky_link_security.py.
 *
 * العقد كما يفرضه الخادم على أي جهاز يملك مفتاح توقيع (fail-closed):
 * - خمسة ترويسات: X-VEIO-Key-Id / X-VEIO-Timestamp / X-VEIO-Nonce /
 *   X-VEIO-Sequence / X-VEIO-Signature.
 * - النص القانوني الموقَّع بستة أسطر مفصولة بسطر جديد:
 *   METHOD \n PATH \n TIMESTAMP \n NONCE \n SEQUENCE \n SHA256(BODY)
 *   بأسلوب canonical_string على الخادم: اسم الطريقة بحروف كبيرة، والمسار بدون
 *   query (قيم query مثل limit غير موقَّعة عمدًا والمصادقة تبقى مطلوبة دائمًا)،
 *   والتوقيع سداسي صغير hexdigest لـ HMAC-SHA256 بمفتاح UTF-8.
 * - SHA256(BODY) هاش SHA-256 السداسي الصغير لبايتات الجسم الخام كما ستُكتب
 *   تمامًا (جسم فارغ = هاش مصفوفة فارغة، مطابق لـ bytes(body or b"")).
 * - الطابع الزمني بالثواني ويُوقَّع كنص كما يُرسل، والخادم يقبل نافذة ±120 ثانية
 *   حول ساعته (TIMESTAMP_WINDOW = 120.0).
 * - رقم التسلسل عدّ صحيح بتصاعد رتيب صارم لكل جهاز (يجب أن يتجاوز آخر رقم
 *   مقبول)، ورفضه يقع بعد إثبات التوقيع فقط. لذلك يجب أن يبقى العدّاد بعد إعادة
 *   تشغيل التطبيق عبر SequenceStore (تنفيذ الجهاز: SharedPreferences).
 * - النونس نص فريد لكل طلب ضمن سجل عمره 300 ثانية وسقف 4096 لكل جهاز؛ هنا
 *   نونس عشوائي 16 بايت سداسي من SecureRandom.
 * - تدوير المفتاح من جهة المالك: العميل يستخدم المفتاح الحالي فقط؛ المفتاح
 *   السابق يبقى مقبولًا لدى الخادم خلال مهلة PREV_KEY_GRACE = 600 ثانية.
 * الأجهزة المربوطة قبل هذه الطبقة (بلا مفتاح) تعمل بلا ترويسات توقيع، وعند
 * تمرير RequestSigner إلى VeioApiClient تُضاف الترويسات لكل طلب آليًا.
 */
object RequestSigningProtocol {
    /** نسخة العقد — تطابق SIGNING_VERSION على الخادم للتوثيق والتتبع. */
    const val SIGNING_VERSION = 1

    const val SIGN_KEY_HEADER = "X-VEIO-Key-Id"
    const val SIGN_TS_HEADER = "X-VEIO-Timestamp"
    const val SIGN_NONCE_HEADER = "X-VEIO-Nonce"
    const val SIGN_SEQ_HEADER = "X-VEIO-Sequence"
    const val SIGN_HEADER = "X-VEIO-Signature"

    /** ثوابت الخادم المكررة هنا كمرجع عقد (اختبارات تتحقق من تطابقها). */
    const val TIMESTAMP_WINDOW_SECONDS = 120.0
    const val NONCE_TTL_SECONDS = 300.0
    const val NONCE_CACHE_MAX = 4096
    const val PREV_KEY_GRACE_SECONDS = 600.0

    private const val HEX_DIGITS = "0123456789abcdef"

    /**
     * المسار الموقَّع: نفس سلوك urlparse(self.path).path في الخادم — يقطع query
     * وfragment معًا (أول ? أو # أيهما أسبق).
     */
    fun pathForSigning(rawPath: String): String {
        val queryAt = rawPath.indexOf('?')
        val fragmentAt = rawPath.indexOf('#')
        var end = rawPath.length
        if (queryAt >= 0 && queryAt < end) end = queryAt
        if (fragmentAt >= 0 && fragmentAt < end) end = fragmentAt
        return rawPath.substring(0, end)
    }

    /** النص القانوني الموحَّد الذي يُوقَّع بـ HMAC-SHA256 (سطور بفواصل سطر جديدة). */
    fun canonicalString(
        method: String,
        path: String,
        timestamp: String,
        nonce: String,
        sequence: String,
        bodySha256Hex: String
    ): String {
        return method.uppercase() + "\n" + path + "\n" + timestamp + "\n" + nonce + "\n" + sequence + "\n" + bodySha256Hex
    }

    /** هاش SHA-256 السداسي الصغير لبايتات الجسم الخام (فارغ مسموح). */
    fun bodyDigest(body: ByteArray): String = sha256Hex(body)

    fun sha256Hex(bytes: ByteArray): String =
        toHex(MessageDigest.getInstance("SHA-256").digest(bytes))

    fun hmacSha256Hex(key: ByteArray, text: String): String {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(key, "HmacSHA256"))
        return toHex(mac.doFinal(text.toByteArray(Charsets.UTF_8)))
    }

    /** توقيع طلب كامل بنفس خوارزمية verify_request/sign_request على الخادم. */
    fun signRequest(
        key: String,
        method: String,
        path: String,
        timestamp: String,
        nonce: String,
        sequence: String,
        body: ByteArray
    ): String {
        val text = canonicalString(method, path, timestamp, nonce, sequence, bodyDigest(body))
        return hmacSha256Hex(key.toByteArray(Charsets.UTF_8), text)
    }

    fun toHex(bytes: ByteArray): String {
        val out = StringBuilder(bytes.size * 2)
        for (byte in bytes) {
            val value = byte.toInt() and 0xFF
            out.append(HEX_DIGITS[value ushr 4])
            out.append(HEX_DIGITS[value and 0x0F])
        }
        return out.toString()
    }
}

/** مادة التوقيع المسلَّمة مرة واحدة عند الاقتران (id + مفتاح url-safe). */
data class SigningMaterial(
    val keyId: String,
    val key: String
)

/** مصدر نونس فريد لكل طلب. */
fun interface NonceSource {
    fun nextNonce(): String
}

/**
 * تخزين عدّاد التسلسل — يجب أن ينجو من إعادة تشغيل العملية لأن الخادم يرفض أي
 * رقم لا يتجاوز آخر رقم مقبول. تنفيذ الجهاز: SharedPreferences بجهاز حقيقي.
 */
interface SequenceStore {
    fun loadLastSequence(): Long
    fun saveSequence(value: Long)
}

/** مصدر أرقام تسلسل بتصاعد رتيب صارم مربوط بمخزن. */
interface SequenceSource {
    fun nextSequence(): String
}

/** عدّاد تسلسل آمن خيطيًا: كل استدعاء يزيد ويحفظ فورًا قبل إرجاع الرقم. */
class MonotonicSequenceSource(
    private val store: SequenceStore
) : SequenceSource {
    private val lock = Any()

    override fun nextSequence(): String {
        synchronized(lock) {
            val next = store.loadLastSequence() + 1L
            store.saveSequence(next)
            return next.toString()
        }
    }
}

/** مخزن تسلسل بالذاكرة (اختبارات JVM فقط؛ على الجهاز استخدم تخزينًا دائمًا). */
class InMemorySequenceStore(
    startValue: Long = 0L
) : SequenceStore {
    private var last: Long = startValue

    override fun loadLastSequence(): Long = last

    override fun saveSequence(value: Long) {
        last = value
    }
}

/** نونس عشوائي 16 بايت سداسي (32 حرفًا) لكل طلب. */
class SecureRandomNonceSource(
    private val random: SecureRandom = SecureRandom()
) : NonceSource {
    override fun nextNonce(): String {
        val bytes = ByteArray(16)
        random.nextBytes(bytes)
        return RequestSigningProtocol.toHex(bytes)
    }
}

/**
 * موقِّع الطلبات: يُنشأ بمادة التوقيع بعد الاقتران، وكل نداء signingHeaders
 * يرجع الترويسات الخمس الجاهزة للطلب. الطابع الزمني يُؤخذ من مزوّد الوقت
 * (قابل للحقن في الاختبارات)، والتسلسل عبر SequenceSource لضمان الرتيبية.
 */
class RequestSigner(
    private val material: SigningMaterial,
    private val sequenceSource: SequenceSource,
    private val nonceSource: NonceSource = SecureRandomNonceSource(),
    private val epochSeconds: () -> Long = { System.currentTimeMillis() / 1000L }
) {
    init {
        require(material.keyId.isNotBlank()) { "معرّف مفتاح التوقيع مطلوب." }
        require(material.key.isNotBlank()) { "مفتاح التوقيع مطلوب." }
    }

    val keyId: String
        get() = material.keyId

    /**
     * الترويسات الخمس لهذا الطلب. الجسم الفارغ يُوقَّع كهاش مصفوفة فارغة تمامًا
     * كما يفعل الخادم مع bytes(body or b"").
     */
    fun signingHeaders(
        method: String,
        rawPath: String,
        body: ByteArray = ByteArray(0)
    ): Map<String, String> {
        val timestamp = epochSeconds().toString()
        val nonce = nonceSource.nextNonce()
        val sequence = sequenceSource.nextSequence()
        val path = RequestSigningProtocol.pathForSigning(rawPath)
        val signature = RequestSigningProtocol.signRequest(
            material.key, method, path, timestamp, nonce, sequence, body
        )
        val headers = LinkedHashMap<String, String>()
        headers[RequestSigningProtocol.SIGN_KEY_HEADER] = material.keyId
        headers[RequestSigningProtocol.SIGN_TS_HEADER] = timestamp
        headers[RequestSigningProtocol.SIGN_NONCE_HEADER] = nonce
        headers[RequestSigningProtocol.SIGN_SEQ_HEADER] = sequence
        headers[RequestSigningProtocol.SIGN_HEADER] = signature
        return headers
    }
}
