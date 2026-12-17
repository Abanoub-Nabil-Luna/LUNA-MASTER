package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ChatBubbleGrouperTest {

    private val g = ChatBubbleGrouper(windowMs = 60_000)
    private fun m(id: String, sender: String, at: Long, mine: Boolean = false) =
        ChatBubbleGrouper.Msg(id, sender, at, mine)

    @Test
    fun consecutiveSameSenderMerged() {
        val groups = g.group(listOf(m("1", "أ", 0), m("2", "أ", 30_000), m("3", "أ", 50_000)))
        assertEquals(1, groups.size)
        assertEquals(listOf("1", "2", "3"), groups[0].ids)
        assertEquals(50_000, groups[0].lastAtMs)
    }

    @Test
    fun windowBreaksGroup() {
        val groups = g.group(listOf(m("1", "أ", 0), m("2", "أ", 61_000)))
        assertEquals(2, groups.size)
    }

    @Test
    fun senderOrSideBreaks() {
        assertEquals(2, g.group(listOf(m("1", "أ", 0), m("2", "ب", 1000))).size)
        assertEquals(2, g.group(listOf(m("1", "أ", 0, mine = true), m("2", "أ", 1000, mine = false))).size)
    }

    @Test
    fun timestampOnlyOnLast() {
        val groups = g.group(listOf(m("1", "أ", 0), m("2", "أ", 1000)))
        assertTrue(g.showTimestamp(groups[0], "2"))
        assertFalse(g.showTimestamp(groups[0], "1"))
    }

    @Test
    fun emptyInput() {
        assertTrue(g.group(emptyList()).isEmpty())
    }
}

class DayDividerModelTest {

    private val day = 24L * 60 * 60 * 1000

    @Test
    fun dividersInserted() {
        val d = DayDividerModel()
        val msgs = listOf(
            ChatBubbleGrouper.Msg("1", "أ", day * 10, false),
            ChatBubbleGrouper.Msg("2", "أ", day * 10 + 1000, false),
            ChatBubbleGrouper.Msg("3", "ب", day * 11, false)
        )
        val items = d.build(msgs, nowMs = day * 11 + 2000)
        assertEquals(4, items.size)
        assertTrue(items[0].isDivider)
        assertEquals("أمس", items[0].label) // يوم 10 مقابل الآن يوم 11
        assertFalse(items[1].isDivider)
        assertTrue(items[2].isDivider)
        assertEquals("اليوم", items[2].label)
    }

    @Test
    fun olderLabels() {
        val d = DayDividerModel()
        val msgs = listOf(ChatBubbleGrouper.Msg("1", "أ", 0, false))
        val items = d.build(msgs, nowMs = 5 * day)
        assertEquals("قبل 5 أيام", items[0].label)
    }

    @Test
    fun count() {
        val d = DayDividerModel()
        val msgs = listOf(
            ChatBubbleGrouper.Msg("1", "أ", 0, false),
            ChatBubbleGrouper.Msg("2", "أ", day, false),
            ChatBubbleGrouper.Msg("3", "أ", day + 1, false)
        )
        assertEquals(2, d.dividerCount(msgs))
    }
}
