package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class VoiceTranscriptPlaceholderTest {

    @Test
    fun happyPath() {
        val v = VoiceTranscriptPlaceholder()
        assertTrue(v.begin())
        assertTrue(v.addSegment("مرحبًا", 0.9))
        assertTrue(v.addSegment("بكم هذا", 0.7))
        assertEquals("مرحبًا بكم هذا", v.finish())
        assertEquals(VoiceTranscriptPlaceholder.State.READY, v.state)
        assertEquals(2, v.segmentCount())
    }

    @Test
    fun wrongStateRejected() {
        val v = VoiceTranscriptPlaceholder()
        assertFalse(v.addSegment("نص", 0.5)) // لم يبدأ
        assertTrue(v.begin())
        assertTrue(v.addSegment("نص", 0.5))
        assertFalse(v.begin()) // قيد المعالجة
        v.finish()
        assertFalse(v.addSegment("نص", 0.5))
        assertNull(v.finish())
    }

    @Test
    fun invalidSegmentsRejected() {
        val v = VoiceTranscriptPlaceholder()
        v.begin()
        assertFalse(v.addSegment("   ", 0.5))
        assertFalse(v.addSegment("نص", -0.1))
        assertFalse(v.addSegment("نص", 1.1))
        assertNull(v.finish())
        assertEquals(VoiceTranscriptPlaceholder.State.FAILED, v.state)
    }

    @Test
    fun confidenceHelpers() {
        val v = VoiceTranscriptPlaceholder()
        v.begin()
        v.addSegment("أ", 1.0)
        v.addSegment("ب", 0.5)
        assertEquals(0.75, v.averageConfidence(), 1e-9)
        assertEquals(1, v.lowConfidence(0.8).size)
        v.reset()
        assertEquals(VoiceTranscriptPlaceholder.State.WAITING, v.state)
        assertEquals(0.0, v.averageConfidence(), 1e-9)
    }
}

class WaveformCacheModelTest {

    @Test
    fun downsamplePeaks() {
        val w = WaveformCacheModel(8)
        val s = ShortArray(16) { if (it % 2 == 0) 100 else -50 }
        val d = w.downsample(s)
        assertEquals(8, d.size)
        assertEquals(100, d[0])
    }

    @Test
    fun putGetNormalize() {
        val w = WaveformCacheModel()
        assertTrue(w.put("m1", shortArrayOf(10, -20, 30)))
        assertEquals(3, w.size())
        val n = w.normalized("m1")
        assertEquals(100, n?.get(2))
        assertEquals(33, n?.get(0))
        assertNull(w.normalized("m2"))
        assertFalse(w.put("", shortArrayOf(1)))
    }

    @Test
    fun silenceAndEmpty() {
        val w = WaveformCacheModel()
        val z = w.downsample(ShortArray(0))
        assertEquals(48, z.size)
        assertTrue(w.put("silence", ShortArray(24)))
        val n = w.normalized("silence")
        assertEquals(0, n?.get(0))
        assertTrue(w.remove("silence"))
        assertEquals(0, w.size())
    }
}
