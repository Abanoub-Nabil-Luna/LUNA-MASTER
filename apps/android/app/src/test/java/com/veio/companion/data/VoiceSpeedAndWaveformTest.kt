package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class VoiceNoteSpeedModelTest {

    @Test
    fun cycleThroughSpeeds() {
        val v = VoiceNoteSpeedModel()
        assertEquals(1.0f, v.current())
        assertEquals(1.5f, v.cycle())
        assertEquals(2.0f, v.cycle())
        assertEquals(1.0f, v.cycle()) // يعود للبداية
    }

    @Test
    fun setSpeedValidates() {
        val v = VoiceNoteSpeedModel()
        assertTrue(v.setSpeed(2.0f))
        assertEquals(2.0f, v.current())
        assertFalse(v.setSpeed(1.25f))
        assertEquals(2.0f, v.current())
    }

    @Test
    fun advanceScaled() {
        val v = VoiceNoteSpeedModel()
        v.setSpeed(2.0f)
        assertEquals(2000L, v.advance(0, 1000, 60_000))
        v.setSpeed(1.0f)
        assertEquals(1500L, v.advance(1000, 500, 60_000))
    }

    @Test
    fun advanceClamps() {
        val v = VoiceNoteSpeedModel()
        assertEquals(60_000L, v.advance(59_000, 5_000, 60_000))
        assertEquals(0L, v.advance(500, -5000, 60_000))
    }

    @Test
    fun skips() {
        val v = VoiceNoteSpeedModel()
        assertEquals(15_000L, v.skipForward(0, 60_000))
        assertEquals(5_000L, v.skipBackward(15_000, 60_000))
        assertEquals(0L, v.skipBackward(5_000, 60_000))
    }

    @Test
    fun finishedAtEnd() {
        val v = VoiceNoteSpeedModel()
        assertTrue(v.finished(60_000, 60_000))
        assertFalse(v.finished(59_999, 60_000))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badDurationThrows() {
        v0().advance(0, 1, 0)
    }
    private fun v0() = VoiceNoteSpeedModel()
}

class WaveformSamplerTest {

    private val w = WaveformSampler(buckets = 4)

    @Test
    fun compressMaxPerBucket() {
        val out = w.compress(listOf(255, 0, 10, 20, 200, 30, 40, 50))
        assertEquals(listOf(100, 7, 78, 19), out)
    }

    @Test
    fun emptySamplesZero() {
        assertEquals(listOf(0, 0, 0, 0), w.compress(emptyList()))
    }

    @Test
    fun bucketAtPositions() {
        assertEquals(0, w.bucketAt(0, 1000))
        assertEquals(2, w.bucketAt(500, 1000))
        assertEquals(3, w.bucketAt(999, 1000))
        assertEquals(3, w.bucketAt(5000, 1000)) // مقصوص
    }

    @Test
    fun fillPercent() {
        assertEquals(50, w.fillPercent(500, 1000))
        assertEquals(100, w.fillPercent(2000, 1000))
        assertEquals(0, w.fillPercent(0, 1000))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badBucketsThrow() {
        WaveformSampler(buckets = 2)
    }
}
