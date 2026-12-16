package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات JVM نقية لطابور رفع المرفقات وسياسة الإعادة (نظام #21).
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*UploadQueueTest*"
 */
class UploadQueueTest {

    private fun task(id: String, kind: String = "voice", size: Long = 1024L): UploadTask =
        UploadTask(id, kind, "file-" + id + ".bin", size)

    // ---------- الإضافة ----------

    @Test
    fun add_acceptsUniqueIdsInOrder() {
        val queue = UploadQueue()
        assertTrue(queue.add(task("a")))
        assertTrue(queue.add(task("b")))
        assertEquals(2, queue.size())
        assertEquals(listOf("a", "b"), queue.snapshot().map { it.first.id })
    }

    @Test
    fun add_rejectsDuplicateId() {
        val queue = UploadQueue()
        assertTrue(queue.add(task("a")))
        assertFalse(queue.add(task("a")))
        assertEquals(1, queue.size())
    }

    @Test
    fun add_rejectsBlankId() {
        val queue = UploadQueue()
        assertFalse(queue.add(task("")))
        assertEquals(0, queue.size())
    }

    // ---------- السحب ----------

    @Test
    fun nextReady_returnsNullWhenEmpty() {
        assertNull(UploadQueue().nextReady(0L))
    }

    @Test
    fun nextReady_fifoOrderAndCountsAttempts() {
        val queue = UploadQueue()
        queue.add(task("a"))
        queue.add(task("b"))
        assertEquals("a", queue.nextReady(10L)?.id)
        assertEquals(1, queue.attemptsOf("a"))
        assertEquals("b", queue.nextReady(11L)?.id)
        assertNull(queue.nextReady(12L))
    }

    @Test
    fun nextReady_doesNotReturnInFlight() {
        val queue = UploadQueue()
        queue.add(task("a"))
        queue.nextReady(1L)
        assertNull(queue.nextReady(2L))
    }

    // ---------- النجاح ----------

    @Test
    fun recordSuccess_marksDone() {
        val queue = UploadQueue()
        queue.add(task("a"))
        queue.nextReady(1L)
        assertTrue(queue.recordSuccess("a"))
        assertEquals(UploadState.DONE, queue.stateOf("a"))
        assertEquals(1, queue.countIn(UploadState.DONE))
    }

    @Test
    fun recordSuccess_rejectsUnknownOrNotInFlight() {
        val queue = UploadQueue()
        assertFalse(queue.recordSuccess("ghost"))
        queue.add(task("a"))
        assertFalse(queue.recordSuccess("a"))
    }

    // ---------- الفشل وإعادة المحاولة ----------

    @Test
    fun recordFailure_schedulesRetryWithExactBackoff() {
        val policy = RetryPolicy(maxAttempts = 3, baseDelayMs = 100L, maxDelayMs = 400L, jitterRatio = 0.0)
        val queue = UploadQueue(policy)
        queue.add(task("a"))
        queue.nextReady(0L)
        assertTrue(queue.recordFailure("a", 1000L))
        assertEquals(UploadState.RETRY_WAITING, queue.stateOf("a"))
        assertEquals(1100L, queue.readyAtMsOf("a"))
    }

    @Test
    fun retryWaiting_notReadyBeforeDeadline() {
        val policy = RetryPolicy(maxAttempts = 3, baseDelayMs = 100L, jitterRatio = 0.0)
        val queue = UploadQueue(policy)
        queue.add(task("a"))
        queue.nextReady(0L)
        queue.recordFailure("a", 0L)
        assertNull(queue.nextReady(99L))
        assertEquals("a", queue.nextReady(100L)?.id)
        assertEquals(2, queue.attemptsOf("a"))
    }

    @Test
    fun retriesExhaustToPermanentFailure() {
        val policy = RetryPolicy(maxAttempts = 3, baseDelayMs = 10L, jitterRatio = 0.0)
        val queue = UploadQueue(policy)
        queue.add(task("a"))
        queue.nextReady(0L)
        assertTrue(queue.recordFailure("a", 0L))
        queue.nextReady(20L)
        assertTrue(queue.recordFailure("a", 20L))
        queue.nextReady(40L)
        assertFalse(queue.recordFailure("a", 40L))
        assertEquals(UploadState.FAILED, queue.stateOf("a"))
        assertNull(queue.nextReady(100L))
        assertEquals(1, queue.countIn(UploadState.FAILED))
    }

    @Test
    fun recordFailure_rejectsUnknownOrNotInFlight() {
        val queue = UploadQueue()
        assertFalse(queue.recordFailure("ghost", 0L))
        queue.add(task("a"))
        assertFalse(queue.recordFailure("a", 0L))
    }

    @Test
    fun failedTaskCanBeRemovedAndRequeued() {
        val policy = RetryPolicy(maxAttempts = 1, baseDelayMs = 10L, jitterRatio = 0.0)
        val queue = UploadQueue(policy)
        queue.add(task("a"))
        queue.nextReady(0L)
        assertFalse(queue.recordFailure("a", 0L))
        assertTrue(queue.remove("a"))
        assertNull(queue.stateOf("a"))
        assertTrue(queue.add(task("a")))
    }

    // ---------- سياسة التراجع ----------

    @Test
    fun retryPolicy_exponentialGrowthWithCap() {
        val policy = RetryPolicy(maxAttempts = 10, baseDelayMs = 100L, maxDelayMs = 400L, jitterRatio = 0.0)
        assertEquals(100L, policy.delayFor(1))
        assertEquals(200L, policy.delayFor(2))
        assertEquals(400L, policy.delayFor(3))
        assertEquals(400L, policy.delayFor(4))
        assertEquals(400L, policy.delayFor(9))
    }

    @Test
    fun retryPolicy_jitterReducesDelayOnly() {
        val policy = RetryPolicy(maxAttempts = 5, baseDelayMs = 1000L, jitterRatio = 0.25, random01 = { 0.5 })
        assertEquals(875L, policy.delayFor(1))
        assertEquals(1000L, policy.delayFor(2, ))
    }

    @Test
    fun retryPolicy_zeroJitterKeepsExactDelay() {
        val policy = RetryPolicy(maxAttempts = 5, baseDelayMs = 250L, jitterRatio = 0.0, random01 = { 0.9 })
        assertEquals(250L, policy.delayFor(1))
    }

    @Test
    fun retryPolicy_shouldRetryBounds() {
        val policy = RetryPolicy(maxAttempts = 3)
        assertTrue(policy.shouldRetry(1))
        assertTrue(policy.shouldRetry(2))
        assertFalse(policy.shouldRetry(3))
        assertFalse(policy.shouldRetry(0))
    }

    @Test
    fun retryPolicy_rejectsBadConstruction() {
        val cases = listOf(
            { RetryPolicy(maxAttempts = 0) },
            { RetryPolicy(baseDelayMs = 0L) },
            { RetryPolicy(baseDelayMs = 100L, maxDelayMs = 50L) },
            { RetryPolicy(jitterRatio = 1.5) }
        )
        for (case in cases) {
            try {
                case()
                org.junit.Assert.fail("كان يجب رفض البناء")
            } catch (expected: IllegalArgumentException) {
                assertTrue(expected.message!!.isNotBlank())
            }
        }
    }

    // ---------- النظافة واللقطات ----------

    @Test
    fun clearDone_removesOnlyDone() {
        val queue = UploadQueue()
        queue.add(task("done"))
        queue.nextReady(0L)
        queue.recordSuccess("done")
        queue.add(task("waiting"))
        assertEquals(1, queue.clearDone())
        assertEquals(1, queue.size())
        assertEquals(UploadState.QUEUED, queue.stateOf("waiting"))
        assertEquals(0, queue.clearDone())
    }

    @Test
    fun snapshot_isIndependentCopy() {
        val queue = UploadQueue()
        queue.add(task("a"))
        val snapshot = queue.snapshot()
        queue.nextReady(0L)
        assertEquals(UploadState.QUEUED, snapshot[0].second)
        assertEquals(UploadState.IN_FLIGHT, queue.snapshot()[0].second)
    }

    @Test
    fun countIn_and_stateOf_helpers() {
        val queue = UploadQueue()
        queue.add(task("a"))
        queue.add(task("b"))
        assertEquals(2, queue.countIn(UploadState.QUEUED))
        assertEquals(UploadState.QUEUED, queue.stateOf("b"))
        assertNull(queue.stateOf("ghost"))
        assertEquals(0, queue.attemptsOf("ghost"))
    }
}
