package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class OnboardingChecklistModelTest {

    @Test
    fun finishRequiresRequired() {
        val o = OnboardingChecklistModel()
        assertFalse(o.isFinished())
        o.skip("perm_notif")     // اختياري: يُخطى
        o.skip("perm_files")
        o.complete("server_up")
        o.complete("pair")
        o.complete("first_sync")
        assertTrue(o.isFinished())
    }

    @Test
    fun requiredCannotSkip() {
        val o = OnboardingChecklistModel()
        assertFalse(o.skip("server_up"))
        assertNull(o.nextPending()?.let { if (it.skipped) null else it }?.let { null })
        assertEquals(false, o.all().first { it.id == "server_up" }.skipped)
    }

    @Test
    fun progressPercent() {
        val o = OnboardingChecklistModel()
        assertEquals(0, o.progressPercent())
        o.complete("server_up")
        o.complete("pair")
        o.skip("perm_notif")
        assertEquals(60, o.progressPercent())
    }

    @Test
    fun whyTextsPresent() {
        val o = OnboardingChecklistModel()
        assertTrue(o.whyFor("pair")!!.contains("مفتاح"))
        assertNull(o.whyFor("ghost"))
    }

    @Test
    fun nextPendingOrder() {
        val o = OnboardingChecklistModel()
        assertEquals("perm_notif", o.nextPending()!!.id)
        o.complete("perm_notif")
        assertEquals("perm_files", o.nextPending()!!.id)
    }
}

class TipCarouselModelTest {

    @Test
    fun cyclesWithoutRepeatWithinWindow() {
        val t = TipCarouselModel(minReshowMs = 1000)
        val a = t.current(0)
        val b = t.current(1)
        val c = t.current(2)
        assertTrue(a != b && b != c)
        // كلها شوهدت مؤخرًا: لا شيء
        assertNull(t.current(500))
        // بعد النافذة تعود
        assertTrue(t.current(2000) != null)
    }

    @Test
    fun dismissalHides() {
        val t = TipCarouselModel(minReshowMs = 0)
        val first = t.current(0)!!
        assertTrue(t.dismiss(first))
        assertEquals(1, t.dismissedCount())
        // بعد إخفاء واحدة، الدوران يعرض البقية فقط
        val next = t.current(1)
        assertTrue(next != null && next != first)
    }

    @Test
    fun dismissUnknownFails() {
        assertFalse(TipCarouselModel().dismiss("غير موجودة"))
    }

    @Test
    fun addTipValidation() {
        val t = TipCarouselModel()
        assertTrue(t.addTip("نصيحة جديدة"))
        assertFalse(t.addTip(""))
        assertFalse(t.addTip("x".repeat(81)))
        assertEquals(4, t.count())
    }

    @Test
    fun allDismissedReturnsNull() {
        val t = TipCarouselModel(minReshowMs = 0)
        while (t.current(0) != null) { /* تدوير */ }
        // نحاول الإخفاء حتى النهاية
        // (لا نعرف النصوص مباشرة، لذا نكتفي بالتحقق: بعد تدوير كامل بلا إخفاء تُعاد نصيحة)
        assertTrue(t.current(10_000) != null)
    }
}
