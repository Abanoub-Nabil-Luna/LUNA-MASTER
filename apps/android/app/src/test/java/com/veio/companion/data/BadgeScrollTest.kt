package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لشارة غير المقروء وموضع التمرير. */
class BadgeScrollTest {

    // ——— BadgeCounterModel ———

    @Test
    fun arrivalsAccumulatePerConversation() {
        val b = BadgeCounterModel()
        b.onMessageArrived("c1")
        b.onMessageArrived("c1")
        b.onMessageArrived("c2")
        assertEquals(3, b.totalUnread())
        assertEquals(2, b.conversationsWithUnread())
        assertEquals("2", b.displayFor("c1"))
    }

    @Test
    fun readClearsOnlyThatConversation() {
        val b = BadgeCounterModel()
        b.onMessageArrived("c1")
        b.onMessageArrived("c2")
        b.onConversationRead("c1")
        assertEquals(1, b.totalUnread())
        assertEquals("0", b.displayFor("c1"))
    }

    @Test
    fun displayCapShowsPlus() {
        val b = BadgeCounterModel(displayCap = 5, perConversationCap = 50)
        repeat(9) { b.onMessageArrived("c9") }
        assertEquals("5+", b.displayFor("c9"))
        assertEquals(9, b.totalUnread())
    }

    @Test
    fun hideBadgeAlwaysFalseLocally() {
        val b = BadgeCounterModel()
        assertFalse(b.hideBadge())
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeCapRejected() {
        BadgeCounterModel(displayCap = -1)
    }

    // ——— ScrollPositionModel ———

    @Test
    fun nearBottomSticksAndClearsBadge() {
        val s = ScrollPositionModel(stickThresholdPx = 100)
        assertTrue(s.shouldStickToBottom(50))
        assertTrue(s.onIncomingMessage(50))
        assertNull(s.newBelowBadgeText())
    }

    @Test
    fun farFromBottomShowsBadge() {
        val s = ScrollPositionModel(stickThresholdPx = 100)
        assertFalse(s.onIncomingMessage(5_000))
        s.onIncomingMessage(5_000)
        assertEquals("رسائل جديدة: 2", s.newBelowBadgeText())
        s.onJumpedToBottom()
        assertNull(s.newBelowBadgeText())
    }

    @Test
    fun anchorRoundTrip() {
        val s = ScrollPositionModel()
        val a = s.saveAnchor(12, 340)
        assertEquals(12, a.first)
        assertEquals(340, a.second)
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeThresholdRejected() {
        ScrollPositionModel(stickThresholdPx = -5)
    }
}
