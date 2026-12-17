package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class VoiceDraftRecorderTest {

    @Test
    fun lifecycleToSaved() {
        val r = VoiceDraftRecorder()
        assertTrue(r.start(0))
        assertTrue(r.tick(5000))
        assertTrue(r.stop())
        assertEquals(5000L, r.save())
        assertTrue(r.canSend())
    }

    @Test
    fun tooShortRejected() {
        val r = VoiceDraftRecorder(minDurationMs = 1000)
        r.start(0)
        r.tick(500)
        r.stop()
        assertNull(r.save())
        assertFalse(r.canSend())
    }

    @Test
    fun autoStopAtMax() {
        val r = VoiceDraftRecorder(maxDurationMs = 10_000)
        r.start(0)
        assertTrue(r.tick(9_999))
        assertFalse(r.tick(12_000))
        assertEquals(VoiceDraftRecorder.State.STOPPED, r.state)
        assertEquals(10_000L, r.elapsedMs)
    }

    @Test
    fun cancelClears() {
        val r = VoiceDraftRecorder()
        r.start(0); r.tick(2000)
        assertTrue(r.cancel())
        assertEquals(VoiceDraftRecorder.State.CANCELLED, r.state)
        assertEquals(0L, r.elapsedMs)
        assertNull(r.save())
    }

    @Test
    fun doubleStartRejected() {
        val r = VoiceDraftRecorder()
        assertTrue(r.start(0))
        assertFalse(r.start(1))
    }

    @Test
    fun saveOnlyWhenStopped() {
        val r = VoiceDraftRecorder()
        r.start(0); r.tick(2000)
        assertNull(r.save()) // ما زال يسجل
        r.stop()
        assertEquals(2000L, r.save())
    }

    @Test
    fun resetToIdle() {
        val r = VoiceDraftRecorder()
        r.start(0); r.stop(); r.save()
        r.reset()
        assertEquals(VoiceDraftRecorder.State.IDLE, r.state)
    }
}

class AudioLevelMeterTest {

    @Test
    fun barsMapping() {
        val m = AudioLevelMeter(bars = 10)
        assertEquals(0, m.barFor(0))
        assertEquals(5, m.barFor(50))
        assertEquals(10, m.barFor(100))
    }

    @Test
    fun peakTracksAndDecays() {
        val m = AudioLevelMeter()
        m.barFor(80)
        assertEquals(80, m.currentPeak())
        m.decay(30)
        assertEquals(50, m.currentPeak())
        repeat(20) { m.decay(10) }
        assertEquals(0, m.currentPeak())
    }

    @Test
    fun clippingDetection() {
        val m = AudioLevelMeter()
        repeat(4) { m.barFor(99) }
        assertFalse(m.isClipping())
        m.barFor(99)
        assertTrue(m.isClipping())
    }

    @Test
    fun resetClears() {
        val m = AudioLevelMeter()
        m.barFor(99)
        m.reset()
        assertEquals(0, m.currentPeak())
        assertFalse(m.isClipping())
    }

    @Test(expected = IllegalArgumentException::class)
    fun outOfRangeSampleThrows() {
        AudioLevelMeter().barFor(101)
    }

    @Test(expected = IllegalArgumentException::class)
    fun badBarsThrow() {
        AudioLevelMeter(bars = 3)
    }
}
