package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PhotoCaptionModelTest {

    private val c = PhotoCaptionModel()

    @Test
    fun emptyOk() {
        val v = c.validate(null)
        assertTrue(v.ok && v.cleaned.isEmpty())
        assertTrue(c.validate("   ").ok)
        assertTrue(c.validate("").ok)
    }

    @Test
    fun secretsRejected() {
        assertFalse(c.validate("مفتاحي sk-abc123").ok)
        assertFalse(c.validate("api_key=xyz789").ok)
        assertFalse(c.validate("password: hunter2").ok)
        assertFalse(c.validate("Bearer eyJhbGciOi").ok)
    }

    @Test
    fun lengthAndCleaning() {
        val v = c.validate("سطر\nثاني")
        assertTrue(v.ok)
        assertEquals("سطر ثاني", v.cleaned)
        val long = "ص".repeat(200)
        val v2 = c.validate(long)
        assertTrue(v2.ok)
        assertEquals(150, v2.cleaned.length)
        assertTrue(v2.note.contains("قُصت"))
        assertEquals("صورة جميلة", c.autoFromFileName("صورة_جميلة-01.jpg"))
        assertFalse(c.affectsUpload())
    }
}

class ImageOrientationModelTest {

    private val o = ImageOrientationModel()

    @Test
    fun normalizeQuadrants() {
        assertEquals(0, o.normalize(0))
        assertEquals(90, o.normalize(90))
        assertEquals(180, o.normalize(180))
        assertEquals(270, o.normalize(270))
        assertEquals(90, o.normalize(450))
        assertEquals(270, o.normalize(-90))
        assertEquals(0, o.normalize(359)) // 359→270? لا: 359/90=3 → 270
    }

    @Test
    fun displaySwap() {
        val d = o.displaySize(800, 600, 0)!!
        assertEquals(800, d.width); assertEquals(600, d.height)
        val d2 = o.displaySize(800, 600, 90)!!
        assertEquals(600, d2.width); assertEquals(800, d2.height)
        val d3 = o.displaySize(800, 600, 270)!!
        assertEquals(600, d3.width); assertEquals(800, d3.height)
        val d4 = o.displaySize(800, 600, 180)!!
        assertEquals(800, d4.width); assertEquals(600, d4.height)
        assertNull(o.displaySize(0, 100, 0))
        assertNull(o.displaySize(100, -5, 0))
    }

    @Test
    fun portraitAndAspect() {
        assertTrue(o.isPortrait(600, 800, 0))
        assertFalse(o.isPortrait(600, 800, 90)) // بعد التدوير تصبح أفقية
        assertEquals(133, o.aspect100(800, 600, 0))
        assertEquals(75, o.aspect100(600, 800, 0))
        assertNull(o.aspect100(0, 0, 0))
    }
}
