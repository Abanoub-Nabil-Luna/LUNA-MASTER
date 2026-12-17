package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MimePreviewGateTest {

    @Test
    fun decisions() {
        val g = MimePreviewGate()
        assertEquals(MimePreviewGate.Decision.THUMBNAIL, g.decide("image", 1000))
        assertEquals(MimePreviewGate.Decision.ICON, g.decide("audio", 1000))
        assertEquals(MimePreviewGate.Decision.BLOCK, g.decide("exe", 1000))
        assertEquals(MimePreviewGate.Decision.BLOCK, g.decide("image", 0))
        assertEquals(MimePreviewGate.Decision.BLOCK, g.decide("image", -5))
        assertEquals(MimePreviewGate.Decision.BLOCK,
            g.decide("image", 26L * 1024 * 1024))
    }

    @Test
    fun privacyMasking() {
        val g = MimePreviewGate()
        g.privacyMode = MimePreviewGate.PrivacyMode.MASKED
        assertEquals(MimePreviewGate.Decision.ICON, g.decide("image", 1000))
        assertEquals(MimePreviewGate.Decision.ICON, g.decide("audio", 1000))
        g.privacyMode = MimePreviewGate.PrivacyMode.NORMAL
        assertEquals(MimePreviewGate.Decision.THUMBNAIL, g.decide("image", 1000))
    }

    @Test
    fun labelsAndBadge() {
        val g = MimePreviewGate()
        assertEquals("صورة", g.labelFor("image"))
        assertEquals("غير معروف", g.labelFor("xyz"))
        assertTrue(g.showSizeBadge(1000))
        assertFalse(g.showSizeBadge(0))
        assertFalse(g.showSizeBadge(1000L * 1024 * 1024))
    }
}

class ExportGateModelTest {

    @Test
    fun exportableRules() {
        val g = ExportGateModel()
        assertTrue(g.isExportable(ExportGateModel.DataType.MESSAGES))
        assertTrue(g.isExportable(ExportGateModel.DataType.DIAGNOSTICS))
        assertFalse(g.isExportable(ExportGateModel.DataType.CREDENTIALS))
    }

    @Test
    fun consentRequired() {
        val g = ExportGateModel()
        val t = g.consentToken(ExportGateModel.DataType.MESSAGES, true, 1000)
        assertEquals(1000, t)
        assertNull(g.consentToken(ExportGateModel.DataType.MESSAGES, false, 1000))
        assertNull(g.consentToken(ExportGateModel.DataType.CREDENTIALS, true, 1000))
    }

    @Test
    fun dailyQuotaAndReasons() {
        val g = ExportGateModel()
        assertTrue(g.reserveBytes(60L * 1024 * 1024))
        assertFalse(g.reserveBytes(50L * 1024 * 1024)) // يتجاوز المتبقي
        assertTrue(g.reserveBytes(40L * 1024 * 1024))
        assertEquals(0, g.remainingToday())
        assertFalse(g.reserveBytes(1))
        g.resetDaily()
        assertEquals(100L * 1024 * 1024, g.remainingToday())
        assertFalse(g.reserveBytes(0))
        assertFalse(g.reserveBytes(-1))
        assertEquals("نوع البيانات هذا حساس وممنوع تصديره",
            g.rejectReason(ExportGateModel.DataType.CREDENTIALS, 10))
        assertNull(g.rejectReason(ExportGateModel.DataType.MESSAGES, 10))
    }
}
