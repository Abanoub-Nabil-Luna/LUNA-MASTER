package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لفقاعة الكتابة وكثافة العرض. */
class TypingDensityTest {

    // ——— TypingBubbleModel ———

    @Test
    fun singleTyperText() {
        val t = TypingBubbleModel()
        t.onTyping("أحمد", 100)
        assertEquals("أحمد يكتب", t.bubbleText(200))
    }

    @Test
    fun twoTypersJoinedWithWaw() {
        val t = TypingBubbleModel()
        t.onTyping("أحمد", 100)
        t.onTyping("سارة", 150)
        assertEquals("أحمد وسارة يكتبون", t.bubbleText(200))
    }

    @Test
    fun capShowsOthersCount() {
        val t = TypingBubbleModel(displayCap = 1)
        t.onTyping("أحمد", 100)
        t.onTyping("سارة", 100)
        t.onTyping("منى", 100)
        assertEquals("أحمد و2 آخرون يكتبون", t.bubbleText(150))
    }

    @Test
    fun timeoutRemovesQuietTypers() {
        val t = TypingBubbleModel(timeoutMillis = 1_000)
        t.onTyping("أحمد", 0)
        t.onTyping("سارة", 900)
        assertEquals(listOf("سارة"), t.activeNames(1_200))
        assertEquals("سارة يكتب", t.bubbleText(1_200))
        assertNull(t.bubbleText(5_000))
    }

    @Test
    fun clearEmpties() {
        val t = TypingBubbleModel()
        t.onTyping("أحمد", 0)
        assertEquals(1, t.clear())
        assertNull(t.bubbleText(1))
    }

    // ——— ChatDensityModel ———

    @Test
    fun defaultsComfortAndCycles() {
        val d = ChatDensityModel()
        assertEquals(ChatDensityModel.Mode.COMFORT, d.current())
        assertEquals("مريح", d.label())
        d.cycle()
        assertEquals(ChatDensityModel.Mode.ROOMY, d.current())
        assertEquals(12, d.bubbleGapDp())
        d.cycle()
        assertEquals(ChatDensityModel.Mode.COMPACT, d.current())
        assertTrue(d.hideInlineTimestamps())
        d.cycle()
        assertEquals(ChatDensityModel.Mode.COMFORT, d.current())
    }

    @Test
    fun thumbnailSizesBounded() {
        val d = ChatDensityModel()
        d.setMode(ChatDensityModel.Mode.COMPACT)
        assertEquals(96, d.thumbnailMaxDp())
        d.setMode(ChatDensityModel.Mode.ROOMY)
        assertEquals(180, d.thumbnailMaxDp())
    }
}
