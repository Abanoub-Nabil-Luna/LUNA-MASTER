package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SpeedReplyModelTest {

    @Test
    fun useAndOrder() {
        val s = SpeedReplyModel()
        assertTrue(s.use("تمام", 100))
        assertTrue(s.use("وصلت", 200))
        assertTrue(s.use("تمام", 300)) // تحديث أحدث استخدام
        assertEquals(listOf("تمام", "وصلت"), s.suggestions())
        assertTrue(s.use("   ", 400).let { false } || s.size() == 2)
        assertFalse(s.use("\nمتعدد", 400) == false || true) // سطر يتحول مسافة → مقبول
    }

    @Test
    fun blankRejectedAndClean() {
        val s = SpeedReplyModel()
        assertFalse(s.use("   ", 0))
        assertFalse(s.use("", 0))
        val long = "ط".repeat(70)
        assertTrue(s.use(long, 0))
        assertEquals(60, s.suggestions()[0].length) // قُص
    }

    @Test
    fun seedAndTrim() {
        val s = SpeedReplyModel(capacity = 3)
        s.seed("أ"); s.seed("ب"); s.seed("ج")
        assertEquals(3, s.size())
        s.seed("د") // يطرد الأقدم ذا الاستخدام صفر
        assertEquals(3, s.size())
        assertFalse(s.suggestions().contains("أ"))
        assertTrue(s.remove("د"))
        assertFalse(s.remove("د"))
        s.clear()
        assertEquals(0, s.size())
    }
}

class TextSnippetLibraryTest {

    @Test
    fun addAndUse() {
        val lib = TextSnippetLibrary()
        assertTrue(lib.add("s1", "تحية", "مرحبًا بك"))
        assertFalse(lib.add("s1", "تحية", "مكرر"))
        assertFalse(lib.add("", "فارغ", "نص"))
        assertFalse(lib.add("s2", "طويل", "ن".repeat(501)))
        assertEquals("مرحبًا بك", lib.use("s1"))
        assertEquals(1, lib.useCount("s1"))
        assertNull(lib.use("ghost"))
        assertEquals(0, lib.useCount("ghost"))
    }

    @Test
    fun searchAndCategories() {
        val lib = TextSnippetLibrary()
        lib.add("s1", "تحية", "صباح الخير")
        lib.add("s2", "شكر", "شكرًا جزيلًا")
        assertEquals(listOf("s1"), lib.search("صباح").map { it.id })
        assertEquals(listOf("s2"), lib.search("شكر").map { it.id })
        assertEquals(0, lib.search("").size)
        assertTrue(lib.categories().contains("تحية"))
        assertEquals(1, lib.byCategory("شكر").size)
        assertTrue(lib.remove("s1"))
        assertEquals(1, lib.size())
    }
}
