package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات JVM نقية لنموذج اختيار المرفقات (نظام #21).
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*AttachmentPickerModelTest*"
 */
class AttachmentPickerModelTest {

    private val jpegMagic = byteArrayOf(0xFF.toByte(), 0xD8.toByte(), 0xFF.toByte(), 0xE0.toByte())
    private val pngMagic = byteArrayOf(
        0x89.toByte(), 0x50.toByte(), 0x4E.toByte(), 0x47.toByte(),
        0x0D.toByte(), 0x0A.toByte(), 0x1A.toByte(), 0x0A.toByte()
    )
    private val pdfMagic = "%PDF-1.7".toByteArray(Charsets.US_ASCII)
    private val textMagic = "just plain text".toByteArray(Charsets.US_ASCII)

    private fun candidate(
        name: String = "photo.jpg",
        declared: String = "image/jpeg",
        size: Long = 1000L,
        magic: ByteArray = jpegMagic
    ): AttachmentCandidate = AttachmentCandidate(name, declared, size, magic)

    private fun accept(result: AttachmentPickResult): PickedAttachment {
        assertTrue("كان يجب القبول: " + (result as? AttachmentPickResult.Rejected)?.reason, result is AttachmentPickResult.Accepted)
        return (result as AttachmentPickResult.Accepted).attachment
    }

    private fun rejectReason(result: AttachmentPickResult): String {
        assertTrue("كان يجب الرفض", result is AttachmentPickResult.Rejected)
        return (result as AttachmentPickResult.Rejected).reason
    }

    // ---------- القبول ----------

    @Test
    fun acceptsJpegByMagic() {
        val model = AttachmentPickerModel()
        val picked = accept(model.pick(candidate()))
        assertEquals("image/jpeg", picked.mime)
        assertEquals("photo.jpg", picked.fileName)
        assertEquals(1000L, picked.sizeBytes)
    }

    @Test
    fun acceptsPngAndPdf() {
        val model = AttachmentPickerModel()
        accept(model.pick(candidate(name = "a.png", declared = "image/png", magic = pngMagic)))
        accept(model.pick(candidate(name = "b.pdf", declared = "application/pdf", magic = pdfMagic)))
        assertEquals(2, model.current.size)
    }

    @Test
    fun magicCorrectsSpoofedDeclaredMime() {
        val model = AttachmentPickerModel()
        val picked = accept(model.pick(candidate(name = "fake.png", declared = "image/png", magic = jpegMagic)))
        assertEquals("image/jpeg", picked.mime)
    }

    @Test
    fun declaredUsedOnlyWhenMagicUnknown() {
        val model = AttachmentPickerModel()
        val picked = accept(model.pick(candidate(magic = ByteArray(0))))
        assertEquals("image/jpeg", picked.mime)
    }

    // ---------- الرفض ----------

    @Test
    fun rejectsEmptyFile() {
        val model = AttachmentPickerModel()
        assertTrue(rejectReason(model.pick(candidate(size = 0L))).contains("فارغ"))
        assertTrue(rejectReason(model.pick(candidate(size = -1L))).contains("فارغ"))
    }

    @Test
    fun rejectsOversizeImageWithHumanLimit() {
        val model = AttachmentPickerModel()
        val reason = rejectReason(model.pick(candidate(size = 3L * 1024 * 1024 + 1)))
        assertTrue(reason.contains("ميجابايت"))
    }

    @Test
    fun rejectsOversizePdfAboveSevenMb() {
        val model = AttachmentPickerModel()
        val reason = rejectReason(model.pick(candidate(name = "b.pdf", declared = "application/pdf", size = 8L * 1024 * 1024, magic = pdfMagic)))
        assertTrue(reason.contains("الحد"))
    }

    @Test
    fun rejectsUnknownType() {
        val model = AttachmentPickerModel()
        assertTrue(rejectReason(model.pick(candidate(declared = "application/zip", magic = textMagic))).contains("غير مدعوم"))
    }

    @Test
    fun rejectsSpoofedImageWithTextContent() {
        val model = AttachmentPickerModel()
        assertTrue(rejectReason(model.pick(candidate(magic = textMagic))).contains("غير معروف"))
    }

    @Test
    fun redirectsAudioToVoiceScreen() {
        val model = AttachmentPickerModel()
        val oggMagic = "OggSxx".toByteArray(Charsets.US_ASCII)
        assertTrue(rejectReason(model.pick(candidate(declared = "audio/ogg", magic = oggMagic))).contains("الرسائل الصوتية"))
    }

    @Test
    fun rejectsMoreThanFourAttachments() {
        val model = AttachmentPickerModel()
        repeat(4) { index -> accept(model.pick(candidate(name = "p" + index + ".jpg", size = 100L + index))) }
        assertFalse(model.canAddMore)
        assertTrue(rejectReason(model.pick(candidate(name = "p9.jpg"))).contains("الحد الأقصى"))
    }

    @Test
    fun rejectsExactDuplicate() {
        val model = AttachmentPickerModel()
        accept(model.pick(candidate()))
        assertTrue(rejectReason(model.pick(candidate())).contains("مضاف بالفعل"))
        assertTrue(model.canAddMore)
    }

    @Test
    fun rejectsBlankDisplayName() {
        val model = AttachmentPickerModel()
        assertTrue(rejectReason(model.pick(candidate(name = "   "))).contains("اسم الملف"))
    }

    // ---------- الإدارة ----------

    @Test
    fun removeAtAndClear() {
        val model = AttachmentPickerModel()
        accept(model.pick(candidate(name = "a.jpg")))
        accept(model.pick(candidate(name = "b.jpg", size = 200L)))
        assertTrue(model.removeAt(0))
        assertEquals("b.jpg", model.current[0].fileName)
        assertFalse(model.removeAt(5))
        model.clear()
        assertEquals(0, model.current.size)
        assertTrue(model.canAddMore)
    }

    // ---------- تنظيف الأسماء ----------

    @Test
    fun sanitizeFileName_stripsControlCharsAndCapsLength() {
        assertEquals("a b c.jpg", AttachmentPickerModel.sanitizeFileName("a\n\tb\r c.jpg"))
        val longName = "x".repeat(200) + ".jpg"
        assertEquals(80, AttachmentPickerModel.sanitizeFileName(longName).length)
        assertEquals("", AttachmentPickerModel.sanitizeFileName("\n\r\t"))
    }

    // ---------- التهيئة ----------

    @Test
    fun rejectsZeroMaxAttachments() {
        try {
            AttachmentPickerModel(maxAttachments = 0)
            org.junit.Assert.fail("كان يجب رفض الصفر")
        } catch (expected: IllegalArgumentException) {
            assertTrue(expected.message!!.isNotBlank())
        }
    }
}
