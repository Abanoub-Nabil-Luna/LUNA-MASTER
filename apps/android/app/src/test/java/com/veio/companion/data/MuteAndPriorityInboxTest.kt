package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class MuteScheduleModelTest {

    @Test
    fun untilExpires() {
        val m = MuteScheduleModel()
        m.muteUntil("c1", 1000)
        assertTrue(m.isMuted("c1", 999))
        assertFalse(m.isMuted("c1", 1000))
        assertEquals(1, m.sweepExpired(1000))
        assertEquals(0, m.size())
    }

    @Test
    fun foreverStays() {
        val m = MuteScheduleModel()
        m.muteForever("c1")
        assertTrue(m.isMuted("c1", Long.MAX_VALUE - 1))
        assertEquals(0, m.sweepExpired(Long.MAX_VALUE - 1))
    }

    @Test
    fun unmuteRemoves() {
        val m = MuteScheduleModel()
        m.muteForever("c1")
        assertTrue(m.unmute("c1"))
        assertFalse(m.unmute("c1"))
        assertFalse(m.isMuted("c1", 0))
    }

    @Test
    fun invalidInputs() {
        val m = MuteScheduleModel()
        assertFalse(m.muteUntil("", 100))
        assertFalse(m.muteUntil("c1", 0))
        assertFalse(m.muteForever(""))
    }

    @Test
    fun overwriteMute() {
        val m = MuteScheduleModel()
        m.muteUntil("c1", 1000)
        m.muteForever("c1")
        assertTrue(m.isMuted("c1", 2000))
    }
}

class PriorityInboxModelTest {

    private val model = PriorityInboxModel(importantContacts = setOf("المدير"))

    @Test
    fun unreadImportantFirst() {
        val threads = listOf(
            PriorityInboxModel.Thread("a", "زميل", 1, 100),
            PriorityInboxModel.Thread("b", "المدير", 1, 90),
            PriorityInboxModel.Thread("c", "زميل", 0, 200)
        )
        val ranked = model.rank(threads)
        assertEquals("b", ranked[0].id)
        assertEquals("a", ranked[1].id)
    }

    @Test
    fun pinnedWins() {
        val threads = listOf(
            PriorityInboxModel.Thread("a", "المدير", 5, 500),
            PriorityInboxModel.Thread("b", "زميل", 0, 900, pinned = true)
        )
        assertEquals("b", model.rank(threads)[0].id)
    }

    @Test
    fun urgentFilter() {
        val threads = listOf(
            PriorityInboxModel.Thread("a", "المدير", 2, 100),
            PriorityInboxModel.Thread("b", "زميل", 3, 200),
            PriorityInboxModel.Thread("c", "المدير", 0, 300)
        )
        assertEquals(listOf("a"), model.urgent(threads).map { it.id })
    }

    @Test
    fun quietFilter() {
        val threads = listOf(
            PriorityInboxModel.Thread("a", "زميل", 0, 100),
            PriorityInboxModel.Thread("b", "المدير", 1, 200),
            PriorityInboxModel.Thread("c", "زميل", 0, 300, pinned = true)
        )
        assertEquals(listOf("a"), model.quiet(threads).map { it.id })
    }

    @Test
    fun scoreComponents() {
        val base = PriorityInboxModel.Thread("a", "زميل", 0, 0)
        val unread = base.copy(unread = 1)
        val important = base.copy(contact = "المدير")
        assertTrue(model.score(unread) > model.score(base))
        assertTrue(model.score(important) > model.score(base))
    }
}
