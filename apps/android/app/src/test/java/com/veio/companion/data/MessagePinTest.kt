package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لتثبيت الرسائل. */
class MessagePinTest {

    @Test
    fun newestPinShownFirst() {
        val m = MessagePinModel()
        m.pin("c1", "m1", "الأولى", 100)
        m.pin("c1", "m2", "الثانية", 200)
        val all = m.pinned("c1")
        assertEquals(listOf("m2", "m1"), all.map { it.messageId })
    }

    @Test
    fun rePinSameMessageMovesToFront() {
        val m = MessagePinModel()
        m.pin("c1", "m1", "أ", 100)
        m.pin("c1", "m2", "ب", 200)
        m.pin("c1", "m1", "أ", 300)
        assertEquals("m1", m.pinned("c1")[0].messageId)
        assertEquals(2, m.pinned("c1").size)
    }

    @Test
    fun capEvictsOldestAndReturnsIt() {
        val m = MessagePinModel(maxPerConversation = 2)
        m.pin("c1", "m1", "أ", 100)
        m.pin("c1", "m2", "ب", 200)
        val evicted = m.pin("c1", "m3", "ج", 300)
        assertEquals("m1", evicted?.messageId)
        assertEquals(2, m.pinned("c1").size)
        assertFalse(m.isPinned("c1", "m1"))
    }

    @Test
    fun snippetCollapsesNewlinesAndCaps() {
        val m = MessagePinModel(snippetCap = 10)
        val p = m.pin("c1", "m1", "سطر\nثاني طويل جدًا هنا", 0)
        assertEquals(10, p?.snippet?.length)
        assertFalse(p!!.snippet.contains("\n"))
        assertTrue(p.snippet.endsWith("…"))
    }

    @Test
    fun unpinAndClear() {
        val m = MessagePinModel()
        m.pin("c1", "m1", "أ", 0)
        m.pin("c1", "m2", "ب", 0)
        assertTrue(m.unpin("c1", "m1"))
        assertFalse(m.unpin("c1", "m1"))
        assertEquals(1, m.clear("c1"))
        assertNull(m.pinned("c1").firstOrNull())
        assertEquals("", m.barText("c1"))
    }

    @Test
    fun barTextShowsCount() {
        val m = MessagePinModel()
        m.pin("c1", "m1", "أ", 0)
        assertEquals("\uD83D\uDCCC 1", m.barText("c1"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun blankIdsRejected() {
        MessagePinModel().pin("c1", " ", "نص", 0)
    }
}
