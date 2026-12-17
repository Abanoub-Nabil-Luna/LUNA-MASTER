package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية للسحب وتصحيح التفريغ. */
class SwipeTranscriptTest {

    // ——— SwipeActionModel ———

    @Test
    fun rightSwipeBeyondThresholdReacts() {
        val m = SwipeActionModel(triggerRatio = 0.35)
        val (action, ratio, hint) = m.resolve(true, 50f, 100f)
        assertEquals(SwipeActionModel.Action.REACT, action)
        assertEquals(0.5, ratio, 0.0001)
        assertEquals("أفلت للتفاعل", hint)
    }

    @Test
    fun belowThresholdNoAction() {
        val m = SwipeActionModel(triggerRatio = 0.35)
        val (action, _, hint) = m.resolve(true, 20f, 100f)
        assertEquals(SwipeActionModel.Action.NONE, action)
        assertEquals("", hint)
    }

    @Test
    fun leftActionSwitchable() {
        val m = SwipeActionModel(triggerRatio = 0.35)
        val (a1, _, _) = m.resolve(false, 50f, 100f)
        assertEquals(SwipeActionModel.Action.ARCHIVE, a1)
        assertTrue(m.setLeftAction(SwipeActionModel.Action.MUTE))
        val (a2, _, hint) = m.resolve(false, 50f, 100f)
        assertEquals(SwipeActionModel.Action.MUTE, a2)
        assertEquals("أفلت للكتم", hint)
    }

    @Test
    fun invalidLeftActionRejected() {
        val m = SwipeActionModel()
        assertFalse(m.setLeftAction(SwipeActionModel.Action.REACT))
    }

    @Test
    fun hapticFiresAtThreshold() {
        val m = SwipeActionModel(triggerRatio = 0.5)
        assertFalse(m.hapticAtThreshold(0.49))
        assertTrue(m.hapticAtThreshold(0.5))
    }

    // ——— TranscriptFixModel ———

    @Test
    fun applyReplacesFirstAndRecords() {
        val t = TranscriptFixModel()
        val out = t.apply("سجلنا اجتماع الاجتماع صباحًا", "اجتماع", "جلسة")
        assertEquals("سجلنا جلسة الاجتماع صباحًا", out)
        assertEquals(1, t.historyCount())
    }

    @Test
    fun noChangeNotRecorded() {
        val t = TranscriptFixModel()
        val out = t.apply("نص سليم", "غير موجود", "بديل")
        assertEquals("نص سليم", out)
        assertEquals(0, t.historyCount())
    }

    @Test
    fun undoReturnsPrevious() {
        val t = TranscriptFixModel()
        val fixed = t.apply("خطأ مطبعي", "خطأ", "صواب")
        assertEquals("خطأ مطبعي", t.undo())
        assertEquals(0, t.historyCount())
        assertNull(t.undo())
    }

    @Test
    fun changeRatioAndMinorRule() {
        val t = TranscriptFixModel()
        assertEquals(0.0, t.changeRatio("نفس", "نفس"), 0.0001)
        assertTrue(t.isMinorEdit("مرحبا", "مرحبا!"))
        assertFalse(t.isMinorEdit("نص قصير", "نص مختلف تمامًا عن القديم طويل"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun blankWrongRejected() {
        TranscriptFixModel().apply("نص", " ", "بديل")
    }
}
