package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NotificationChannelDefaultsTest {

    private val c = NotificationChannelDefaults()

    @Test
    fun requiresPermission() {
        assertTrue(c.channelEnabled(NotificationChannelDefaults.Channel.MESSAGES, notificationsGranted = true))
        assertFalse(c.channelEnabled(NotificationChannelDefaults.Channel.MESSAGES, notificationsGranted = false))
        assertFalse(c.channelEnabled(NotificationChannelDefaults.Channel.STATUS, notificationsGranted = true, userDisabled = setOf(NotificationChannelDefaults.Channel.STATUS)))
    }

    @Test
    fun descriptionsNonEmpty() {
        for (ch in NotificationChannelDefaults.Channel.values()) {
            assertTrue(c.describe(ch).isNotBlank())
        }
    }

    @Test
    fun importanceCapped() {
        assertEquals(1, c.cappedImportance(NotificationChannelDefaults.Channel.STATUS))
        assertEquals(3, c.cappedImportance(NotificationChannelDefaults.Channel.MESSAGES))
    }
}

class SyncWindowModelTest {

    private val w = SyncWindowModel()

    @Test
    fun quietWindowCrossesMidnight() {
        assertTrue(w.isQuiet(2 * 60))
        assertTrue(w.isQuiet(1 * 60))
        assertFalse(w.isQuiet(12 * 60))
    }

    @Test
    fun allowNowRules() {
        assertFalse(w.allowNow(12 * 60, saverOn = false, serverUp = false))      // خادم متوقف
        assertFalse(w.allowNow(12 * 60, saverOn = true, serverUp = true))        // توفير
        assertFalse(w.allowNow(3 * 60, saverOn = false, serverUp = true))        // هادئ
        assertTrue(w.allowNow(3 * 60, saverOn = false, serverUp = true, force = true)) // فرض
        assertTrue(w.allowNow(12 * 60, saverOn = false, serverUp = true))
    }

    @Test
    fun nextAllowed() {
        assertEquals(6 * 60 + 1, w.nextAllowed(5 * 60))  // بعد الهادئ مباشرة... فعليًا أول غير هادئ
    }

    @Test
    fun quietDuration() {
        assertEquals(301, w.quietDurationMinutes()) // 01:00→06:00
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidMinute() {
        w.allowNow(1500, false, true)
    }
}

class AttachmentNameSanitizerTest {

    private val s = AttachmentNameSanitizer(maxLength = 40)

    @Test
    fun stripsPath() {
        assertEquals("a.png", s.sanitize("../../etc/a.png"))
        assertEquals("b.jpg", s.sanitize("C:\\dir\\b.jpg".replace('\\', '/')))
        assertEquals("c.pdf", s.sanitize("/abs/path/c.pdf"))
    }

    @Test
    fun neutralizesDotsAndControl() {
        val out = s.sanitize("..\\..\\evil.png".replace('\\', '/'))
        assertFalse(out.contains(".."))
        assertTrue(out.endsWith(".png"))
        assertTrue(s.isSafe(out))
    }

    @Test
    fun keepsExtensionWhenTruncating() {
        val long = "x".repeat(50) + ".pdf"
        val out = s.sanitize(long)
        assertTrue(out.length <= 40)
        assertTrue(out.endsWith(".pdf"))
    }

    @Test
    fun blankGetsDefault() {
        assertEquals("attachment.bin", s.sanitize(""))
        assertEquals("attachment.bin", s.sanitize("   "))
        assertEquals("attachment.bin", s.sanitize(".."))
    }

    @Test
    fun safePassthrough() {
        assertTrue(s.isSafe("مستند-عادي.pdf"))
        assertFalse(s.isSafe("a/b.pdf"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badLengthThrows() {
        AttachmentNameSanitizer(maxLength = 4)
    }
}
