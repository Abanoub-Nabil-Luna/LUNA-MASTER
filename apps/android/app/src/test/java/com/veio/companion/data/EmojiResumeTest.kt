package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية للإيموجي الحديثة واستئناف الصوت. */
class EmojiResumeTest {

    // ——— EmojiRecentsModel ———

    @Test
    fun recentsMoveFrontAndCap() {
        val e = EmojiRecentsModel(recentsCap = 3)
        e.onPicked("😀"); e.onPicked("❤️"); e.onPicked("😂")
        e.onPicked("😀")
        assertEquals(listOf("😀", "😂", "❤️"), e.recents())
        e.onPicked("🙏")
        assertEquals(listOf("🙏", "😀", "😂"), e.recents())
    }

    @Test
    fun fullSetDedupesRecents() {
        val e = EmojiRecentsModel()
        e.onPicked("😀")
        val rest = e.fullSetMinusRecents(listOf("😀", "😢", "😡"))
        assertEquals(listOf("😢", "😡"), rest)
    }

    @Test
    fun invalidEmojiRejected() {
        val e = EmojiRecentsModel()
        var threw = false
        try { e.onPicked("   ") } catch (ex: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun clearReturnsCount() {
        val e = EmojiRecentsModel()
        e.onPicked("😀"); e.onPicked("❤️")
        assertEquals(2, e.clear())
        assertTrue(e.recents().isEmpty())
    }

    // ——— VoiceResumeModel ———

    @Test
    fun saveAndResume() {
        val v = VoiceResumeModel()
        v.savePosition("v1", 30_000, 120_000)
        assertTrue(v.hasResume("v1"))
        assertEquals(30_000L, v.resumeAt("v1"))
    }

    @Test
    fun tailTooCloseStartsFromZero() {
        val v = VoiceResumeModel(resumeTailMillis = 2_000)
        v.savePosition("v1", 1_500, 120_000)
        assertFalse(v.hasResume("v1"))
        assertEquals(0L, v.resumeAt("v1"))
    }

    @Test
    fun finishedDropsEntry() {
        val v = VoiceResumeModel()
        v.savePosition("v1", 119_999, 120_000)
        v.markFinished("v1")
        assertFalse(v.hasResume("v1"))
        assertEquals(0, v.count())
    }

    @Test
    fun lruCapEvictsEldest() {
        val v = VoiceResumeModel(maxEntries = 2)
        v.savePosition("a", 10_000, 60_000)
        v.savePosition("b", 10_000, 60_000)
        v.savePosition("a", 20_000, 60_000) // تحديث a
        v.savePosition("c", 10_000, 60_000) // يطرد b
        assertTrue(v.hasResume("a"))
        assertFalse(v.hasResume("b"))
        assertTrue(v.hasResume("c"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun zeroDurationRejected() {
        VoiceResumeModel().savePosition("v", 0, 0)
    }
}
