package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class WidgetModelTest {

    @Test
    fun updateRespectsInterval() {
        val w = WidgetModel()
        assertTrue(w.update(WidgetModel.State(conn = WidgetModel.Conn.CONNECTED), 0))
        assertFalse(w.update(WidgetModel.State(attachmentsToday = 3), 60_000))
        assertTrue(w.update(WidgetModel.State(attachmentsToday = 5), 15 * 60_000))
        assertEquals(5, w.state.attachmentsToday)
    }

    @Test
    fun forceUpdateBypasses() {
        val w = WidgetModel()
        w.update(WidgetModel.State(), 0)
        w.forceUpdate(WidgetModel.State(conn = WidgetModel.Conn.CONNECTED, lastSyncMs = 5))
        assertEquals(WidgetModel.Conn.CONNECTED, w.state.conn)
    }

    @Test
    fun shouldRefreshOnDisconnectWithServerUp() {
        val w = WidgetModel()
        w.forceUpdate(WidgetModel.State(conn = WidgetModel.Conn.DISCONNECTED, serverUp = true))
        assertTrue(w.shouldRefresh(1))
        w.forceUpdate(WidgetModel.State(conn = WidgetModel.Conn.CONNECTED, serverUp = true))
        assertFalse(w.shouldRefresh(1))
    }

    @Test
    fun minutesSinceSync() {
        val w = WidgetModel()
        assertEquals(-1, w.minutesSinceSync(1000))
        w.forceUpdate(WidgetModel.State(lastSyncMs = 60_000))
        assertEquals(2, w.minutesSinceSync(180_000))
    }

    @Test
    fun summaries() {
        assertEquals("متصل", WidgetModel.State(conn = WidgetModel.Conn.CONNECTED).summary())
        assertEquals("غير متصل", WidgetModel.State().summary())
    }
}

class QuickStatusCardTest {

    @Test
    fun linesCoverAll() {
        val w = WidgetModel()
        w.forceUpdate(WidgetModel.State(conn = WidgetModel.Conn.CONNECTED, serverUp = true, lastSyncMs = 60_000, attachmentsToday = 2))
        val lines = QuickStatusCard(w).lines(120_000)
        assertEquals(4, lines.size)
        assertTrue(lines[0].contains("متصل"))
        assertTrue(lines[1].contains("يعمل"))
        assertTrue(lines[2].contains("دقيقة"))
        assertTrue(lines[3].contains("2"))
    }

    @Test
    fun neverSyncedText() {
        val card = QuickStatusCard()
        assertTrue(card.lines(1000)[2].contains("لم تتم بعد"))
    }

    @Test
    fun hoursFormat() {
        val w = WidgetModel()
        w.forceUpdate(WidgetModel.State(lastSyncMs = 60_000))
        assertTrue(QuickStatusCard(w).lines(2 * 3600_000)[2].contains("ساعة"))
    }

    @Test
    fun statusColors() {
        val w = WidgetModel()
        w.forceUpdate(WidgetModel.State(conn = WidgetModel.Conn.CONNECTED))
        assertEquals("green", QuickStatusCard(w).statusColor())
        w.forceUpdate(WidgetModel.State(conn = WidgetModel.Conn.DISCONNECTED, serverUp = true))
        assertEquals("red", QuickStatusCard(w).statusColor())
        assertTrue(QuickStatusCard(w).hasBlockingIssue())
    }
}
