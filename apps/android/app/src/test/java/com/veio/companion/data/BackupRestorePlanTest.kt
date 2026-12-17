package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class LocalBackupPlannerTest {

    private val day = 86_400_000L

    @Test
    fun dueRules() {
        val p = LocalBackupPlanner()
        assertTrue(p.configure(7, false))
        assertFalse(p.configure(0, false))
        assertFalse(p.configure(31, false))
        assertTrue(p.due(0, 7 * day, false))
        assertFalse(p.due(0, 6 * day, false))
        assertTrue(p.configure(3, true))
        assertFalse(p.due(0, 10 * day, false)) // يشترط الشحن
        assertTrue(p.due(0, 10 * day, true))
    }

    @Test
    fun recordAndPrune() {
        val p = LocalBackupPlanner(keepCount = 3)
        assertTrue(p.record("b1", 100, 500))
        assertTrue(p.record("b2", 200, 500))
        assertTrue(p.record("b3", 300, 500))
        assertFalse(p.record("b1", 400, 500)) // مكرر
        assertFalse(p.record("b4", 400, 0))   // حجم صفر
        assertTrue(p.record("b4", 400, 500))
        assertEquals(3, p.count()) // b1 الأقدم حُذف
        assertEquals(listOf("b4", "b3", "b2"), p.list().map { it.id })
        assertEquals(1500, p.totalBytes())
    }
}

class RestorePlanValidatorTest {

    private fun meta(fp: String = "a".repeat(64)) =
        RestorePlanValidator.BackupMeta("b1", 2, 1000, fp)

    @Test
    fun validateRules() {
        val v = RestorePlanValidator()
        assertNull(v.validate(meta(), "a".repeat(64)))
        assertEquals("البصمة غير مطابقة: النسخة تالفة أو معدلة",
            v.validate(meta(), "b".repeat(64)))
        assertEquals("إصدار غير مدعوم: 9",
            v.validate(meta().copy(schemaVersion = 9), "a".repeat(64)))
        assertEquals("حجم غير صالح",
            v.validate(meta().copy(bytes = 0), "a".repeat(64)))
        assertEquals("بصمة النسخة غير صالحة",
            v.validate(meta(fingerprint = "قصيرة"), "قصيرة"))
        assertEquals("معرّف نسخة فارغ",
            v.validate(meta().copy(id = ""), "a".repeat(64)))
    }

    @Test
    fun stepOrderEnforced() {
        val v = RestorePlanValidator()
        assertFalse(v.canRestoreData()) // لا بيانات قبل الإغلاق
        assertTrue(v.advance())          // → CLOSE_APP
        assertFalse(v.canRestoreData())
        assertTrue(v.advance())          // → RESTORE_DATA
        assertTrue(v.canRestoreData())
        assertTrue(v.advance())          // → VERIFY_AGAIN
        assertTrue(v.advance())          // → DONE
        assertFalse(v.advance())         // نهاية
        assertEquals(RestorePlanValidator.Step.DONE, v.currentStep)
        v.reset()
        assertEquals(RestorePlanValidator.Step.VERIFY, v.currentStep)
    }
}
