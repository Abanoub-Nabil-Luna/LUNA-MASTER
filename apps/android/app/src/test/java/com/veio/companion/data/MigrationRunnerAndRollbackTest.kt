package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class StorageMigrationRunnerTest {

    private val steps = listOf(
        StorageMigrationPlanner.Step(1, 2, "أ"),
        StorageMigrationPlanner.Step(2, 3, "ب"),
        StorageMigrationPlanner.Step(3, 4, "ج")
    )

    @Test
    fun allSucceed() {
        val r = StorageMigrationRunner()
        assertTrue(r.run(steps) { _, _ -> true })
        assertEquals(3, r.completedCount())
        assertNull(r.lastFailure())
    }

    @Test
    fun stopsAtFirstFailure() {
        val r = StorageMigrationRunner()
        assertFalse(r.run(steps) { from, _ -> from != 2 }) // الثانية تفشل
        assertEquals(1, r.completedCount())
        val f = r.lastFailure()!!
        assertEquals(2, f.from)
        assertTrue(f.error.contains("2→3"))
        assertEquals(3, r.resultsSoFar().size) // سُجلت المحاولة الفاشلة أيضًا
    }

    @Test
    fun exceptionCountsAsFailure() {
        val r = StorageMigrationRunner()
        assertFalse(r.run(steps) { _, _ -> throw IllegalStateException("انفجار") })
        assertEquals(0, r.completedCount())
        assertTrue(r.lastFailure() != null)
    }

    @Test
    fun rollbackReversesDone() {
        val r = StorageMigrationRunner()
        r.run(steps) { from, _ -> from != 3 } // أولان ينجحان
        val plan = r.rollbackPlan()
        assertEquals(listOf(3, 2), plan.map { it.from })
        assertEquals(listOf(2, 1), plan.map { it.to })
    }

    @Test
    fun emptyPlanSucceeds() {
        assertTrue(StorageMigrationRunner().run(emptyList()) { _, _ -> true })
    }
}

class RollbackPlanTest {

    @Test
    fun recordAndUndo() {
        val p = RollbackPlan()
        assertTrue(p.record("أنشئ فهرسًا", "احذف الفهرس"))
        assertTrue(p.record("شفّر حقولًا", "فك التشفير"))
        p.markDone(0)
        p.markDone(1)
        assertEquals(listOf("فك التشفير", "احذف الفهرس"), p.undoCommands())
        assertEquals(2, p.executedCount())
        assertTrue(p.report().contains("منفذ: 2"))
    }

    @Test
    fun onlyDoneUndone() {
        val p = RollbackPlan()
        p.record("أ", "عكس أ")
        p.record("ب", "عكس ب")
        p.markDone(1)
        assertEquals(listOf("عكس ب"), p.undoCommands())
    }

    @Test
    fun invalidEntries() {
        val p = RollbackPlan()
        assertFalse(p.record("", "عكس"))
        assertFalse(p.record("شيء", ""))
        assertFalse(p.markDone(5))
    }

    @Test
    fun emptyReport() {
        assertEquals("لا خطوات منفذة — لا شيء للتراجع", RollbackPlan().report())
    }

    @Test
    fun undoCap() {
        val p = RollbackPlan(maxRollbackSteps = 2)
        for (i in 1..4) { p.record("د$i", "عكس د$i"); p.markDone(i - 1) }
        assertEquals(2, p.undoCommands().size)
        assertEquals("عكس د4", p.undoCommands()[0])
    }
}
