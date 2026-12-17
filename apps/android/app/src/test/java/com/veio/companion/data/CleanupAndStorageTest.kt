package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MediaCleanupPlannerTest {

    private val p = MediaCleanupPlanner(keepDays = 30)

    private fun old(days: Long) = days * 24L * 60 * 60 * 1000

    @Test
    fun essentialNeverDeleted() {
        val d = p.decide(MediaCleanupPlanner.Item("مسودة", 1000, old(90), uploaded = false, isEssential = true), 0)
        assertFalse(d.delete)
        assertTrue(d.reason.contains("أساسي"))
    }

    @Test
    fun freshKept() {
        val d = p.decide(MediaCleanupPlanner.Item("صورة", 1000, old(5), uploaded = true, isEssential = false), 0)
        assertFalse(d.delete)
        assertTrue(d.reason.contains("فترة الاحتفاظ"))
    }

    @Test
    fun oldUploadedDeleted() {
        val d = p.decide(MediaCleanupPlanner.Item("صورة", 1000, old(45), uploaded = true, isEssential = false), 0)
        assertTrue(d.delete)
        assertTrue(d.reason.contains("مرفوع"))
    }

    @Test
    fun oldFailedDeleted() {
        val d = p.decide(MediaCleanupPlanner.Item("فاشل", 1000, old(45), uploaded = false, isEssential = false), 0)
        assertTrue(d.delete)
        assertTrue(d.reason.contains("فاشل"))
    }

    @Test
    fun exactlyKeepAgeKept() {
        val d = p.decide(MediaCleanupPlanner.Item("حد", 1, old(30), uploaded = true, isEssential = false), 0)
        assertFalse(d.delete)
    }

    @Test
    fun underNoOverageNoCleanup() {
        val plan = p.planOverage(listOf(
            MediaCleanupPlanner.Item("أ", 10L * 1024 * 1024, 0, true, false)
        ), nowMs = 0)
        assertTrue(plan.toDelete.isEmpty())
        assertEquals(0, plan.freedBytes)
    }

    @Test
    fun overageDeletesOldestFirst() {
        val items = listOf(
            MediaCleanupPlanner.Item("قديم", 30L * 1024 * 1024, old(60), true, false),
            MediaCleanupPlanner.Item("حديث", 80L * 1024 * 1024, old(1), true, false),
            MediaCleanupPlanner.Item("أساسي", 5L * 1024 * 1024, old(90), false, true)
        )
        val plan = p.planOverage(items, nowMs = 0)
        assertEquals(listOf("قديم"), plan.toDelete.map { it.name })
        assertTrue(plan.keptEssential == 1)
        assertTrue(plan.freedBytes > 0)
    }

    @Test
    fun overageNeverTouchesEssential() {
        val items = List(10) {
            MediaCleanupPlanner.Item("كبير$it", 20L * 1024 * 1024, old(it + 1L), true, it == 0)
        }
        val plan = p.planOverage(items, nowMs = 0)
        assertTrue(plan.toDelete.none { it.isEssential })
    }

    @Test
    fun describeArabic() {
        val plan = MediaCleanupPlanner.CleanupPlan(
            listOf(MediaCleanupPlanner.Item("أ", 30L * 1024 * 1024, 1, true, false)),
            30L * 1024 * 1024, 0
        )
        assertTrue(p.describe(plan).contains("سيحرر"))
        assertTrue(p.describe(MediaCleanupPlanner.CleanupPlan(emptyList(), 0, 0)).contains("لا تنظيف"))
    }
}

class StorageUsageModelTest {

    private val m = StorageUsageModel()

    @Test
    fun emptyUsageNoCategories() {
        assertTrue(m.categories(StorageUsageModel.Usage()).isEmpty())
        assertFalse(m.shouldWarn(StorageUsageModel.Usage()))
    }

    @Test
    fun categoriesSortedDescending() {
        val u = StorageUsageModel.Usage(imagesBytes = 300, voiceBytes = 100, filesBytes = 500, thumbsCacheBytes = 100)
        val cats = m.categories(u)
        assertEquals("الملفات", cats[0].label)
        assertEquals("الصور", cats[1].label)
    }

    @Test
    fun percentsSumApproximately100() {
        val u = StorageUsageModel.Usage(imagesBytes = 300, voiceBytes = 100, filesBytes = 500, thumbsCacheBytes = 100)
        val sum = m.categories(u).sumOf { it.percent }
        assertTrue(sum in 99..101)
    }

    @Test
    fun warnThresholdReached() {
        val half = StorageUsageModel.Usage(imagesBytes = 250L * 1024 * 1024)
        assertFalse(m.shouldWarn(half))
        val near = StorageUsageModel.Usage(imagesBytes = 450L * 1024 * 1024)
        assertTrue(m.shouldWarn(near))
    }

    @Test
    fun statusLineFormatsAndWarns() {
        val near = StorageUsageModel.Usage(imagesBytes = 450L * 1024 * 1024)
        val s = m.statusLine(near)
        assertTrue(s.contains("450/500"))
        assertTrue(s.contains("اقترب"))
        val low = m.statusLine(StorageUsageModel.Usage(imagesBytes = 100L * 1024 * 1024))
        assertFalse(low.contains("اقترب"))
    }

    @Test
    fun biggestCategory() {
        val u = StorageUsageModel.Usage(voiceBytes = 700, filesBytes = 10)
        assertEquals("الرسائل الصوتية", m.biggestCategory(u)!!.label)
        assertNull(m.biggestCategory(StorageUsageModel.Usage()))
    }

    @Test
    fun customWarnPercent() {
        val strict = StorageUsageModel(warnAtPercent = 10)
        assertTrue(strict.shouldWarn(StorageUsageModel.Usage(filesBytes = 60L * 1024 * 1024)))
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidWarnPercentRejected() {
        StorageUsageModel(warnAtPercent = 0)
    }
}
