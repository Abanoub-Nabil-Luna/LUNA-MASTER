package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات بوابة مستوى الصوت ومدير المسودات (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*VoiceLevelGate*" --tests "*VoiceDraftManager*"
 */
class VoiceLevelGateTest {

    private val gate = VoiceLevelGate()

    @Test
    fun emptySamplesAreFullySilent() {
        assertEquals(0, gate.frameLevel(IntArray(0)))
    }

    @Test
    fun fullScaleSamplesAreMaxLevel() {
        // موجة مربعة عند أقصى PCM16: RMS = 32767 → dB=0 → level=100.
        val samples = IntArray(100) { if (it % 2 == 0) 32767 else -32767 }
        assertEquals(100, gate.frameLevel(samples))
    }

    @Test
    fun quarterAmplitudeIsAboutHalfScale() {
        // RMS = 32767/4 → -12.04dB → 100 - 12.04*2.2 ≈ 73.5 → 73.
        val samples = IntArray(100) { if (it % 2 == 0) 8191 else -8191 }
        val level = gate.frameLevel(samples)
        assertTrue("المستوى بين 70 و 77، فعليه " + level, level in 70..77)
    }

    @Test
    fun silenceIsBelowThreshold() {
        assertTrue(gate.isSilent(0))
        assertTrue(gate.isSilent(7))
        assertFalse(gate.isSilent(8))
        assertFalse(gate.isSilent(90))
    }

    @Test
    fun trackerTriggersAfterConsecutiveSilentFrames() {
        val tracker = gate.silentTracker()
        repeat(39) { assertFalse(tracker.onFrame(0)) }
        assertTrue(tracker.onFrame(0))
        assertEquals(40, tracker.silentCount())
    }

    @Test
    fun voicedFrameResetsTracker() {
        val tracker = gate.silentTracker()
        repeat(20) { tracker.onFrame(0) }
        tracker.onFrame(90) // صوت حقيقي يكسر التسلسل
        assertEquals(0, tracker.silentCount())
        repeat(39) { assertFalse(tracker.onFrame(0)) }
        assertTrue(tracker.onFrame(0))
    }

    @Test
    fun trackerResetClearsCount() {
        val tracker = gate.silentTracker()
        repeat(10) { tracker.onFrame(0) }
        tracker.reset()
        assertEquals(0, tracker.silentCount())
    }

    @Test
    fun configRejectsNonsense() {
        val cases = listOf(
            { c: VoiceLevelGate.Config -> c.copy(silenceLevel = 101) },
            { c: VoiceLevelGate.Config -> c.copy(silenceLevel = -1) },
            { c: VoiceLevelGate.Config -> c.copy(autoStopFrames = 0) },
            { c: VoiceLevelGate.Config -> c.copy(frameClamp = 0) },
            { c: VoiceLevelGate.Config -> c.copy(dbScale = 0.0) }
        )
        for (tweak in cases) {
            var threw = false
            try { VoiceLevelGate.Config().let(tweak) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue(threw)
        }
    }
}

class VoiceDraftManagerTest {

    private val mgr = VoiceDraftManager()

    @Test
    fun fullLifecycleRecordingToUploaded() {
        val id = mgr.start(1_000L)
        assertEquals(VoiceDraftManager.DraftState.RECORDING, mgr.get(id)?.state)
        val draft = mgr.finish(id, durationMs = 45_000, sizeBytes = 200_000, mime = "audio/ogg")
        assertEquals(VoiceDraftManager.DraftState.READY, draft.state)
        assertEquals(1, mgr.ready().size)
        val uploaded = mgr.markUploaded(id)
        assertEquals(VoiceDraftManager.DraftState.UPLOADED, uploaded.state)
        assertEquals(0, mgr.ready().size)
    }

    @Test
    fun doubleUploadRejected() {
        val id = mgr.start(0)
        mgr.finish(id, 1_000, 10_000, "audio/ogg")
        mgr.markUploaded(id)
        var threw = false
        try { mgr.markUploaded(id) } catch (e: IllegalStateException) { threw = true }
        assertTrue("الرفع المزدوج يجب أن يُرفض", threw)
    }

    @Test
    fun durationOverTenMinutesRejected() {
        val id = mgr.start(0)
        var threw = false
        try { mgr.finish(id, 10 * 60 * 1000L + 1, 100_000, "audio/ogg") }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun exactlyTenMinutesAccepted() {
        val id = mgr.start(0)
        val draft = mgr.finish(id, 10 * 60 * 1000L, 1_000_000, "audio/webm")
        assertEquals(10 * 60 * 1000L, draft.durationMs)
    }

    @Test
    fun sizeOverLimitRejected() {
        val id = mgr.start(0)
        var threw = false
        try { mgr.finish(id, 1_000, 4L * 1024 * 1024 + 1, "audio/ogg") }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun unsupportedMimeRejected() {
        val id = mgr.start(0)
        var threw = false
        try { mgr.finish(id, 1_000, 10_000, "audio/x-wav") }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun mimeNormalizedToLowercase() {
        val id = mgr.start(0)
        val draft = mgr.finish(id, 1_000, 10_000, "  AUDIO/OGG  ")
        assertEquals("audio/ogg", draft.mime)
    }

    @Test
    fun cancelFromRecordingAndReady() {
        val a = mgr.start(0)
        val cancelledA = mgr.cancel(a)
        assertEquals(VoiceDraftManager.DraftState.CANCELLED, cancelledA.state)
        val b = mgr.start(0)
        mgr.finish(b, 500, 5_000, "audio/mp4")
        val cancelledB = mgr.cancel(b)
        assertEquals(VoiceDraftManager.DraftState.CANCELLED, cancelledB.state)
        assertEquals(0, mgr.ready().size)
    }

    @Test
    fun cancelAfterUploadRejected() {
        val id = mgr.start(0)
        mgr.finish(id, 500, 5_000, "audio/ogg")
        mgr.markUploaded(id)
        var threw = false
        try { mgr.cancel(id) } catch (e: IllegalStateException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun finishWithoutStartRejected() {
        var threw = false
        try { mgr.finish("draft-999", 500, 5_000, "audio/ogg") }
        catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun unknownIdReturnsNull() {
        assertNull(mgr.get("nope"))
    }

    @Test
    fun readyIsSortedNewestFirst() {
        val a = mgr.start(100L)
        val b = mgr.start(200L)
        val c = mgr.start(300L)
        for (id in listOf(a, b, c)) mgr.finish(id, 1_000, 1_000, "audio/ogg")
        assertEquals(listOf(c, b, a), mgr.ready().map { it.id })
    }

    @Test
    fun liveCountIgnoresFinishedBusiness() {
        val a = mgr.start(0)
        val b = mgr.start(0)
        mgr.finish(a, 100, 1_000, "audio/ogg") // a جاهزة (حية)
        mgr.markUploaded(a) // a تاريخية
        assertEquals(1, mgr.liveCount()) // b فقط
        mgr.cancel(b)
        assertEquals(0, mgr.liveCount())
    }

    @Test
    fun capacityEvictsOldest() {
        val small = VoiceDraftManager(VoiceDraftManager.Config(capacity = 2))
        val a = small.start(1L)
        small.start(2L)
        small.start(3L) // يطرد a
        assertNull(small.get(a))
        assertEquals(2, small.size())
    }

    @Test
    fun uploadedDraftIsImmutableBusiness() {
        val id = mgr.start(0)
        mgr.finish(id, 500, 5_000, "audio/ogg")
        mgr.markUploaded(id)
        // أي محاولة إعادة إنهاء بعد الرفع مرفوضة (النسخة لا تعود جاهزة).
        var threw = false
        try { mgr.finish(id, 700, 6_000, "audio/ogg") } catch (e: IllegalStateException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun configRejectsNonsense() {
        val cases = listOf(
            { c: VoiceDraftManager.Config -> c.copy(maxDurationMs = 0) },
            { c: VoiceDraftManager.Config -> c.copy(maxRawBytes = 0) },
            { c: VoiceDraftManager.Config -> c.copy(capacity = 0) }
        )
        for (tweak in cases) {
            var threw = false
            try { VoiceDraftManager.Config().let(tweak) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue(threw)
        }
    }
}
