package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

/**
 * اختبار JVM نقي (بلا جهاز ولا محاكي ولا شبكة) لسياسة مرفقات الشات،
 * بنمط EndpointValidatorTest. يغطي: المسار، الأنواع المسموحة، حد الحجم
 * بعد base64، عدد المرفقات، وأسماء الملفات غير الآمنة.
 */
class AttachmentUploadPolicyTest {

    private fun attachment(name: String, mime: String, size: Int): ChatAttachment {
        return ChatAttachment(name, mime, ByteArray(size) { 1 })
    }

    @Test
    fun chatPathMatchesExistingServerRoute() {
        assertEquals("/v1/chat", AttachmentUploadPolicy.CHAT_PATH)
    }

    @Test
    fun allowedMimesMatchServerWhitelist() {
        assertEquals(
            setOf("image/jpeg", "image/png", "image/webp", "application/pdf"),
            AttachmentUploadPolicy.ALLOWED_MIMES
        )
    }

    @Test
    fun preparesValidImageAttachment() {
        val prepared = AttachmentUploadChecks.prepare(
            ChatAttachment("photo.png", "image/png", byteArrayOf(1, 2, 3, 4))
        )
        assertEquals("photo.png", prepared.fileName)
        assertEquals("image/png", prepared.mime)
        assertEquals("AQIDBA==", prepared.base64Data)
    }

    @Test
    fun normalizesMimeCase() {
        val prepared = AttachmentUploadChecks.prepare(
            ChatAttachment("scan.PDF", "APPLICATION/PDF", byteArrayOf(9))
        )
        assertEquals("application/pdf", prepared.mime)
    }

    @Test
    fun rejectsUnsupportedMime() {
        assertThrows(IllegalArgumentException::class.java) {
            AttachmentUploadChecks.prepare(attachment("note.txt", "text/plain", 4))
        }
        assertThrows(IllegalArgumentException::class.java) {
            AttachmentUploadChecks.prepare(attachment("voice.mp3", "audio/mpeg", 4))
        }
    }

    @Test
    fun imageBase64BoundaryMatchesServerLimit() {
        val exact = ByteArray(AttachmentUploadPolicy.MAX_IMAGE_B64_CHARS / 4 * 3)
        val encoded = AttachmentUploadChecks.encode(exact, "image/jpeg")
        assertEquals(AttachmentUploadPolicy.MAX_IMAGE_B64_CHARS, encoded.length)
        assertThrows(IllegalArgumentException::class.java) {
            AttachmentUploadChecks.encode(ByteArray(exact.size + 1), "image/jpeg")
        }
    }

    @Test
    fun pdfLimitIsLargerThanImageLimit() {
        assertEquals(9 * 1024 * 1024, AttachmentUploadChecks.base64LimitFor("application/pdf"))
        assertEquals(4 * 1024 * 1024, AttachmentUploadChecks.base64LimitFor("image/jpeg"))
    }

    @Test
    fun rejectsEmptyBytes() {
        assertThrows(IllegalArgumentException::class.java) {
            AttachmentUploadChecks.prepare(attachment("empty.png", "image/png", 0))
        }
    }

    @Test
    fun rejectsUnsafeFileNames() {
        for (name in arrayOf("../secret.pdf", "a/b.jpg", "a" + "\\" + "b.jpg", "..", "")) {
            assertThrows(IllegalArgumentException::class.java) {
                AttachmentUploadChecks.prepare(
                    ChatAttachment(name, "image/png", byteArrayOf(1))
                )
            }
        }
    }

    @Test
    fun rejectsMoreThanFourAttachments() {
        val four = listOf(
            attachment("a.jpg", "image/jpeg", 3),
            attachment("b.png", "image/png", 3),
            attachment("c.webp", "image/webp", 3),
            attachment("d.pdf", "application/pdf", 3)
        )
        assertEquals(4, AttachmentUploadChecks.prepareAll(four).size)
        val five = four + attachment("e.jpg", "image/jpeg", 3)
        assertThrows(IllegalArgumentException::class.java) {
            AttachmentUploadChecks.prepareAll(five)
        }
    }

    @Test
    fun rejectsEmptyAttachmentList() {
        assertThrows(IllegalArgumentException::class.java) {
            AttachmentUploadChecks.prepareAll(emptyList())
        }
    }

    @Test
    fun voicePathMatchesNewServerRoute() {
        assertEquals("/v1/voice", AttachmentUploadPolicy.VOICE_PATH)
    }

    @Test
    fun preparesValidVoiceNote() {
        val prepared = AttachmentUploadChecks.prepareVoice("AUDIO/OGG", byteArrayOf(1, 2, 3), 1500)
        assertEquals("audio/ogg", prepared.mime)
        assertEquals(1500, prepared.durationMs)
        assertEquals("AQID", prepared.base64Data)
    }

    @Test
    fun rejectsUnsupportedVoiceMime() {
        assertThrows(IllegalArgumentException::class.java) {
            AttachmentUploadChecks.prepareVoice("audio/flac", byteArrayOf(1), 0)
        }
    }

    @Test
    fun rejectsOversizedVoiceNote() {
        val big = ByteArray(AttachmentUploadPolicy.MAX_VOICE_B64_CHARS) { 1 }
        assertThrows(IllegalArgumentException::class.java) {
            AttachmentUploadChecks.encodeVoice(big, "audio/ogg")
        }
    }

    @Test
    fun clampsInvalidVoiceDurationToZero() {
        val negative = AttachmentUploadChecks.prepareVoice("audio/ogg", byteArrayOf(1), -5)
        assertEquals(0, negative.durationMs)
        val tooLong = AttachmentUploadChecks.prepareVoice(
            "audio/ogg",
            byteArrayOf(1),
            AttachmentUploadPolicy.MAX_VOICE_DURATION_MS + 1
        )
        assertEquals(0, tooLong.durationMs)
    }
}
