package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class VoicePlaybackControlTest {

    private fun ctrl() = VoicePlaybackControl(totalMs = 60_000)

    @Test
    fun playFromIdle() {
        val c = ctrl()
        assertTrue(c.play(0))
        assertEquals(VoicePlaybackControl.State.PLAYING, c.current())
    }

    @Test
    fun doublePlayRejected() {
        val c = ctrl()
        c.play(0)
        assertFalse(c.play(1))
    }

    @Test
    fun pauseResume() {
        val c = ctrl()
        c.play(0)
        assertTrue(c.pause())
        assertEquals(VoicePlaybackControl.State.PAUSED, c.current())
        assertTrue(c.play(1))
        assertEquals(VoicePlaybackControl.State.PLAYING, c.current())
    }

    @Test
    fun syncFinishesAtEnd() {
        val c = ctrl()
        c.play(0)
        c.syncPosition(60_000)
        assertEquals(VoicePlaybackControl.State.FINISHED, c.current())
        c.play(2)
        assertEquals(0L, c.position()) // إعادة من البداية
    }

    @Test
    fun syncClamps() {
        val c = ctrl()
        c.syncPosition(999_999)
        assertEquals(60_000L, c.position())
        c.syncPosition(-5)
        assertEquals(0L, c.position())
    }

    @Test
    fun jumps() {
        val c = ctrl()
        assertEquals(10_000L, c.jump(VoicePlaybackControl.Jump.FORWARD_10))
        assertEquals(40_000L, c.jump(VoicePlaybackControl.Jump.FORWARD_30))
        assertEquals(30_000L, c.jump(VoicePlaybackControl.Jump.BACK_10))
        assertEquals(0L, c.jump(VoicePlaybackControl.Jump.START))
    }

    @Test
    fun jumpClamped() {
        val c = ctrl()
        assertEquals(60_000L, c.jump(VoicePlaybackControl.Jump.FORWARD_30))
        assertEquals(VoicePlaybackControl.State.FINISHED, c.current())
    }

    @Test
    fun progressPercent() {
        val c = ctrl()
        c.syncPosition(30_000)
        assertEquals(50, c.progressPercent())
    }
}

class VoiceSpeedPolicyTest {

    private val p = VoiceSpeedPolicy()

    @Test
    fun speedCycle() {
        assertEquals(1.25f, p.next(1.0f))
        assertEquals(1.5f, p.next(1.25f))
        assertEquals(1.0f, p.next(2.0f)) // يعود للعادية
        assertEquals(1.0f, p.next(0.3f)) // غير معروفة → عادية
    }

    @Test
    fun validity() {
        assertTrue(p.isValid(2.0f))
        assertFalse(p.isValid(1.1f))
        assertFalse(p.isValid(-1f))
    }

    @Test
    fun suggestionsByDuration() {
        assertEquals(1.0f, p.suggested(30_000))
        assertEquals(1.25f, p.suggested(120_000))
        assertEquals(1.5f, p.suggested(300_000))
    }

    @Test
    fun labelsArabic() {
        assertEquals("عادية", p.label(1.0f))
        assertEquals("الأسرع", p.label(2.0f))
        assertEquals("غير معروفة", p.label(0.5f))
    }

    @Test
    fun remainingScaled() {
        assertEquals(30_000L, p.estimatedRemainingMs(60_000, 0, 2.0f))
        assertEquals(60_000L, p.estimatedRemainingMs(60_000, 30_000, 1.0f))
        assertEquals(0L, p.estimatedRemainingMs(60_000, 60_000, 1.0f))
    }

    @Test(expected = IllegalArgumentException::class)
    fun zeroSpeedRejected() {
        p.estimatedRemainingMs(60_000, 0, 0f)
    }
}

class PlaybackPositionStoreTest {

    private val s = PlaybackPositionStore(maxEntries = 2)

    @Test
    fun saveAndResume() {
        assertTrue(s.save("a", 30_000, 60_000))
        assertEquals(30_000L, s.resumeFor("a"))
    }

    @Test
    fun nearEndNotSaved() {
        assertFalse(s.save("a", 59_500, 60_000)) // 99.2%
        assertNull(s.resumeFor("a"))
    }

    @Test
    fun completeClearsSaved() {
        s.save("a", 10_000, 60_000)
        assertFalse(s.save("a", 60_000, 60_000))
        assertNull(s.resumeFor("a"))
    }

    @Test
    fun invalidInputsRejected() {
        assertFalse(s.save("", 1, 60_000))
        assertFalse(s.save("a", -1, 60_000))
        assertFalse(s.save("a", 1, 0))
    }

    @Test
    fun capEvictsOldest() {
        s.save("a", 1000, 60_000)
        s.save("b", 2000, 60_000)
        s.save("c", 3000, 60_000)
        assertEquals(2, s.size())
        assertNull(s.resumeFor("a"))
        assertTrue(s.resumeFor("c") != null)
    }

    @Test
    fun manualClear() {
        s.save("a", 1000, 60_000)
        s.clear("a")
        assertNull(s.resumeFor("a"))
    }
}
