package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionTextScalerTest {

    private val s = CompanionTextScaler()

    @Test
    fun scaleBoundaries() {
        assertEquals(0.85f, s.scaleFor(0))
        assertEquals(1.0f, s.scaleFor(1))
        assertEquals(1.2f, s.scaleFor(2))
        assertEquals(1.45f, s.scaleFor(3))
        assertEquals(1.7f, s.scaleFor(4))
    }

    @Test
    fun outOfRangeFallsToNormal() {
        assertEquals(1.0f, s.scaleFor(-1))
        assertEquals(1.0f, s.scaleFor(9))
        assertEquals(CompanionTextScaler.Size.NORMAL, s.sizeFor(99))
    }

    @Test
    fun lineCharsShrinkWithSize() {
        assertTrue(s.maxLineChars(0) > s.maxLineChars(4))
        assertEquals(42, s.maxLineChars(1))
        assertEquals(26, s.maxLineChars(4))
    }

    @Test
    fun fitLineCaps() {
        assertEquals("قصير", s.fitLine("قصير", 1))
        val long = "ا".repeat(50)
        val fitted = s.fitLine(long, 4)
        assertEquals(26, fitted.length)
        assertTrue(fitted.endsWith("…"))
    }

    @Test
    fun extraSpacingForLarge() {
        assertFalse(s.needsExtraSpacing(0))
        assertFalse(s.needsExtraSpacing(2))
        assertTrue(s.needsExtraSpacing(3))
        assertTrue(s.needsExtraSpacing(4))
    }

    @Test
    fun sizeLabelsArabic() {
        assertEquals("صغير", CompanionTextScaler.Size.SMALL.label)
        assertEquals("أقصى", CompanionTextScaler.Size.XXL.label)
    }
}

class AccessibilityLabelsTest {

    private val a = AccessibilityLabels()

    @Test
    fun sendButtonReflectsState() {
        assertTrue(a.forState("send_button", "ready").text.contains("جاهزة"))
        assertTrue(a.forState("send_button", "empty").text.contains("معطل"))
    }

    @Test
    fun recordButtonDescribesRecording() {
        assertTrue(a.forState("record_button", "recording").text.contains("للإيقاف"))
        assertTrue(a.forState("record_button", "ready").text.contains("جاهز"))
    }

    @Test
    fun attachmentLimitExplained() {
        assertTrue(a.forState("attachment_button", "max").text.contains("أربعة"))
    }

    @Test
    fun togglesAnnounceState() {
        assertTrue(a.forState("notifications_toggle", "on").text.contains("مفعل"))
        assertTrue(a.forState("notifications_toggle", "off").text.contains("معطل"))
        assertTrue(a.forState("sync_toggle", "on").text.contains("مفعل"))
    }

    @Test
    fun unknownFallsBackSafe() {
        val l = a.forState("mystery", "x")
        assertTrue(l.text.contains("mystery"))
        assertTrue(l.text.isNotBlank())
    }

    @Test
    fun staticLabelsPresent() {
        val ids = a.staticLabels().map { it.id }
        assertTrue(ids.contains("pairing_code"))
        assertTrue(ids.contains("diagnostics"))
    }

    @Test
    fun sanityPasses() {
        assertTrue(a.sanityAll())
    }
}
