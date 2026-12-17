package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لكتم المحادثات. */
class ConversationMuteTest {

    private val HOUR = 3_600_000L

    @Test
    fun oneHourMuteExpires() {
        val m = ConversationMuteModel()
        val now = 1_000_000L
        m.mute("c1", ConversationMuteModel.Duration.ONE_HOUR, now)
        assertTrue(m.isMuted("c1", now + HOUR - 1))
        assertFalse(m.isMuted("c1", now + HOUR))
        assertEquals(0, m.remainingMinutes("c1", now + HOUR))
    }

    @Test
    fun foreverStaysMuted() {
        val m = ConversationMuteModel()
        m.mute("c2", ConversationMuteModel.Duration.FOREVER, 0)
        assertTrue(m.isMuted("c2", Long.MAX_VALUE / 2))
        assertEquals(-1L, m.remainingMinutes("c2", 0))
        assertEquals("مكتومة دائمًا", m.label("c2", 0))
    }

    @Test
    fun unmuteClearsImmediately() {
        val m = ConversationMuteModel()
        m.mute("c3", ConversationMuteModel.Duration.EIGHT_HOURS, 0)
        assertTrue(m.unmute("c3"))
        assertFalse(m.isMuted("c3", 1))
        assertFalse(m.unmute("c3"))
    }

    @Test
    fun temporaryLabelBeforeExpiry() {
        val m = ConversationMuteModel()
        m.mute("c4", ConversationMuteModel.Duration.ONE_HOUR, 0)
        assertEquals("مكتومة مؤقتًا", m.label("c4", 1))
        assertEquals(60L, m.remainingMinutes("c4", 0))
    }

    @Test
    fun mutedCountPrunesExpired() {
        val m = ConversationMuteModel()
        m.mute("a", ConversationMuteModel.Duration.ONE_HOUR, 0)
        m.mute("b", ConversationMuteModel.Duration.FOREVER, 0)
        assertEquals(2, m.mutedCount(0))
        assertEquals(1, m.mutedCount(HOUR * 2))
        assertFalse(m.isMuted("a", HOUR * 2))
    }

    @Test(expected = IllegalArgumentException::class)
    fun blankIdRejected() {
        ConversationMuteModel().mute(" ", ConversationMuteModel.Duration.ONE_HOUR, 0)
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeNowRejected() {
        ConversationMuteModel().mute("c", ConversationMuteModel.Duration.ONE_HOUR, -5)
    }
}
