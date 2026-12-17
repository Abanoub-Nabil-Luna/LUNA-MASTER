package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class StorageEstimatorTest {

    @Test
    fun totalsAndPercents() {
        val s = StorageEstimator()
        assertTrue(s.set("images", 600))
        assertTrue(s.set("audio", 300))
        assertTrue(s.set("files", 100))
        assertFalse(s.set("images", -1))
        assertEquals(1000, s.totalBytes())
        assertEquals(60, s.percentOf("images"))
        assertEquals(0, s.percentOf("ghost"))
        assertEquals("صور", "images", s.largest())
    }

    @Test
    fun zeroTotal() {
        val s = StorageEstimator()
        assertEquals(0, s.totalBytes())
        assertEquals(0, s.percentOf("x"))
        assertNull(s.largest())
    }

    @Test
    fun humanReadable() {
        val s = StorageEstimator()
        assertEquals("512 بايت", s.humanReadable(512))
        assertEquals("1.0 كيلوبايت", s.humanReadable(1024))
        assertEquals("1.0 ميغابايت", s.humanReadable(1024 * 1024))
        assertEquals("1.00 غيغابايت", s.humanReadable(1024L * 1024 * 1024))
        assertEquals("؟", s.humanReadable(-5))
    }
}

class CleanupPlannerTest {

    private fun planner(): CleanupPlanner {
        val p = CleanupPlanner()
        p.add(CleanupPlanner.Item("old", 500, 100, false))
        p.add(CleanupPlanner.Item("mid", 300, 200, false))
        p.add(CleanupPlanner.Item("pin", 900, 50, true))   // مثبت قديم
        p.add(CleanupPlanner.Item("new", 200, 300, false))
        return p
    }

    @Test
    fun oldestFirstNotPinned() {
        val p = planner()
        val plan = p.suggest(800)
        assertEquals(listOf("old", "mid", "new"), plan) // pin مثبت يتخطى
        assertEquals(1000, p.freedBytesOf(plan))
        assertTrue(p.isSafe(plan))
    }

    @Test
    fun targetStopsEarly() {
        val p = planner()
        assertEquals(listOf("old", "mid"), p.suggest(800, maxCount = 2))
        assertEquals(listOf("old"), p.suggest(400))
        assertEquals(emptyList<String>(), p.suggest(0))
        assertEquals(emptyList<String>(), p.suggest(100, maxCount = 0))
    }

    @Test
    fun safetyAndRemove() {
        val p = planner()
        assertFalse(p.isSafe(listOf("pin")))
        assertTrue(p.isSafe(listOf("new")))
        assertTrue(p.remove("old"))
        assertFalse(p.remove("old"))
        assertEquals(3, p.count())
        assertFalse(p.add(CleanupPlanner.Item("mid", 1, 1, false))) // مكرر
        assertFalse(p.add(CleanupPlanner.Item("", 1, 1, false)))
    }
}
