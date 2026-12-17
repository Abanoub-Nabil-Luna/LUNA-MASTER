package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات باني الحمولات واستمرارية الطابور (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*UploadPayloadBuilder*" --tests "*UploadQueuePersistence*"
 */
class UploadPayloadBuilderTest {

    private val builder = UploadPayloadBuilder()

    @Test
    fun voicePayloadMatchesServerContract() {
        val bytes = ByteArray(3) { 1 }
        val p = builder.buildVoicePayload(bytes, 30_000, "audio/ogg")
        assertEquals(UploadPayloadBuilder.Kind.VOICE, p.kind)
        assertTrue(p.body.startsWith("{\"voice\":\""))
        assertTrue(p.body.contains("\"duration_ms\":30000"))
        assertTrue(p.body.contains("\"mime\":\"audio/ogg\""))
    }

    @Test
    fun voiceBase64IsStandard() {
        // 3 بايتات {1,2,3} → AQID (قياسي مع padding).
        val p = builder.buildVoicePayload(byteArrayOf(1, 2, 3), 1_000, "audio/ogg")
        assertTrue(p.body.contains("AQID"))
    }

    @Test
    fun unsupportedVoiceMimeRejected() {
        var threw = false
        try { builder.buildVoicePayload(ByteArray(3), 1_000, "audio/x-wav") }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun voiceDurationBounds() {
        var threw = false
        try { builder.buildVoicePayload(ByteArray(3), 0, "audio/ogg") } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
        threw = false
        try { builder.buildVoicePayload(ByteArray(3), 10 * 60 * 1000L + 1, "audio/ogg") }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun voiceOverBase64LimitRejected() {
        // 4MB خام → ~5.33MB base64 > الحد.
        val big = ByteArray(4 * 1024 * 1024)
        var threw = false
        try { builder.buildVoicePayload(big, 1_000, "audio/ogg") }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun attachmentsPayloadWrapsEncodedImages() {
        val p = builder.buildAttachmentsPayload(
            listOf(
                UploadPayloadBuilder.AttachmentInput(byteArrayOf(1, 2, 3), "image/jpeg"),
                UploadPayloadBuilder.AttachmentInput(byteArrayOf(4, 5), "image/png")
            )
        )
        assertEquals(UploadPayloadBuilder.Kind.ATTACHMENTS, p.kind)
        assertTrue(p.body.startsWith("{\"images\":[\""))
        assertTrue(p.body.contains("AQID"))
        assertTrue(p.body.contains("BAU="))
        assertTrue(p.body.endsWith("]}"))
    }

    @Test
    fun moreThanMaxImagesRejected() {
        val items = (1..5).map { UploadPayloadBuilder.AttachmentInput(ByteArray(3), "image/jpeg") }
        var threw = false
        try { builder.buildAttachmentsPayload(items) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun emptyAttachmentsRejected() {
        var threw = false
        try { builder.buildAttachmentsPayload(emptyList()) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun unsupportedAttachmentMimeRejected() {
        var threw = false
        try {
            builder.buildAttachmentsPayload(listOf(UploadPayloadBuilder.AttachmentInput(ByteArray(3), "application/zip")))
        } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun oversizedAttachmentRejected() {
        var threw = false
        try {
            builder.buildAttachmentsPayload(
                listOf(UploadPayloadBuilder.AttachmentInput(ByteArray(4 * 1024 * 1024), "image/jpeg"))
            )
        } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun mimeNormalizedInAttachments() {
        val p = builder.buildAttachmentsPayload(listOf(UploadPayloadBuilder.AttachmentInput(ByteArray(3), " IMAGE/JPEG ")))
        assertTrue(p.body.contains("AQID"))
    }
}

class UploadQueuePersistenceTest {

    private val persistence = UploadQueuePersistence()

    private fun item(kind: String = "voice", status: String = "QUEUED", attempt: Int = 0, size: Long = 100, name: String = "n1") =
        UploadQueuePersistence.QueuedItem(kind, status, attempt, size, name)

    @Test
    fun roundTripPreservesItems() {
        val items = listOf(
            item(attempt = 2, size = 250_000, name = "voice-a"),
            item(kind = "image", status = "IN_FLIGHT", name = "img-b"),
            item(status = "RETRY_WAITING", attempt = 1)
        )
        val text = persistence.serialize(items)
        val restored = persistence.deserialize(text)
        assertEquals(items, restored)
    }

    @Test
    fun emptyQueueRoundTrip() {
        val text = persistence.serialize(emptyList())
        assertEquals(emptyList<UploadQueuePersistence.QueuedItem>(), persistence.deserialize(text))
    }

    @Test
    fun garbageReturnsEmpty() {
        for (bad in listOf("", "not json", "{\"schemaVersion\":1", "{\"items\":\"not-array\"}", "[]")) {
            assertEquals(emptyList<UploadQueuePersistence.QueuedItem>(), persistence.deserialize(bad))
        }
    }

    @Test
    fun wrongSchemaVersionReturnsEmpty() {
        val text = persistence.serialize(listOf(item())).replace("\"schemaVersion\":1", "\"schemaVersion\":2")
        assertEquals(emptyList<UploadQueuePersistence.QueuedItem>(), persistence.deserialize(text))
    }

    @Test
    fun oversizedTextReturnsEmpty() {
        val tiny = UploadQueuePersistence(UploadQueuePersistence.Config(maxTextBytes = 10))
        val text = persistence.serialize(listOf(item()))
        assertEquals(emptyList<UploadQueuePersistence.QueuedItem>(), tiny.deserialize(text))
    }

    @Test
    fun itemMissingFieldsSkipped() {
        val broken = "{\"schemaVersion\":1,\"items\":[{\"kind\":\"voice\"},{\"kind\":\"image\",\"status\":\"QUEUED\",\"attempt\":0,\"sizeBytes\":5,\"logicalName\":\"ok\"}]}"
        val restored = persistence.deserialize(broken)
        assertEquals(1, restored.size)
        assertEquals("ok", restored[0].logicalName)
    }

    @Test
    fun maxItemsCapsReading() {
        val tiny = UploadQueuePersistence(UploadQueuePersistence.Config(maxItems = 2))
        val text = tiny.serialize(listOf(item("a"), item("b"), item("c")))
        assertEquals(2, tiny.deserialize(text).size)
    }

    @Test
    fun negativeValuesRejectedOnParse() {
        val broken = "{\"schemaVersion\":1,\"items\":[{\"kind\":\"voice\",\"status\":\"QUEUED\",\"attempt\":-1,\"sizeBytes\":5,\"logicalName\":\"x\"}]}"
        assertEquals(emptyList<UploadQueuePersistence.QueuedItem>(), persistence.deserialize(broken))
    }

    @Test
    fun specialCharsInNameSurvive() {
        val items = listOf(item(name = "voice \u0623\u0648\u064a \"quoted\""))
        val text = persistence.serialize(items)
        assertEquals(items, persistence.deserialize(text))
    }
}
