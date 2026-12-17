package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class VoiceNoteRecorderModelTest {

    @Test
    fun fullSession() {
        val r = VoiceNoteRecorderModel(60_000)
        assertTrue(r.start(0))
        assertFalse(r.start(1)) // مكرر
        assertTrue(r.tick(1000))
        assertTrue(r.tick(2000))
        assertEquals(2000, r.elapsedMs())
        assertTrue(r.pause())
        assertFalse(r.tick(3000)) // متوقف مؤقتًا
        assertTrue(r.resume(5000))
        assertTrue(r.tick(6000))
        assertEquals(3000, r.elapsedMs()) // 2000 + 1000 (تخطى الإيقاف)
        assertEquals(3000, r.finish())
        assertEquals(VoiceNoteRecorderModel.State.FINISHED, r.state)
    }

    @Test
    fun maxDurationAutoFinish() {
        val r = VoiceNoteRecorderModel(2000)
        r.start(0)
        assertTrue(r.tick(1000))
        assertFalse(r.tick(3000)) // بلغ الحد → أنهى
        assertEquals(VoiceNoteRecorderModel.State.FINISHED, r.state)
        assertNull(r.finish())
    }

    @Test
    fun silenceAndSummary() {
        val r = VoiceNoteRecorderModel()
        r.start(0)
        assertTrue(r.reportSample(10, 50))  // صمت
        assertFalse(r.reportSample(80, 50)) // صوت
        assertTrue(r.reportSample(20, 50))
        assertEquals(2, r.silenceCount())
        assertFalse(r.reportSample(10, 50).let { r.state == VoiceNoteRecorderModel.State.IDLE })
        r.tick(65_000) // 1:05
        assertTrue(r.summary().startsWith("تسجيل 1:05"))
        assertTrue(r.summary().contains("مقاطع صمت: 2"))
    }
}

class AudioTrimmerModelTest {

    private val t = AudioTrimmerModel(10_000)

    @Test
    fun trimValid() {
        val r = t.trim(1000, 5000)!!
        assertEquals(4000, t.durationOf(r))
        assertEquals(40, t.keptPercent(r))
    }

    @Test
    fun trimInvalid() {
        assertNull(t.trim(-1, 5000))
        assertNull(t.trim(1000, 10_001))
        assertNull(t.trim(5000, 1000))      // نطاق معكوس
        assertNull(t.trim(0, 400))          // أقصر من الحد الأدنى
        assertNull(t.trim(0, 500))
        assertEquals(500, t.trim(0, 501)?.second)
    }

    @Test
    fun trimEdges() {
        val r = t.trimEdges(1000, 500)!!
        assertEquals(Pair(1000, 9500), r)
        assertEquals(8500, t.durationOf(r))
        assertNull(t.trimEdges(6000, 6000)) // يبقى أقل من الحد الأدنى
    }
}
