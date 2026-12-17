package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية للنص البديل وانتهاء الصلاحية. */
class AltExpiryTest {

    // ——— AttachmentAltTextModel ———

    @Test
    fun imageDescriptionWithDimensions() {
        val m = AttachmentAltTextModel()
        val d = m.describe("image", "1200×800", 500_000)
        assertTrue(d.startsWith("صورة 1200×800"))
        assertTrue(d.contains("488 كيلوبايت"))
    }

    @Test
    fun pdfAndFallback() {
        val m = AttachmentAltTextModel()
        assertTrue(m.describe("pdf", "تقرير", 3 * 1024 * 1024L).contains("ملف تقرير"))
        assertTrue(m.describe("غريب", "", 10).startsWith("مرفق"))
    }

    @Test
    fun capAddsEllipsis() {
        val m = AttachmentAltTextModel(cap = 30)
        val d = m.describe("image", "×".repeat(60), 100)
        assertEquals(30, d.length)
        assertTrue(d.endsWith("…"))
    }

    @Test
    fun humanSizeStages() {
        val m = AttachmentAltTextModel()
        assertEquals("512 بايت", m.humanSize(512))
        assertEquals("1 كيلوبايت", m.humanSize(1024))
        assertEquals("2 ميجابايت", m.humanSize(2 * 1024 * 1024L))
    }

    @Test
    fun needsUserInputRule() {
        val m = AttachmentAltTextModel()
        assertTrue(m.needsUserInput("  "))
        assertFalse(m.needsUserInput("وصف كافٍ هنا"))
    }

    // ——— MessageExpiryModel ———

    @Test
    fun offPresetArmsNothing() {
        val m = MessageExpiryModel()
        assertNull(m.arm("m1", MessageExpiryModel.Preset.OFF, 0))
        assertFalse(m.expired("m1", 999_999))
    }

    @Test
    fun expiryTriggersAndCleans() {
        val m = MessageExpiryModel()
        m.arm("m2", MessageExpiryModel.Preset.ONE_HOUR, 0)
        assertFalse(m.expired("m2", 3_599_999))
        assertTrue(m.expired("m2", 3_600_000))
        assertEquals(0, m.armedCount())
    }

    @Test
    fun countdownFormat() {
        val m = MessageExpiryModel()
        m.arm("m3", MessageExpiryModel.Preset.ONE_HOUR, 0)
        assertEquals("يبقى 59:59", m.countdownText("m3", 1_000))
        assertEquals("", m.countdownText("غير مسجل", 0))
    }

    @Test
    fun disarmKeepsMessage() {
        val m = MessageExpiryModel()
        m.arm("m4", MessageExpiryModel.Preset.ONE_DAY, 0)
        assertTrue(m.disarm("m4"))
        assertFalse(m.expired("m4", Long.MAX_VALUE / 2))
    }

    @Test(expected = IllegalArgumentException::class)
    fun blankIdRejected() {
        MessageExpiryModel().arm(" ", MessageExpiryModel.Preset.ONE_DAY, 0)
    }
}
