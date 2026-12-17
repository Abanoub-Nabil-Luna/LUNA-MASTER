package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لآلة ضغط التسجيل. */
class RecordGestureTest {

    @Test
    fun quickTapCancels() {
        val m = RecordGestureModel(armMillis = 150)
        m.onPressDown(0)
        assertEquals(RecordGestureModel.State.CANCELLED, m.onPressUp(50))
        m.settle()
        assertEquals(RecordGestureModel.State.IDLE, m.state)
    }

    @Test
    fun holdBecomesRecordingThenSent() {
        val m = RecordGestureModel(armMillis = 150, lockSlideMillis = 1_000)
        m.onPressDown(0)
        m.onDrag(500, 0.2, 0.0)
        assertEquals(RecordGestureModel.State.RECORDING, m.state)
        assertTrue(m.showWaveform())
        assertEquals(RecordGestureModel.State.SENT, m.onPressUp(600))
    }

    @Test
    fun slideUpLocks() {
        val m = RecordGestureModel()
        m.onPressDown(0)
        m.onDrag(500, 0.5, 0.0)
        m.onDrag(800, 1.4, 0.0)
        assertEquals(RecordGestureModel.State.LOCKED, m.state)
        assertEquals(RecordGestureModel.State.LOCKED, m.onPressUp(900))
        assertEquals(RecordGestureModel.State.SENT, m.sendFromLock())
    }

    @Test
    fun slideLeftCancels() {
        val m = RecordGestureModel()
        m.onPressDown(0)
        m.onDrag(300, 0.3, 0.0)
        m.onDrag(400, 0.3, 1.5)
        assertEquals(RecordGestureModel.State.CANCELLED, m.state)
        assertFalse(m.cancelZoneActive())
    }

    @Test
    fun dragBeforeArmingStaysArming() {
        val m = RecordGestureModel(armMillis = 150, lockSlideMillis = 1_000)
        m.onPressDown(0)
        m.onDrag(100, 0.2, 0.0)
        assertEquals(RecordGestureModel.State.ARMING, m.state)
        assertTrue(m.cancelZoneActive())
    }

    @Test
    fun settleIgnoresOtherStates() {
        val m = RecordGestureModel()
        m.onPressDown(0)
        m.settle()
        assertEquals(RecordGestureModel.State.ARMING, m.state)
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeDragRatioRejected() {
        val m = RecordGestureModel()
        m.onPressDown(0)
        m.onDrag(10, -0.5, 0.0)
    }
}
