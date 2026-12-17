package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class KeyboardShortcutMapTest {

    private val k = KeyboardShortcutMap()

    @Test
    fun labelLookup() {
        assertEquals("رفع مرفق", k.labelFor(KeyboardShortcutMap.Combo(true, false, false, "U")))
        assertEquals("كتم المحادثة", k.labelFor(KeyboardShortcutMap.Combo(true, false, true, "M")))
        assertEquals("بحث", k.labelFor(KeyboardShortcutMap.Combo(true, false, false, "K")))
        assertNull(k.labelFor(KeyboardShortcutMap.Combo(true, false, false, "Z")))
    }

    @Test
    fun orderMatters() {
        assertNull(k.labelFor(KeyboardShortcutMap.Combo(false, false, true, "M"))) // Shift وحدها لا تكفي
    }

    @Test
    fun allExposed() {
        assertEquals(5, k.commandCount())
        assertTrue(k.all().containsKey("Alt+1"))
    }

    @Test
    fun reservedKeys() {
        assertTrue(k.isReserved("U"))
        assertFalse(k.isReserved("Z"))
    }
}

class LastPositionRegistryTest {

    @Test
    fun saveLoad() {
        val r = LastPositionRegistry()
        r.save("audio1", 42_000, 1000)
        assertEquals(42_000L, r.load("audio1", 2000))
    }

    @Test
    fun ttlExpiry() {
        val r = LastPositionRegistry(ttlMs = 1000)
        r.save("a", 10, 0)
        assertNull(r.load("a", 2000))
        assertEquals(0, r.size())
    }

    @Test
    fun capEvictsOldest() {
        val r = LastPositionRegistry(maxEntries = 2)
        r.save("a", 1, 1)
        r.save("b", 2, 2)
        r.save("c", 3, 3)
        assertEquals(2, r.size())
        assertNull(r.load("a", 3))
    }

    @Test
    fun invalidRejected() {
        val r = LastPositionRegistry()
        assertFalse(r.save("", 10, 0))
        assertFalse(r.save("a", -1, 0))
    }

    @Test
    fun clearAndSweep() {
        val r = LastPositionRegistry(ttlMs = 100)
        r.save("a", 1, 0)
        r.save("b", 2, 0)
        assertEquals(1, r.clear("a"))
        assertFalse(r.clear("a"))
        r.save("c", 3, 0)
        assertEquals(2, r.sweepExpired(200))
        assertEquals(0, r.size())
    }
}
