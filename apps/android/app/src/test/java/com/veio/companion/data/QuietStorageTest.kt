package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لتجاوز السكون وشريط التخزين. */
class QuietStorageTest {

    private val HOUR = 3_600_000L

    // ——— QuietOverrideModel ———

    @Test
    fun outsideQuietAlwaysNotifies() {
        val q = QuietOverrideModel()
        assertTrue(q.shouldNotify("c1", false, 0))
    }

    @Test
    fun insideQuietNeedsOverride() {
        val q = QuietOverrideModel()
        assertFalse(q.shouldNotify("c1", true, 0))
        q.grant("c1", 2, 0)
        assertTrue(q.shouldNotify("c1", true, HOUR))
        assertFalse(q.shouldNotify("c1", true, 3 * HOUR))
    }

    @Test
    fun grantRespectsMaxHours() {
        val q = QuietOverrideModel(maxOverrideHours = 8)
        assertNull(q.grant("c1", 9, 0))
        assertEquals(8 * HOUR, q.grant("c1", 8, 0))
    }

    @Test
    fun revokeAndStatusText() {
        val q = QuietOverrideModel()
        assertEquals("خاضعة للسكون العام", q.statusText("c1", 0))
        q.grant("c1", 4, 0)
        assertEquals("متجاوزة لمدة 3 ساعة", q.statusText("c1", HOUR + 1))
        assertTrue(q.revoke("c1"))
        assertFalse(q.revoke("c1"))
        assertEquals("خاضعة للسكون العام", q.statusText("c1", 0))
    }

    @Test
    fun activeCountCountsFreshOnly() {
        val q = QuietOverrideModel()
        q.grant("a", 1, 0)
        q.grant("b", 5, 0)
        assertEquals(1, q.activeCount(2 * HOUR))
    }

    // ——— StorageBannerModel ———

    @Test
    fun levelsFromPercent() {
        val b = StorageBannerModel()
        assertEquals(StorageBannerModel.Level.OK, b.level(50))
        assertEquals(StorageBannerModel.Level.WARN, b.level(90))
        assertEquals(StorageBannerModel.Level.CRITICAL, b.level(96))
    }

    @Test
    fun showOncePerLevelChange() {
        val b = StorageBannerModel()
        assertTrue(b.shouldShow(90))   // تحذير أول مرة
        assertFalse(b.shouldShow(92))  // نفس المستوى
        assertTrue(b.shouldShow(97))   // تصاعد للحرج
        assertFalse(b.shouldShow(50))  // رجوع لطبيعي: لا عرض
        assertTrue(b.shouldShow(90))   // تحذير من جديد
    }

    @Test
    fun textsMatchLevels() {
        val b = StorageBannerModel()
        assertEquals("", b.text(10))
        assertTrue(b.text(90).contains("تنخفض"))
        assertTrue(b.text(97).contains("نظّف"))
    }

    @Test
    fun cleanupSuggestionAfter30Days() {
        val b = StorageBannerModel()
        assertNull(b.cleanupSuggestion(10))
        assertTrue(b.cleanupSuggestion(45)!!.contains("45 يومًا"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidPercentRejected() {
        StorageBannerModel().level(150)
    }
}
