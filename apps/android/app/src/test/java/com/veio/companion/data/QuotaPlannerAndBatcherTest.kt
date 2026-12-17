package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class NetworkQuotaPlannerTest {

    private val p = NetworkQuotaPlanner(maxBatchBytes = 1000, maxBatches = 10)

    @Test
    fun smallItemsPackTight() {
        val items = listOf(
            NetworkQuotaPlanner.UploadItem("a", 400),
            NetworkQuotaPlanner.UploadItem("b", 400),
            NetworkQuotaPlanner.UploadItem("c", 400)
        )
        val batches = p.plan(items)
        assertEquals(2, batches.size)
        assertEquals(listOf("a", "b"), batches[0].items) // الصغيران أولًا (تساوي)
        assertEquals(800L, batches[0].bytes)
        assertEquals(1200L, p.totalPlannedBytes(batches))
    }

    @Test
    fun oversizedDropped() {
        val items = listOf(
            NetworkQuotaPlanner.UploadItem("huge", 5000),
            NetworkQuotaPlanner.UploadItem("ok", 100)
        )
        val batches = p.plan(items)
        assertEquals(1, batches.size)
        assertEquals(listOf("ok"), batches[0].items)
        assertEquals(1, p.droppedCount(items))
    }

    @Test
    fun maxBatchesCap() {
        val p2 = NetworkQuotaPlanner(maxBatchBytes = 100, maxBatches = 2)
        val items = (1..5).map { NetworkQuotaPlanner.UploadItem("i$it", 60) }
        val batches = p2.plan(items)
        assertEquals(2, batches.size)
    }

    @Test
    fun emptyPlan() {
        assertTrue(p.plan(emptyList()).isEmpty())
    }
}

class UploadBatchOrganizerTest {

    private val o = UploadBatchOrganizer(batchItems = 3)

    @Test
    fun chunking() {
        val ids = (1..7).map { "i$it" }
        val batches = o.batches(ids)
        assertEquals(3, batches.size)
        assertEquals(3, batches[0].size)
        assertEquals(1, batches[2].size)
    }

    @Test
    fun emptyBatches() {
        assertTrue(o.batches(emptyList()).isEmpty())
    }

    @Test
    fun resumeFromFailure() {
        val ids = listOf("a", "b", "c", "d", "e")
        val batches = o.batches(ids)
        val remaining = o.remainingAfterFailure(batches, failedIndex = 1)
        assertEquals(2, remaining.size)
        assertEquals(listOf("d", "e"), remaining[1])
    }

    @Test
    fun badFailureIndexKeepsAll() {
        val batches = o.batches(listOf("a"))
        assertEquals(batches, o.remainingAfterFailure(batches, -1))
        assertEquals(batches, o.remainingAfterFailure(batches, 5))
    }

    @Test
    fun progress() {
        assertEquals(50, o.progressPercent(1, 2))
        assertEquals(100, o.progressPercent(2, 2))
        assertEquals(100, o.progressPercent(0, 0))
        assertEquals(100, o.progressPercent(5, 2)) // فوق الحد
    }

    @Test
    fun retryLimit() {
        assertTrue(o.canRetry(0))
        assertTrue(o.canRetry(3))
        assertEquals(false, o.canRetry(4))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badBatchSizeThrows() {
        UploadBatchOrganizer(batchItems = 0)
    }
}
