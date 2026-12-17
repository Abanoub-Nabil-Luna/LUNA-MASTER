package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ServerCapabilitiesModelTest {

    private val m = ServerCapabilitiesModel()

    private fun full() = ServerCapabilitiesModel.Raw(mapOf(
        "server_version" to "1.2.0",
        "attachments" to true,
        "notifications" to true,
        "pulse" to true,
        "max_body_attachments_bytes" to 20L * 1024 * 1024,
        "rate_per_minute" to 60
    ))

    @Test
    fun fullCapsParsed() {
        val c = m.parse(full())
        assertEquals("1.2.0", c.serverVersion)
        assertTrue(c.supportsAttachments)
        assertTrue(c.supportsNotifications)
        assertTrue(c.supportsPulse)
        assertEquals(20L * 1024 * 1024, c.maxBodyAttachmentsBytes)
        assertEquals(60, c.rateLimitsPerMinute)
    }

    @Test
    fun emptyRawMeansAllOff() {
        val c = m.parse(ServerCapabilitiesModel.Raw(emptyMap()))
        assertFalse(c.supportsAttachments)
        assertFalse(c.supportsNotifications)
        assertFalse(c.supportsPulse)
        assertEquals(0, c.maxBodyAttachmentsBytes)
        assertEquals("", c.serverVersion)
    }

    @Test
    fun attachmentsNeedPositiveCap() {
        val c = m.parse(ServerCapabilitiesModel.Raw(mapOf("attachments" to true)))
        assertFalse(c.supportsAttachments) // قيمة true بلا سقف = مطفأة
    }

    @Test
    fun wrongTypesCoercedSafely() {
        val c = m.parse(ServerCapabilitiesModel.Raw(mapOf(
            "server_version" to 42,
            "max_body_attachments_bytes" to "ليس رقمًا",
            "attachments" to "نعم"
        )))
        assertEquals("", c.serverVersion)
        assertEquals(0L, c.maxBodyAttachmentsBytes)
        assertFalse(c.supportsAttachments)
    }

    @Test
    fun longVersionTruncated() {
        val c = m.parse(ServerCapabilitiesModel.Raw(mapOf("server_version" to "ا".repeat(100))))
        assertEquals(32, c.serverVersion.length)
    }

    @Test
    fun attachmentsUsableBounds() {
        val c = m.parse(full())
        assertTrue(m.attachmentsUsable(c, 1024))
        assertFalse(m.attachmentsUsable(c, 0))
        assertFalse(m.attachmentsUsable(c, 21L * 1024 * 1024))
        val off = m.parse(ServerCapabilitiesModel.Raw(emptyMap()))
        assertFalse(m.attachmentsUsable(off, 1024))
    }

    @Test
    fun lineArabic() {
        val s = m.line(m.parse(full()))
        assertTrue(s.contains("1.2.0"))
        assertTrue(s.contains("مرفقات: نعم"))
        assertTrue(s.contains("20 ميجابايت"))
        val off = m.line(m.parse(ServerCapabilitiesModel.Raw(emptyMap())))
        assertTrue(off.contains("مرفقات: لا"))
        assertTrue(off.contains("غير معلن"))
    }
}

class CompanionCompatCheckerTest {

    private val checker = CompanionCompatChecker()

    private fun caps(
        att: Boolean = true, notif: Boolean = true,
        body: Long = 20L * 1024 * 1024, version: String = "1.0"
    ) = ServerCapabilitiesModel.Capabilities(version, att, notif, false, body, 60)

    private fun needs(att: Boolean = true, notif: Boolean = true, body: Long = 16L * 1024 * 1024) =
        CompanionCompatChecker.ClientNeeds(att, notif, body)

    @Test
    fun fullyCompatible() {
        val r = checker.check(caps(), needs())
        assertEquals(CompanionCompatChecker.Verdict.COMPATIBLE, r.verdict)
        assertTrue(r.notes.isEmpty())
    }

    @Test
    fun missingAttachmentsDegrades() {
        val r = checker.check(caps(att = false), needs())
        assertEquals(CompanionCompatChecker.Verdict.COMPATIBLE_DEGRADED, r.verdict)
        assertTrue(r.notes[0].contains("المرفقات"))
    }

    @Test
    fun smallerBatchCapDegrades() {
        val r = checker.check(caps(body = 8L * 1024 * 1024), needs())
        assertEquals(CompanionCompatChecker.Verdict.COMPATIBLE_DEGRADED, r.verdict)
        assertTrue(r.notes[0].contains("أصغر من خطة العميل"))
    }

    @Test
    fun missingNotificationsDegrades() {
        val r = checker.check(caps(notif = false), needs())
        assertEquals(CompanionCompatChecker.Verdict.COMPATIBLE_DEGRADED, r.verdict)
        assertTrue(r.notes.any { it.contains("الإشعارات") })
    }

    @Test
    fun unannouncedVersionNoted() {
        val r = checker.check(caps(version = ""), needs())
        assertTrue(r.notes.any { it.contains("لم يعلن نسخته") })
        assertEquals(CompanionCompatChecker.Verdict.COMPATIBLE, r.verdict)
    }

    @Test
    fun noNeedsAlwaysCompatible() {
        val r = checker.check(caps(att = false, notif = false), needs(att = false, notif = false))
        assertEquals(CompanionCompatChecker.Verdict.COMPATIBLE, r.verdict)
    }

    @Test
    fun updateScreenOnlyForIncompatible() {
        assertFalse(checker.needsServerUpdateScreen(checker.check(caps(), needs())))
        // INCOMPATIBLE غير منتجة بمساراتنا الحالية — التحقق سلبي مقصود.
        assertFalse(checker.needsServerUpdateScreen(
            checker.check(caps(att = false), needs(att = false))
        ))
    }
}
