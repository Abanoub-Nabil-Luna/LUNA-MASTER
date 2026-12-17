package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class StorageMigrationPlannerTest {

    private val planner = StorageMigrationPlanner(listOf(
        StorageMigrationPlanner.Step(1, 2, "إضافة فهرس المرفقات"),
        StorageMigrationPlanner.Step(2, 3, "تشفير الحقول الحساسة"),
        StorageMigrationPlanner.Step(3, 4, "تقسيم جدول الرسائل")
    ))

    @Test
    fun fullPlan() {
        val p = planner.plan(1, 4)
        assertEquals(3, p.size)
        assertEquals(1, p[0].from)
        assertEquals(4, p.last().to)
        assertTrue(planner.isExecutable(1, 4))
    }

    @Test
    fun partialPlan() {
        val p = planner.plan(2, 4)
        assertEquals(2, p.size)
    }

    @Test
    fun gapBreaksPlan() {
        val p = planner.plan(1, 5)
        assertTrue(p.isEmpty())
        assertEquals(false, planner.isExecutable(1, 5))
    }

    @Test
    fun noMigrationNeeded() {
        assertTrue(planner.plan(4, 4).isEmpty())
        assertTrue(planner.plan(5, 4).isEmpty())
    }

    @Test
    fun negativeRejected() {
        assertTrue(planner.plan(-1, 4).isEmpty())
    }

    @Test
    fun resumeFromMiddle() {
        val p = planner.resume(2, 4)
        assertEquals(2, p.size)
        assertEquals("تشفير الحقول الحساسة", p[0].description)
    }
}

class SchemaVersionTrackerTest {

    private val t = SchemaVersionTracker(currentAppVersion = 3, minSupported = 1)

    @Test
    fun decisions() {
        assertEquals(SchemaVersionTracker.Action.OK, t.decide(3))
        assertEquals(SchemaVersionTracker.Action.MIGRATE_REQUIRED, t.decide(2))
        assertEquals(SchemaVersionTracker.Action.TOO_OLD, t.decide(0))
        assertEquals(SchemaVersionTracker.Action.TOO_NEW, t.decide(4))
    }

    @Test
    fun readOnlyForFuture() {
        assertTrue(t.readOnlyMode(4))
        assertEquals(false, t.readOnlyMode(2))
    }

    @Test
    fun encodeDecodeRoundTrip() {
        assertEquals("version=3", t.encodeVersion(3))
        assertEquals(3, t.decodeVersion("version=3"))
        assertEquals(0, t.decodeVersion("version=0"))
    }

    @Test
    fun decodeInvalid() {
        assertNull(t.decodeVersion("version=abc"))
        assertNull(t.decodeVersion("other=1"))
        assertNull(t.decodeVersion("version=99999"))
        assertNull(t.decodeVersion(""))
    }

    @Test(expected = IllegalArgumentException::class)
    fun encodeOutOfRangeThrows() {
        t.encodeVersion(10000)
    }
}
