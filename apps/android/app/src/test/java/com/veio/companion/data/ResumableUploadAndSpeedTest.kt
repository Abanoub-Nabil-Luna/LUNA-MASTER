package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentResumableUploadTest {

    @Test
    fun chunksMath() {
        val u = AttachmentResumableUpload(1000, 300)
        assertEquals(4, u.chunkCount) // 300+300+300+100
        assertEquals(0, u.chunkOffset(0))
        assertEquals(300, u.chunkOffset(1))
        assertEquals(900, u.chunkOffset(3))
        assertNull(u.chunkOffset(4))
        assertEquals(300, u.chunkSize(0))
        assertEquals(100, u.chunkSize(3))
        assertNull(u.chunkSize(9))
    }

    @Test
    fun completionTracking() {
        val u = AttachmentResumableUpload(600, 200)
        assertTrue(u.markChunkDone(0))
        assertTrue(u.markChunkDone(0)) // مكرر مقبول
        assertTrue(u.markChunkDone(2))
        assertEquals(2, u.doneCount())
        assertEquals(33, u.percent())
        assertEquals(listOf(1), u.missingChunks())
        assertFalse(u.markChunkDone(9))
        assertTrue(u.markChunkDone(1))
        assertTrue(u.isComplete())
        assertEquals(100, u.percent())
    }

    @Test
    fun boundsEnforced() {
        try {
            AttachmentResumableUpload(0)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
        try {
            AttachmentResumableUpload(51L * 1024 * 1024)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
        try {
            AttachmentResumableUpload(1000, 512)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
    }
}

class TransferSpeedEstimatorTest {

    @Test
    fun averages() {
        val e = TransferSpeedEstimator()
        assertEquals(0, e.avgBytesPerSec())
        assertTrue(e.record(1000, 1000))    // 1000 B/s
        assertTrue(e.record(3000, 1000))    // 3000 B/s
        assertEquals(2000, e.avgBytesPerSec()) // (4000B / 2s)
        assertEquals(3000, e.instantBytesPerSec())
        assertFalse(e.record(0, 100))
        assertFalse(e.record(100, 0))
        assertFalse(e.record(-5, 100))
    }

    @Test
    fun windowCap() {
        val e = TransferSpeedEstimator(5)
        repeat(7) { i -> e.record(1000, 1000) }
        assertEquals(5, e.sampleCount())
        e.reset()
        assertEquals(0, e.sampleCount())
    }

    @Test
    fun eta() {
        val e = TransferSpeedEstimator()
        assertEquals(-1, e.etaMs(1000)) // بلا عينات
        e.record(1000, 1000) // 1000 B/s
        assertEquals(2000, e.etaMs(2000))
        assertEquals(0, e.etaMs(0))
        assertEquals(-1, e.etaMs(-1))
    }
}
