package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class MessageSearchModelTest {

    private val s = MessageSearchModel()

    private fun msgs(vararg texts: String) = texts.map { it to 0L }

    @Test
    fun normalizeUnifiesHamzaAndTashkeel() {
        assertEquals("مرحبا", s.normalize("مَرْحَبًا"))
        assertEquals("احمد", s.normalize("أحمد"))
        assertEquals("اسئله", s.normalize("أسئلة"))
        assertEquals("مدينه", s.normalize("مدينة"))
        assertEquals("علي", s.normalize("عليٍ"))
    }

    @Test
    fun emptyQueryNoHits() {
        assertTrue(s.search("   ", msgs("مرحبا")).isEmpty())
    }

    @Test
    fun arabicSearchWithDiacriticsInQuery() {
        val hits = s.search("مَرْحَبًا", msgs("مرحبا بالعالم", "وداعا"))
        assertEquals(1, hits.size)
        assertTrue(hits[0].text.contains("مرحبا"))
    }

    @Test
    fun multiTermOrLogic() {
        val hits = s.search("مرحبا وداعا", msgs("مرحبا", "وداعا", "لا شيء"))
        assertEquals(2, hits.size)
    }

    @Test
    fun newestFirst() {
        val hits = s.search("كلمة", listOf("كلمة قديمة" to 100L, "كلمة جديدة" to 500L))
        assertEquals(500L, hits[0].atMs)
    }

    @Test
    fun resultsCapped() {
        val many = (1..100).map { "كلمة $it" to it.toLong() }
        assertEquals(50, s.search("كلمة", many).size)
    }

    @Test
    fun contextWindowWithEllipsis() {
        val long = "ا".repeat(30) + "هدف" + "ب".repeat(30)
        val hits = s.search("هدف", listOf(long to 1L))
        assertTrue(hits[0].text.startsWith("…"))
        assertTrue(hits[0].text.endsWith("…"))
    }

    @Test
    fun contextNoEllipsisWhenInside() {
        val hits = s.search("هدف", listOf("هدف هنا" to 1L))
        assertFalse(hits[0].text.startsWith("…"))
    }

    @Test
    fun queryHardCapped() {
        assertEquals(60, s.cleanQuery("س".repeat(100)).length)
    }

    @Test
    fun newlinesInQueryFlattened() {
        assertEquals("سطر سطر", s.cleanQuery("سطر\nسطر"))
    }

    @Test
    fun countMatches() {
        val m = msgs("مرحبا", "مرحبا ثانية", "لا")
        assertEquals(2, s.countMatches("مرحبا", m))
        assertEquals(0, s.countMatches("", m))
    }
}

class AttachmentCaptionModelTest {

    private val c = AttachmentCaptionModel()

    @Test
    fun blankCaptionAcceptedEmpty() {
        val r = c.validate("")
        assertTrue(r.accepted)
        assertEquals("", r.caption)
        val n = c.validate(null)
        assertTrue(n.accepted)
    }

    @Test
    fun normalCaptionKept() {
        val r = c.validate("صورة الاجتماع")
        assertTrue(r.accepted)
        assertEquals("صورة الاجتماع", r.caption)
    }

    @Test
    fun newlinesFlattened() {
        val r = c.validate("سطر1\nسطر2")
        assertTrue(r.accepted)
        assertFalse(r.caption.contains('\n'))
        assertEquals("سطر1 سطر2", r.caption)
    }

    @Test
    fun overLongTruncated() {
        val r = c.validate("ط".repeat(300))
        assertTrue(r.accepted)
        assertEquals(200, r.caption.length)
        assertTrue(r.reason.contains("200"))
    }

    @Test
    fun secretLikeRejected() {
        assertFalse(c.validate("api_key=abc123").accepted)
        assertFalse(c.validate("sk-live_xxxxx").accepted)
        assertFalse(c.validate("password: 1234").accepted)
        assertFalse(c.validate("Bearer eyJhbGc").accepted)
        assertTrue(c.validate("مفتاح الاجتماع الرئيسي").accepted) // كلمة عادية ليست نمطًا
    }

    @Test
    fun autoCaptionCleansName() {
        assertEquals("تقرير 2024 النهائي", c.autoCaption("تقرير-2024_النهائي.pdf"))
        assertEquals("صورة", c.autoCaption("صورة.jpg"))
    }

    @Test
    fun autoCaptionCapsLength() {
        assertEquals(200, c.autoCaption("ط".repeat(300) + ".png").length)
    }

    @Test
    fun compressionUnaffected() {
        assertFalse(c.affectsCompression())
    }
}
