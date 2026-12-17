package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لسرعة التشغيل وتخطي الصمت. */
class VoicePlaybackTest {

    // ——— VoicePlaybackSpeedModel ———

    @Test
    fun cycleWalksAllSpeedsAndWraps() {
        val m = VoicePlaybackSpeedModel()
        assertEquals(1.0, m.current(), 0.0001)
        assertEquals("1×", m.label())
        m.cycle()
        assertEquals(1.25, m.current(), 0.0001)
        m.cycle(); m.cycle()
        assertEquals(2.0, m.current(), 0.0001)
        m.cycle()
        assertEquals(1.0, m.current(), 0.0001)
    }

    @Test
    fun selectOnlyKnownSpeeds() {
        val m = VoicePlaybackSpeedModel()
        assertTrue(m.select(1.5))
        assertEquals(1.5, m.current(), 0.0001)
        assertFalse(m.select(3.0))
    }

    @Test
    fun positionRemapKeepsRatio() {
        val m = VoicePlaybackSpeedModel()
        // 1000ms عند 1.0 = 1000ms محتوى → عند 2.0 يظهر 500ms
        assertEquals(500L, m.remapPosition(1000L, 1.0, 2.0))
        assertEquals(1000L, m.remapPosition(500L, 2.0, 1.0))
    }

    @Test
    fun toggleSkipSilenceFlips() {
        val m = VoicePlaybackSpeedModel()
        assertFalse(m.skipSilence)
        assertTrue(m.toggleSkipSilence())
        assertFalse(m.toggleSkipSilence())
    }

    // ——— SilenceSkipModel ———

    private fun energyOf(vararg pattern: Double): List<Double> = pattern.toList()

    @Test
    fun detectsLongSilenceOnly() {
        val s = SilenceSkipModel(minSilenceMillis = 700)
        // 10 عينات × 200ms = 2000ms: صمت من 600..1400 (4 عينات = 800ms)
        val e = energyOf(1.0, 0.9, 0.0, 0.0, 0.0, 0.0, 1.0, 0.8, 0.0, 0.0)
        val segs = s.detectSilences(e, 200L)
        assertEquals(1, segs.size)
        assertEquals(400L, segs[0].startMillis)
        assertEquals(1200L, segs[0].endMillis)
    }

    @Test
    fun shortBurstsNotSkipped() {
        val s = SilenceSkipModel(minSilenceMillis = 700)
        val e = energyOf(0.0, 0.0, 1.0, 0.0, 0.0, 1.0)
        assertTrue(s.detectSilences(e, 100L).isEmpty())
    }

    @Test
    fun emptyAndFlatInputs() {
        val s = SilenceSkipModel()
        assertTrue(s.detectSilences(emptyList(), 100L).isEmpty())
        assertTrue(s.detectSilences(listOf(0.0, 0.0), 100L).isEmpty())
    }

    @Test
    fun compactDurationAndReverseMapping() {
        val s = SilenceSkipModel()
        val segs = listOf(SilenceSkipModel.Segment(1000L, 3000L))
        assertEquals(8000L, s.compactedDuration(10000L, segs))
        // الموضع المضغوط 8000 يقع بعد نهاية الصمت الأصلي 3000 → +2000
        assertEquals(10000L, s.originalPosition(8000L, segs))
    }

    @Test
    fun describeReportsSeconds() {
        val s = SilenceSkipModel()
        val segs = listOf(SilenceSkipModel.Segment(0L, 2000L))
        val d = s.describe(6000L, segs)
        assertTrue(d.contains("مقاطع صمت: 1"))
        assertTrue(d.contains("توفير 2 ثانية"))
    }
}
