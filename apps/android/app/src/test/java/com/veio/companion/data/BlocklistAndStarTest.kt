package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ContactBlocklistModelTest {

    @Test
    fun blockUnblock() {
        val b = ContactBlocklistModel()
        assertTrue(b.block("c1", "إزعاج", 100))
        assertFalse(b.block("c1", "مكرر", 101))
        assertFalse(b.block("", "فارغ", 102))
        assertTrue(b.isBlocked("c1"))
        assertFalse(b.acceptIncoming("c1"))
        assertTrue(b.acceptIncoming("c2"))
        assertTrue(b.unblock("c1"))
        assertFalse(b.unblock("c1"))
        assertFalse(b.isBlocked("c1"))
    }

    @Test
    fun capacityAndList() {
        val b = ContactBlocklistModel(capacity = 5)
        repeat(5) { i -> assertTrue(b.block("c" + i, "سبب", i.toLong())) }
        assertFalse(b.block("cX", "فوق السعة", 99))
        assertEquals(5, b.size())
        assertEquals(listOf("c0", "c1", "c2", "c3", "c4"), b.list().map { it.contactId })
        assertTrue(b.list()[0].reason == "سبب")
        b.clear()
        assertEquals(0, b.size())
    }
}

class MessageStarModelTest {

    @Test
    fun starRules() {
        val s = MessageStarModel()
        assertTrue(s.star("m1", "نص مهم", 100))
        assertTrue(s.star("m1", "مكرر مقبول", 100)) // idempotent
        assertFalse(s.star("m2", "   ", 100))
        assertFalse(s.star("", "نص", 100))
        assertTrue(s.isStarred("m1"))
        assertTrue(s.unstar("m1"))
        assertFalse(s.unstar("m1"))
    }

    @Test
    fun orderingAndSearch() {
        val s = MessageStarModel()
        s.star("a", "فاتورة الكهرباء", 100)
        s.star("b", "موعد الطبيب", 300)
        s.star("c", "فاتورة الماء", 200)
        assertEquals(listOf("b", "c", "a"), s.list().map { it.id })
        assertEquals(listOf("a", "c", "b"), s.list(newestFirst = false).map { it.id })
        assertEquals(listOf("c", "a"), s.search("فاتورة").map { it.id })
        assertEquals(0, s.search("").size)
        assertEquals(0, s.search("غير موجود").size)
    }

    @Test
    fun capacity() {
        val s = MessageStarModel(capacity = 10)
        repeat(10) { i -> s.star("m" + i, "نص" + i, i.toLong()) }
        assertFalse(s.star("mX", "فوق السعة", 99))
        assertEquals(10, s.count())
        s.clear()
        assertEquals(0, s.count())
    }
}
