package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لجولة التعريف وخطواتها. */
class IntroTourTest {

    private fun tour(): TourStepModel = TourStepModel(
        listOf(
            TourStepModel.Step("attach", "أرفق صورة", "اضغط المشبك لاختيار ملف", "clip_button", true),
            TourStepModel.Step("voice", "رسالة صوتية", "اضغط الميكروفون للتسجيل", "mic_button", false)
        )
    )

    @Test
    fun needsIntroUntilSeen() {
        val f = FeatureIntroModel()
        assertTrue(f.needsIntro("attach"))
        f.markSeen("attach")
        assertFalse(f.needsIntro("attach"))
    }

    @Test
    fun orderFiltersSeenFeatures() {
        val f = FeatureIntroModel()
        f.markSeen("b")
        assertEquals(listOf("a", "c"), f.orderForTour(listOf("a", "b", "c")))
    }

    @Test
    fun dismissAllCountsSeenPlusVersion() {
        val f = FeatureIntroModel(seenVersion = 3)
        f.markSeen("x")
        assertEquals(4, f.dismissAllForever())
    }

    @Test
    fun navigationForwardBackward() {
        val t = tour()
        assertEquals(1, t.stepNumber())
        assertTrue(t.hasNext())
        t.next()
        assertEquals(2, t.stepNumber())
        assertFalse(t.hasNext())
        assertNull(t.next())
        assertEquals("رسالة صوتية", t.current()?.title)
        t.previous()
        assertEquals("أرفق صورة", t.current()?.title)
    }

    @Test
    fun restartReturnsToFirst() {
        val t = tour()
        t.next()
        t.restart()
        assertEquals(1, t.stepNumber())
    }

    @Test
    fun bubblePlacementText() {
        val t = tour()
        assertEquals("أسفل العنصر", t.bubblePlacement())
        t.next()
        assertEquals("فوق العنصر", t.bubblePlacement())
    }

    @Test(expected = IllegalArgumentException::class)
    fun blankTitleRejected() {
        TourStepModel(listOf(TourStepModel.Step("a", "", "نص", "هدف", true)))
    }
}
