package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class BackupScheduleModelTest {

    @Test
    fun dueWithConditions() {
        val b = BackupScheduleModel()
        assertTrue(b.configure(charging = false, wifi = true, windowStart = 120))
        assertFalse(b.dueNow(1000, charging = false, wifi = false, minuteOfDay = 130)) // بلا واي فاي
        assertFalse(b.dueNow(1000, charging = false, wifi = true, minuteOfDay = 500))  // خارج النافذة
        assertTrue(b.dueNow(1000, charging = false, wifi = true, minuteOfDay = 130))
    }

    @Test
    fun minIntervalRespected() {
        val b = BackupScheduleModel(minIntervalMs = 1000)
        assertTrue(b.configure(false, false, 0))
        b.recordBackup(1000)
        assertFalse(b.dueNow(1500, false, false, 10))
        assertTrue(b.dueNow(2500, false, false, 10))
        b.recordBackup(3000)
        assertEquals(3000, b.lastBackup())
    }

    @Test
    fun chargingRequired() {
        val b = BackupScheduleModel()
        assertTrue(b.configure(charging = true, wifi = false, windowStart = 0))
        assertFalse(b.dueNow(1000, charging = false, wifi = false, minuteOfDay = 10))
        assertTrue(b.dueNow(1000, charging = true, wifi = false, minuteOfDay = 10))
    }

    @Test
    fun badWindowRejected() {
        val b = BackupScheduleModel()
        assertFalse(b.configure(false, false, 1500))
        assertEquals(120, b.windowStartMin) // بقي الافتراضي
    }
}

class RetentionPolicyModelTest {

    private val day = 24L * 60 * 60 * 1000

    @Test
    fun agePrune() {
        val p = RetentionPolicyModel(maxCopies = 10, maxAgeDays = 7)
        val copies = listOf(
            RetentionPolicyModel.Copy("old", day * 0),
            RetentionPolicyModel.Copy("new", day * 20)
        )
        val del = p.prune(copies, nowMs = day * 21)
        assertEquals(listOf("old"), del)
    }

    @Test
    fun countCapOldestFirst() {
        val p = RetentionPolicyModel(maxCopies = 2, maxAgeDays = 100)
        val copies = listOf(
            RetentionPolicyModel.Copy("a", day * 1),
            RetentionPolicyModel.Copy("b", day * 2),
            RetentionPolicyModel.Copy("c", day * 3)
        )
        assertEquals(listOf("a"), p.prune(copies, day * 3))
        assertEquals(listOf("b", "c"), p.survivors(copies, day * 3).map { it.id })
    }

    @Test
    fun importantExemptFromAgeNotCap() {
        val p = RetentionPolicyModel(maxCopies = 2, maxAgeDays = 5)
        val copies = listOf(
            RetentionPolicyModel.Copy("imp", day * 0, important = true), // قديم لكن مهم
            RetentionPolicyModel.Copy("b", day * 10),
            RetentionPolicyModel.Copy("c", day * 11)
        )
        // المهم لا يحذف بالعمر، لكن السقف 2 يحذف الأقدم (imp)
        assertEquals(listOf("imp"), p.prune(copies, day * 11))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badPolicyThrows() {
        RetentionPolicyModel(maxCopies = 0)
    }
}
