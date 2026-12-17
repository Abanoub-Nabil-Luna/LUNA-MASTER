package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات JVM نقية لآلة حالة التسجيل الصوتي — ساعة محقونة بلا جهاز.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*VoiceRecorderStateMachineTest*"
 */
class VoiceRecorderStateMachineTest {

    private val MAX = 10L * 60 * 1000

    private fun machine(clock: MutableList<Long>): VoiceRecorderStateMachine =
        VoiceRecorderStateMachine(maxDurationMs = MAX, nowMs = { clock[0] })

    // ---------- البداية ----------

    @Test
    fun startsIdleAndNotRecording() {
        val recorder = machine(mutableListOf(0L))
        assertEquals(VoiceRecorderState.IDLE, recorder.state)
        assertFalse(recorder.isRecording)
        assertEquals(0L, recorder.elapsedMs())
    }

    @Test
    fun start_movesToRecordingAndEmitsStart() {
        val recorder = machine(mutableListOf(1000L))
        val outcome = recorder.start()
        assertEquals(VoiceRecorderState.RECORDING, recorder.state)
        assertTrue(recorder.isRecording)
        assertEquals(1, outcome.effects.size)
        assertEquals(VoiceRecorderEffect.StartRecorder, outcome.effects[0])
        assertNull(outcome.recording)
    }

    @Test
    fun doubleStart_isRejectedWithError() {
        val recorder = machine(mutableListOf(0L))
        recorder.start()
        val outcome = recorder.start()
        assertEquals(VoiceRecorderState.RECORDING, recorder.state)
        assertTrue(outcome.effects[0] is VoiceRecorderEffect.ShowError)
        assertNull(outcome.recording)
    }

    // ---------- الإيقاف اليدوي ----------

    @Test
    fun stop_producesRecordingWithClampedDuration() {
        val clock = mutableListOf(1000L)
        val recorder = machine(clock)
        recorder.start()
        clock[0] = 4000L
        val outcome = recorder.stop()
        assertEquals(VoiceRecorderState.READY, recorder.state)
        assertEquals(3000L, outcome.recording?.durationMs)
        assertEquals(VoiceRecorderEffect.StopRecorder, outcome.effects[0])
    }

    @Test
    fun stop_clampsNegativeClockSkewToZero() {
        val clock = mutableListOf(5000L)
        val recorder = machine(clock)
        recorder.start()
        clock[0] = 3000L
        assertEquals(0L, recorder.stop().recording?.durationMs)
    }

    @Test
    fun stop_fromIdleIsRejected() {
        val recorder = machine(mutableListOf(0L))
        val outcome = recorder.stop()
        assertNull(outcome.recording)
        assertTrue(outcome.effects[0] is VoiceRecorderEffect.ShowError)
    }

    // ---------- التوقف الآلي عند الحد ----------

    @Test
    fun tick_beforeMaxDoesNothing() {
        val clock = mutableListOf(0L)
        val recorder = machine(clock)
        recorder.start()
        clock[0] = MAX - 1
        val outcome = recorder.tick()
        assertEquals(VoiceRecorderState.RECORDING, recorder.state)
        assertNull(outcome.recording)
        assertEquals(0, outcome.effects.size)
    }

    @Test
    fun tick_atMaxAutoStopsWithMaxDuration() {
        val clock = mutableListOf(0L)
        val recorder = machine(clock)
        recorder.start()
        clock[0] = MAX
        val outcome = recorder.tick()
        assertEquals(VoiceRecorderState.READY, recorder.state)
        assertEquals(MAX, outcome.recording?.durationMs)
        assertEquals(VoiceRecorderEffect.StopRecorder, outcome.effects[0])
    }

    @Test
    fun tick_outsideRecordingIsNoop() {
        val recorder = machine(mutableListOf(0L))
        assertNull(recorder.tick().recording)
    }

    @Test
    fun maxDuration_matchesServerContract() {
        assertEquals(600_000L, MAX)
    }

    // ---------- الإلغاء ----------

    @Test
    fun discard_whileRecordingStopsWithoutRecording() {
        val recorder = machine(mutableListOf(0L))
        recorder.start()
        val outcome = recorder.discard()
        assertEquals(VoiceRecorderState.IDLE, recorder.state)
        assertEquals(VoiceRecorderEffect.StopRecorder, outcome.effects[0])
        assertNull(outcome.recording)
    }

    @Test
    fun discard_afterReadyDropsRecording() {
        val clock = mutableListOf(0L)
        val recorder = machine(clock)
        recorder.start()
        clock[0] = 1000L
        recorder.stop()
        assertEquals(VoiceRecorderState.READY, recorder.state)
        val outcome = recorder.discard()
        assertEquals(VoiceRecorderState.IDLE, recorder.state)
        assertEquals(0, outcome.effects.size)
    }

    @Test
    fun discard_fromIdleIsNoop() {
        val recorder = machine(mutableListOf(0L))
        assertEquals(0, recorder.discard().effects.size)
    }

    // ---------- إعادة التسجيل بعد الجاهزية ----------

    @Test
    fun restart_fromReadyStartsFreshRecording() {
        val clock = mutableListOf(0L)
        val recorder = machine(clock)
        recorder.start()
        clock[0] = 2000L
        recorder.stop()
        clock[0] = 10_000L
        val outcome = recorder.start()
        assertEquals(VoiceRecorderState.RECORDING, recorder.state)
        assertEquals(VoiceRecorderEffect.StartRecorder, outcome.effects[0])
        clock[0] = 11_500L
        assertEquals(1500L, recorder.stop().recording?.durationMs)
    }

    // ---------- الإذن ----------

    @Test
    fun micPermissionGranted_isNoop() {
        val recorder = machine(mutableListOf(0L))
        assertEquals(0, recorder.onMicPermission(true).effects.size)
    }

    @Test
    fun micPermissionDenied_whileIdleShowsErrorOnly() {
        val recorder = machine(mutableListOf(0L))
        val outcome = recorder.onMicPermission(false)
        assertEquals(VoiceRecorderState.IDLE, recorder.state)
        assertEquals(1, outcome.effects.size)
        assertTrue(outcome.effects[0] is VoiceRecorderEffect.ShowError)
        assertNull(outcome.recording)
    }

    @Test
    fun micPermissionRevoked_whileRecordingStopsImmediately() {
        val recorder = machine(mutableListOf(0L))
        recorder.start()
        val outcome = recorder.onMicPermission(false)
        assertEquals(VoiceRecorderState.READY, recorder.state)
        assertTrue(outcome.effects.any { it is VoiceRecorderEffect.StopRecorder })
        assertTrue(outcome.effects.any { it is VoiceRecorderEffect.ShowError })
        assertNull(outcome.recording)
    }

    // ---------- التهيئة ----------

    @Test
    fun rejectsNonPositiveMaxDuration() {
        try {
            VoiceRecorderStateMachine(maxDurationMs = 0L)
            org.junit.Assert.fail("كان يجب رفض المدة الصفرية")
        } catch (expected: IllegalArgumentException) {
            assertTrue(expected.message!!.isNotBlank())
        }
    }
}
