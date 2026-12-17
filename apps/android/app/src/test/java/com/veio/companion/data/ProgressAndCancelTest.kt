package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SyncProgressAggregatorTest {

    @Test
    fun partsAndPercent() {
        val a = SyncProgressAggregator()
        assertTrue(a.addPart("p1", 100))
        assertTrue(a.addPart("p2", 300))
        assertTrue(a.reportProgress("p1", 50))
        assertEquals(12, a.overallPercent()) // 50/400
        assertTrue(a.reportProgress("p2", 300))
        assertEquals(87, a.overallPercent())
    }

    @Test
    fun completePart() {
        val a = SyncProgressAggregator()
        a.addPart("p1", 100)
        a.addPart("p2", 100)
        a.completePart("p1")
        assertEquals(50, a.overallPercent())
        assertFalse(a.isComplete())
        a.completePart("p2")
        assertTrue(a.isComplete())
        assertEquals(0, a.remainingBytes())
    }

    @Test
    fun invalidInputs() {
        val a = SyncProgressAggregator()
        assertFalse(a.addPart("", 100))
        assertFalse(a.addPart("p", 0))
        assertFalse(a.addPart("p1", 100))
        assertFalse(a.addPart("p1", 100)) // مكرر
        assertFalse(a.reportProgress("ghost", 10))
        assertFalse(a.reportProgress("p1", -1))
        assertFalse(a.reportProgress("p1", 101)) // فوق الإجمالي
    }

    @Test
    fun emptyIsNotComplete() {
        val a = SyncProgressAggregator()
        assertEquals(0, a.overallPercent())
        assertFalse(a.isComplete())
    }
}

class CancelTokenModelTest {

    @Test
    fun cancelThenGraceThenStop() {
        val t = CancelTokenModel()
        assertTrue(t.isActive())
        assertTrue(t.requestCancel("المستخدم ألغى", nowMs = 1000, graceMs = 2000))
        assertFalse(t.shouldStop(2000))  // ضمن مهلة السماح
        assertTrue(t.shouldStop(3000))   // انتهت المهلة
        assertTrue(t.finish())
        assertFalse(t.finish())
        assertEquals(CancelTokenModel.Phase.FINISHED, t.phase)
    }

    @Test
    fun reasonRecorded() {
        val t = CancelTokenModel()
        t.requestCancel("بطارية منخفضة", 0)
        assertEquals("بطارية منخفضة", t.reason)
    }

    @Test
    fun invalidCancelRejected() {
        val t = CancelTokenModel()
        assertFalse(t.requestCancel("", 0))
        assertTrue(t.requestCancel("سبب", 0))
        assertFalse(t.requestCancel("مرة أخرى", 1)) // ليست نشطة
        t.finish()
        assertFalse(t.requestCancel("بعد الانتهاء", 2))
    }
}
