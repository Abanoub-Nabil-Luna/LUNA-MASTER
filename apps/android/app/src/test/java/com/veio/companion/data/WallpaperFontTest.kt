package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية للخلفية ومقياس الخط. */
class WallpaperFontTest {

    // ——— ChatWallpaperModel ———

    @Test
    fun setOnlyKnownPatterns() {
        val w = ChatWallpaperModel()
        assertTrue(w.setWallpaper("c1", "موج"))
        assertEquals("موج", w.effective("c1"))
        assertFalse(w.setWallpaper("c1", "نمط غير موجود"))
        assertEquals("موج", w.effective("c1"))
    }

    @Test
    fun defaultIsPlain() {
        val w = ChatWallpaperModel()
        assertEquals("سادة", w.effective("غير موجود"))
        assertEquals(0, w.customizedCount())
    }

    @Test
    fun dimFollowsDarkMode() {
        assertEquals(0.0, ChatWallpaperModel(darkMode = false).dimLevel(), 0.0001)
        assertEquals(0.35, ChatWallpaperModel(darkMode = true).dimLevel(), 0.0001)
    }

    @Test
    fun resetReturnsToPlain() {
        val w = ChatWallpaperModel()
        w.setWallpaper("c1", "زخرفة")
        assertTrue(w.reset("c1"))
        assertEquals("سادة", w.effective("c1"))
        assertFalse(w.reset("c1"))
    }

    // ——— FontScaleModel ———

    @Test
    fun startsDefaultAndMovesInSteps() {
        val f = FontScaleModel()
        assertEquals(1.0, f.current(), 0.0001)
        assertEquals(1.15, f.increase(), 0.0001)
        assertEquals(1.0, f.decrease(), 0.0001)
    }

    @Test
    fun boundsClampAtEdges() {
        val f = FontScaleModel()
        repeat(10) { f.increase() }
        assertEquals(1.6, f.current(), 0.0001)
        repeat(10) { f.decrease() }
        assertEquals(0.85, f.current(), 0.0001)
    }

    @Test
    fun bubbleLinesGrowWithCap() {
        val f = FontScaleModel()
        repeat(10) { f.increase() }
        assertEquals(8, f.maxBubbleLines())
        f.reset()
        assertEquals(4, f.maxBubbleLines())
    }

    @Test
    fun headerScaleHalfEffect() {
        val f = FontScaleModel()
        f.increase() // 1.15
        assertEquals(1.075, f.headerScale(), 0.0001)
    }

    @Test
    fun describeMatchesValue() {
        val f = FontScaleModel()
        assertEquals("خط افتراضي", f.describe())
        f.increase()
        assertEquals("خط مكبّر", f.describe())
        f.reset(); f.decrease()
        assertEquals("خط صغير", f.describe())
    }
}
