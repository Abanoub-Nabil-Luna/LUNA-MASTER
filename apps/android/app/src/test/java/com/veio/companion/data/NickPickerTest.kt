package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية للألقاب ومرشح المنتقي. */
class NickPickerTest {

    private val MB = 1024L * 1024

    // ——— ContactNicknameModel ———

    @Test
    fun setRulesAndDisplay() {
        val n = ContactNicknameModel()
        assertTrue(n.setNickname("c1", " أبو فلان "))
        assertFalse(n.setNickname("c2", "س"))
        assertFalse(n.setNickname("c3", "ط".repeat(31)))
        assertEquals("أبو فلان", n.displayName("c1", "الأصلي"))
        assertEquals("الأصلي", n.displayName("c9", "الأصلي"))
    }

    @Test
    fun clearAndCount() {
        val n = ContactNicknameModel()
        n.setNickname("c1", "لقب")
        assertTrue(n.clearNickname("c1"))
        assertFalse(n.clearNickname("c1"))
        assertEquals(0, n.count())
    }

    @Test
    fun findByPartialCaseInsensitive() {
        val n = ContactNicknameModel()
        n.setNickname("c1", "Work-Ahmed")
        n.setNickname("c2", "family")
        assertEquals(listOf("c1"), n.findByNickname("work"))
        assertTrue(n.findByNickname("").isEmpty())
    }

    @Test
    fun capBlocksNewNotUpdates() {
        val n = ContactNicknameModel(maxNicknames = 1)
        assertTrue(n.setNickname("a", "أول"))
        assertFalse(n.setNickname("b", "ثاني"))
        assertTrue(n.setNickname("a", "تحديث"))  // تحديث مسموح
        assertEquals("تحديث", n.displayName("a", ""))
    }

    @Test
    fun clearAllReturnsCount() {
        val n = ContactNicknameModel()
        n.setNickname("c1", "أ")
        n.setNickname("c2", "ب")
        assertEquals(2, n.clearAll())
        assertEquals(0, n.count())
    }

    // ——— MediaPickerFilterModel ———

    @Test
    fun acceptableByTypeAndSize() {
        val f = MediaPickerFilterModel()
        assertTrue(f.acceptable(MediaPickerFilterModel.Item("a", "image/png", 5 * MB, 1)))
        assertTrue(f.acceptable(MediaPickerFilterModel.Item("b", "video/mp4", 40 * MB, 2)))
        assertFalse(f.acceptable(MediaPickerFilterModel.Item("c", "image/png", 20 * MB, 3)))
        assertFalse(f.acceptable(MediaPickerFilterModel.Item("d", "application/zip", 100, 4)))
        assertFalse(f.acceptable(MediaPickerFilterModel.Item("e", "image/png", 0, 5)))
    }

    @Test
    fun filterSortsNewestFirstAndCaps() {
        val f = MediaPickerFilterModel(displayCap = 2)
        val items = listOf(
            MediaPickerFilterModel.Item("old", "image/png", MB, 100),
            MediaPickerFilterModel.Item("new", "image/png", MB, 300),
            MediaPickerFilterModel.Item("mid", "image/png", MB, 200),
            MediaPickerFilterModel.Item("big", "video/mp4", 99 * MB, 400)
        )
        val out = f.filter(items)
        assertEquals(listOf("new", "mid"), out.map { it.id })
    }

    @Test
    fun exclusionReasons() {
        val f = MediaPickerFilterModel()
        assertEquals("صورة أكبر من الحد",
            f.exclusionReason(MediaPickerFilterModel.Item("a", "image/png", 11 * MB, 1)))
        assertEquals("نوع غير مدعوم",
            f.exclusionReason(MediaPickerFilterModel.Item("b", "text/plain", 10, 2)))
        assertNull(f.exclusionReason(MediaPickerFilterModel.Item("c", "image/png", MB, 3)))
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidCapsRejected() {
        MediaPickerFilterModel(maxVideoBytes = 1024)
    }
}
