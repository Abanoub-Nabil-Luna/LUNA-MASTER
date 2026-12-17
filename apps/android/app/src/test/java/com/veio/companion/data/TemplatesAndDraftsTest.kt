package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MessageTemplatesModelTest {

    @Test
    fun fillReplacesPlaceholders() {
        val m = MessageTemplatesModel()
        assertEquals("مرحبًا أحمد، كيف حالك؟", m.fill("t1", mapOf("name" to "أحمد")))
        assertEquals("أذكّرك بموعدنا الساعة 17:30.", m.fill("t3", mapOf("time" to "17:30")))
    }

    @Test
    fun missingPlaceholderRemoved() {
        val m = MessageTemplatesModel()
        val out = m.fill("t1", emptyMap())
        assertEquals("مرحبًا، كيف حالك؟", out)
    }

    @Test
    fun unknownIdReturnsNull() {
        val m = MessageTemplatesModel()
        assertNull(m.fill("nope", emptyMap()))
    }

    @Test
    fun addRemoveAndCategories() {
        val m = MessageTemplatesModel()
        assertTrue(m.add("t9", "", "نص تجريبي"))
        assertEquals("عام", m.find("t9")?.category)
        assertFalse(m.add("t9", "عام", "مكرر"))
        assertFalse(m.add("t10", "عام", "  "))
        assertTrue(m.remove("t9"))
        assertFalse(m.remove("t9"))
        assertTrue(m.categories().contains("تحية"))
        assertEquals(2, m.byCategory("تحية").size)
    }
}

class DraftSuggestionsModelTest {

    @Test
    fun learnAndSuggest() {
        val m = DraftSuggestionsModel()
        m.learn("أريد فتح الرسائل")
        m.learn("أريد فتح الإعدادات")
        m.learn("أريد إغلاق التطبيق")
        val s = m.suggest("أريد")
        assertTrue(s.contains("فتح"))
        assertTrue(s.contains("إغلاق"))
        assertEquals(3, s.size)
    }

    @Test
    fun weightOrdering() {
        val m = DraftSuggestionsModel()
        m.learn("افتح الرسائل"); m.learn("افتح الرسائل"); m.learn("افتح الكاميرا")
        val s = m.suggest("افتح", 2)
        assertEquals("الرسائل", s[0])
        assertEquals(2, s.size)
    }

    @Test
    fun edgeCases() {
        val m = DraftSuggestionsModel()
        assertFalse(m.learn("كلمة"))
        assertFalse(m.learn("   "))
        assertTrue(m.suggest("").isEmpty())
        assertTrue(m.suggest("كلمة_غير_موجودة").isEmpty())
        assertEquals(emptyList<String>(), m.suggest("أريد", 0))
    }

    @Test
    fun forgetAndClear() {
        val m = DraftSuggestionsModel()
        m.learn("افتح الرسائل")
        assertTrue(m.forgetPair("افتح", "الرسائل"))
        assertFalse(m.forgetPair("افتح", "الرسائل"))
        assertEquals(0, m.vocabularySize())
        m.learn("افتح الكاميرا")
        m.clear()
        assertEquals(0, m.vocabularySize())
    }
}
