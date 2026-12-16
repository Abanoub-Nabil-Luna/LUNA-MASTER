package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.security.MessageDigest
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/**
 * اختبارات JVM نقية لطبقة توقيع الطلبات (بلا جهاز ولا شبكة ولا org.json).
 *
 * مرجع التصحيح:
 * - متجهات HMAC-SHA256 القياسية من RFC 4231 (الحالات 1 و2 و3).
 * - متجهات SHA-256 القياسية (NIST FIPS 180: السلسلة الفارغة، "abc"، الرسالة
 *   ذات 448 بت).
 * - إعادة اشتقاق تركيبية مستقلة للترويسات بخطوات الخادم نفسها عبر
 *   javax.crypto مباشرة (بلا استدعاء دوال الكائن الذي يُختبر في الاشتقاق).
 *
 * ملاحظة صدق: هذه اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب)؛
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*RequestSigningTest*"
 */
class RequestSigningTest {

    // ---------- متجهات خارجية للعناصر الأولية (RFC 4231 / NIST) ----------

    @Test
    fun hmacSha256Hex_matchesRfc4231Case1() {
        val key = ByteArray(20) { 0x0b }
        val expected = "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"
        assertEquals(expected, RequestSigningProtocol.hmacSha256Hex(key, "Hi There"))
    }

    @Test
    fun hmacSha256Hex_matchesRfc4231Case2() {
        val expected = "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"
        assertEquals(
            expected,
            RequestSigningProtocol.hmacSha256Hex(
                "Jefe".toByteArray(Charsets.UTF_8),
                "what do ya want for nothing?"
            )
        )
    }

    @Test
    fun hmacSha256Hex_matchesRfc4231Case3() {
        val key = ByteArray(20) { 0xaa.toByte() }
        val data = ByteArray(50) { 0xdd.toByte() }
        val expected = "773ea91e36800e46854db8ebd09181a72959098b3ef8c122d9635514ced565fe"
        assertEquals(expected, RequestSigningProtocol.hmacSha256Hex(key, String(data, Charsets.ISO_8859_1)))
    }

    @Test
    fun sha256Hex_emptyInputMatchesKnownVector() {
        val expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        assertEquals(expected, RequestSigningProtocol.sha256Hex(ByteArray(0)))
        assertEquals(expected, RequestSigningProtocol.bodyDigest(ByteArray(0)))
    }

    @Test
    fun sha256Hex_abcMatchesKnownVector() {
        val expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        assertEquals(expected, RequestSigningProtocol.sha256Hex("abc".toByteArray(Charsets.UTF_8)))
    }

    @Test
    fun sha256Hex_448BitMessageMatchesKnownVector() {
        val message = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"
        val expected = "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"
        assertEquals(expected, RequestSigningProtocol.sha256Hex(message.toByteArray(Charsets.UTF_8)))
    }

    @Test
    fun toHex_coversZeroHighAndLowNibbles() {
        assertEquals("000aff", RequestSigningProtocol.toHex(byteArrayOf(0x00, 0x0a, 0xff.toByte())))
        assertEquals("ff", RequestSigningProtocol.toHex(byteArrayOf(0xff.toByte())))
        assertEquals("80", RequestSigningProtocol.toHex(byteArrayOf(0x80.toByte())))
        assertEquals("01", RequestSigningProtocol.toHex(byteArrayOf(1)))
        assertEquals("", RequestSigningProtocol.toHex(ByteArray(0)))
    }

    // ---------- عقد النص القانوني والمسار ----------

    @Test
    fun canonicalString_exactSixLineFormat() {
        val canonical = RequestSigningProtocol.canonicalString(
            "post", "/v1/voice", "1800000000", "nonce-1", "7",
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        )
        val expected = "POST" + "\n" + "/v1/voice" + "\n" + "1800000000" + "\n" + "nonce-1" + "\n" + "7" + "\n" +
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        assertEquals(expected, canonical)
        assertEquals(6, canonical.split("\n").size)
    }

    @Test
    fun canonicalString_uppercasesMethodOnly() {
        val lower = RequestSigningProtocol.canonicalString("get", "/v1/history", "1", "n", "1", "d")
        val upper = RequestSigningProtocol.canonicalString("GET", "/v1/history", "1", "n", "1", "d")
        assertEquals(upper, lower)
        assertTrue(lower.startsWith("GET\n"))
        // المسار والقيم الأخرى تبقى كما هي بلا تحويل حالة.
        assertTrue(lower.contains("/v1/history"))
    }

    @Test
    fun pathForSigning_stripsQueryAndFragment() {
        assertEquals("/v1/history", RequestSigningProtocol.pathForSigning("/v1/history?limit=80"))
        assertEquals("/v1/history", RequestSigningProtocol.pathForSigning("/v1/history"))
        assertEquals("/v1/pc", RequestSigningProtocol.pathForSigning("/v1/pc?action=list_dir&x=1"))
        assertEquals("/v1/files", RequestSigningProtocol.pathForSigning("/v1/files?a=1#frag"))
        assertEquals("/v1/files", RequestSigningProtocol.pathForSigning("/v1/files#frag"))
        assertEquals("/a", RequestSigningProtocol.pathForSigning("/a#b?c"))
        assertEquals("", RequestSigningProtocol.pathForSigning("?x=1"))
        assertEquals("", RequestSigningProtocol.pathForSigning("#f"))
        assertEquals("", RequestSigningProtocol.pathForSigning(""))
    }

    // ---------- توقيع الطلب (تركيب مستقل بأسلوب الخادم) ----------

    @Test
    fun signRequest_matchesIndependentServerRecipe() {
        val body = "\"{\"text\":\"مرحبا\"}\".toByteArray(Charsets.UTF_8)
        val digestHex = RequestSigningProtocol.toHex(MessageDigest.getInstance("SHA-256").digest(body))
        val timestamp = "1800000000"
        val nonce = "abc123"
        val sequence = "42"
        val key = "url-safe-secret-key"
        val canonical = "POST" + "\n" + "/v1/chat" + "\n" + timestamp + "\n" + nonce + "\n" + sequence + "\n" + digestHex
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(key.toByteArray(Charsets.UTF_8), "HmacSHA256"))
        val expected = RequestSigningProtocol.toHex(mac.doFinal(canonical.toByteArray(Charsets.UTF_8)))
        assertEquals(
            expected,
            RequestSigningProtocol.signRequest(key, "POST", "/v1/chat", timestamp, nonce, sequence, body)
        )
    }

    @Test
    fun signRequest_deterministicAndBodySensitive() {
        val first = RequestSigningProtocol.signRequest("k", "POST", "/v1/voice", "1", "n", "1", byteArrayOf(1, 2, 3))
        val again = RequestSigningProtocol.signRequest("k", "POST", "/v1/voice", "1", "n", "1", byteArrayOf(1, 2, 3))
        assertEquals(first, again)
        assertNotEquals(first, RequestSigningProtocol.signRequest("k", "POST", "/v1/voice", "1", "n", "1", byteArrayOf(1, 2, 4)))
        assertNotEquals(first, RequestSigningProtocol.signRequest("k2", "POST", "/v1/voice", "1", "n", "1", byteArrayOf(1, 2, 3)))
    }

    @Test
    fun signRequest_emptyBodyEqualsEmptyDigestRecipe() {
        val emptyDigest = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        val canonical = "GET" + "\n" + "/v1/history" + "\n" + "1000" + "\n" + "n" + "\n" + "1" + "\n" + emptyDigest
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec("kk".toByteArray(Charsets.UTF_8), "HmacSHA256"))
        val expected = RequestSigningProtocol.toHex(mac.doFinal(canonical.toByteArray(Charsets.UTF_8)))
        assertEquals(expected, RequestSigningProtocol.signRequest("kk", "GET", "/v1/history", "1000", "n", "1", ByteArray(0)))
    }

    @Test
    fun bodyDigest_arabicUtf8StableAndDistinct() {
        val arabic = RequestSigningProtocol.bodyDigest("مرحبا".toByteArray(Charsets.UTF_8))
        val latin = RequestSigningProtocol.bodyDigest("hello".toByteArray(Charsets.UTF_8))
        assertEquals(64, arabic.length)
        assertTrue(arabic.matches(Regex("[0-9a-f]{64}")))
        assertEquals(arabic, RequestSigningProtocol.bodyDigest("مرحبا".toByteArray(Charsets.UTF_8)))
        assertNotEquals(arabic, latin)
    }

    // ---------- ترويسات الموقِّع ----------

    @Test
    fun signingHeaders_containExactlyTheFiveContractHeaders() {
        val signer = fixedSigner()
        val headers = signer.signingHeaders("POST", "/v1/chat", ByteArray(0))
        assertEquals(5, headers.size)
        assertEquals(
            setOf(
                RequestSigningProtocol.SIGN_KEY_HEADER,
                RequestSigningProtocol.SIGN_TS_HEADER,
                RequestSigningProtocol.SIGN_NONCE_HEADER,
                RequestSigningProtocol.SIGN_SEQ_HEADER,
                RequestSigningProtocol.SIGN_HEADER
            ),
            headers.keys
        )
    }

    @Test
    fun signingHeaders_carryInjectedClockNonceAndSequence() {
        val signer = fixedSigner()
        val headers = signer.signingHeaders("POST", "/v1/voice", ByteArray(0))
        assertEquals("k0a1b2c3d4e5", headers[RequestSigningProtocol.SIGN_KEY_HEADER])
        assertEquals("1800000000", headers[RequestSigningProtocol.SIGN_TS_HEADER])
        assertEquals("nonce-fixed-0001", headers[RequestSigningProtocol.SIGN_NONCE_HEADER])
        assertEquals("1", headers[RequestSigningProtocol.SIGN_SEQ_HEADER])
    }

    @Test
    fun signingHeaders_signPathWithoutQuery() {
        val signer = fixedSigner()
        val withQuery = signer.signingHeaders("GET", "/v1/history?limit=80", ByteArray(0))
        val withoutQuery = signer.signingHeaders("GET", "/v1/history", ByteArray(0))
        assertEquals(withoutQuery[RequestSigningProtocol.SIGN_HEADER], withQuery[RequestSigningProtocol.SIGN_HEADER])
    }

    @Test
    fun signingHeaders_sequenceAdvancesAcrossCalls() {
        val signer = fixedSigner()
        val first = signer.signingHeaders("POST", "/v1/chat", ByteArray(0))
        val second = signer.signingHeaders("POST", "/v1/chat", ByteArray(0))
        assertEquals("1", first[RequestSigningProtocol.SIGN_SEQ_HEADER])
        assertEquals("2", second[RequestSigningProtocol.SIGN_SEQ_HEADER])
        assertNotEquals(first[RequestSigningProtocol.SIGN_HEADER], second[RequestSigningProtocol.SIGN_HEADER])
    }

    @Test
    fun signingHeaders_emptyBodyDefaults() {
        val signer = fixedSigner()
        val explicit = signer.signingHeaders("GET", "/v1/devices", ByteArray(0))
        assertEquals(5, explicit.size)
        assertTrue(explicit[RequestSigningProtocol.SIGN_HEADER]!!.matches(Regex("[0-9a-f]{64}")))
    }

    @Test
    fun signer_rejectsBlankKeyMaterial() {
        val store = InMemorySequenceStore(0L)
        try {
            RequestSigner(SigningMaterial("", "key"), MonotonicSequenceSource(store))
            fail("معرّف مفتاح فارغ يجب أن يُرفض")
        } catch (expected: IllegalArgumentException) {
            assertTrue(expected.message!!.isNotBlank())
        }
        try {
            RequestSigner(SigningMaterial("kid", "  "), MonotonicSequenceSource(store))
            fail("مفتاح فارغ يجب أن يُرفض")
        } catch (expected: IllegalArgumentException) {
            assertTrue(expected.message!!.isNotBlank())
        }
    }

    // ---------- عدّاد التسلسل الرتيب ----------

    @Test
    fun monotonicSequenceSource_strictlyIncreasingAndSurvivesRestart() {
        val store = InMemorySequenceStore(0L)
        val source = MonotonicSequenceSource(store)
        assertEquals("1", source.nextSequence())
        assertEquals("2", source.nextSequence())
        assertEquals("3", source.nextSequence())
        assertEquals(3L, store.loadLastSequence())
        // محاكاة إعادة تشغيل العملية: عدّاد جديد على نفس المخزن يكمل التصاعد.
        val restarted = MonotonicSequenceSource(store)
        assertEquals("4", restarted.nextSequence())
        assertEquals(4L, store.loadLastSequence())
    }

    @Test
    fun monotonicSequenceSource_continuesFromExistingStoreValue() {
        val source = MonotonicSequenceSource(InMemorySequenceStore(1000L))
        assertEquals("1001", source.nextSequence())
    }

    @Test
    fun monotonicSequenceSource_threadSafeNoGapsOrDuplicates() {
        val store = InMemorySequenceStore(100L)
        val source = MonotonicSequenceSource(store)
        val pool = Executors.newFixedThreadPool(8)
        val seen = ConcurrentHashMap.newKeySet<String>()
        val start = CountDownLatch(1)
        val done = CountDownLatch(8)
        repeat(8) {
            pool.submit {
                try {
                    start.await()
                    repeat(25) { seen.add(source.nextSequence()) }
                } catch (error: InterruptedException) {
                    Thread.currentThread().interrupt()
                } finally {
                    done.countDown()
                }
            }
        }
        start.countDown()
        assertTrue(done.await(10, TimeUnit.SECONDS))
        pool.shutdown()
        assertEquals(200, seen.size)
        assertEquals(300L, store.loadLastSequence())
    }

    // ---------- النونس ----------

    @Test
    fun secureRandomNonceSource_hex32AndUnique() {
        val source = SecureRandomNonceSource()
        val seen = HashSet<String>()
        repeat(500) {
            val nonce = source.nextNonce()
            assertEquals(32, nonce.length)
            assertTrue(nonce.matches(Regex("[0-9a-f]{32}")))
            seen.add(nonce)
        }
        assertEquals(500, seen.size)
    }

    // ---------- ثوابت العقد مقابل الخادم ----------

    @Test
    fun protocolConstants_matchServerContract() {
        assertEquals(1, RequestSigningProtocol.SIGNING_VERSION)
        assertEquals(120.0, RequestSigningProtocol.TIMESTAMP_WINDOW_SECONDS, 0.0)
        assertEquals(300.0, RequestSigningProtocol.NONCE_TTL_SECONDS, 0.0)
        assertEquals(4096, RequestSigningProtocol.NONCE_CACHE_MAX)
        assertEquals(600.0, RequestSigningProtocol.PREV_KEY_GRACE_SECONDS, 0.0)
        assertEquals("X-VEIO-Key-Id", RequestSigningProtocol.SIGN_KEY_HEADER)
        assertEquals("X-VEIO-Timestamp", RequestSigningProtocol.SIGN_TS_HEADER)
        assertEquals("X-VEIO-Nonce", RequestSigningProtocol.SIGN_NONCE_HEADER)
        assertEquals("X-VEIO-Sequence", RequestSigningProtocol.SIGN_SEQ_HEADER)
        assertEquals("X-VEIO-Signature", RequestSigningProtocol.SIGN_HEADER)
    }

    // ---------- أدوات ----------

    /** موقِّع ثابت التوقيت والنونس والتسلسل لاختبارات حتمية. */
    private fun fixedSigner(): RequestSigner {
        val material = SigningMaterial("k0a1b2c3d4e5", "test-signing-key")
        var nonceCounter = 0
        return RequestSigner(
            material,
            MonotonicSequenceSource(InMemorySequenceStore(0L)),
            { nonceCounter += 1; "nonce-fixed-" + String.format("%04d", nonceCounter) },
            { 1_800_000_000L }
        )
    }
}
