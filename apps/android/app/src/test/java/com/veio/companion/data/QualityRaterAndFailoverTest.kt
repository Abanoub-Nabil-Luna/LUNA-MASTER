package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ConnectionQualityRaterTest {

    @Test
    fun excellentOnFastStable() {
        val r = ConnectionQualityRater()
        repeat(6) { r.recordLatency(80) }
        assertEquals(ConnectionQualityRater.Grade.EXCELLENT, r.grade())
    }

    @Test
    fun poorOnVerySlow() {
        val r = ConnectionQualityRater()
        repeat(6) { r.recordLatency(2000) }
        assertEquals(ConnectionQualityRater.Grade.POOR, r.grade())
    }

    @Test
    fun downAfterFailures() {
        val r = ConnectionQualityRater()
        repeat(3) { r.recordLatency(50) }
        repeat(5) { r.recordFailure() }
        assertEquals(ConnectionQualityRater.Grade.DOWN, r.grade())
    }

    @Test
    fun insufficientSamplesPoor() {
        val r = ConnectionQualityRater()
        r.recordLatency(10)
        assertEquals(ConnectionQualityRater.Grade.POOR, r.grade())
    }

    @Test
    fun noSamplesDown() {
        assertEquals(ConnectionQualityRater.Grade.DOWN, ConnectionQualityRater().grade())
    }

    @Test
    fun negativeIgnored() {
        val r = ConnectionQualityRater()
        r.recordLatency(-5)
        assertEquals(0, r.sampleCount())
    }

    @Test
    fun windowDropsOld() {
        val r = ConnectionQualityRater(maxSamples = 3)
        r.recordLatency(10); r.recordLatency(10); r.recordLatency(10)
        r.recordLatency(1000)
        assertEquals(3, r.sampleCount())
        assertTrue(r.averageMs() > 300)
    }

    @Test
    fun reset() {
        val r = ConnectionQualityRater()
        r.recordLatency(10)
        r.reset()
        assertEquals(ConnectionQualityRater.Grade.DOWN, r.grade())
    }
}

class FailoverEndpointPickerTest {

    @Test
    fun startsWithPreferred() {
        assertEquals("127.0.0.1:8765", FailoverEndpointPicker().current())
    }

    @Test
    fun nextUntilExhausted() {
        val p = FailoverEndpointPicker(listOf("127.0.0.1:1", "127.0.0.1:2"))
        assertEquals("127.0.0.1:2", p.next())
        assertNull(p.next())
        assertEquals("127.0.0.1:2", p.current())
    }

    @Test
    fun failoverAfterThreeFailures() {
        val p = FailoverEndpointPicker(listOf("127.0.0.1:1", "127.0.0.1:2"))
        assertFalse(p.onCurrentFailure())
        assertFalse(p.onCurrentFailure())
        assertTrue(p.onCurrentFailure()) // انتقل للبدل
        assertEquals("127.0.0.1:2", p.current())
    }

    @Test
    fun successResetsAttempts() {
        val p = FailoverEndpointPicker(listOf("127.0.0.1:1", "127.0.0.1:2"))
        p.onCurrentFailure()
        p.onCurrentFailure()
        p.onCurrentSuccess()
        assertFalse(p.onCurrentFailure())
        assertEquals("127.0.0.1:1", p.current())
    }

    @Test
    fun filtersNonLocal() {
        val p = FailoverEndpointPicker(listOf("evil.example.com:80", "127.0.0.1:1"))
        assertTrue(p.allLocal())
        assertEquals(1, p.candidatesCount())
    }

    @Test(expected = IllegalArgumentException::class)
    fun emptyRejected() {
        FailoverEndpointPicker(emptyList())
    }
}
