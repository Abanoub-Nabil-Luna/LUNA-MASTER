package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AccessibilityLabelsModelTest {

    private val a = AccessibilityLabelsModel()

    @Test
    fun bubbleDescription() {
        assertEquals("رسالة من أحمد في 10:30", a.bubble("أحمد", mine = false, hasAttachment = false, time = "10:30"))
        assertEquals("رسالة من أنت مع مرفق في 10:30", a.bubble("أحمد", mine = true, hasAttachment = true, time = "10:30"))
        assertEquals("رسالة", a.bubble("", false, false, "10:30"))
    }

    @Test
    fun attachmentDescription() {
        assertEquals("مرفق صورة pic.png، الحجم 2 ك.ب", a.attachment("pic.png", "صورة", "2 ك.ب"))
        assertEquals("مرفق", a.attachment("", "صورة", "1 ك.ب"))
    }

    @Test
    fun sendButtonStates() {
        assertEquals("إرسال الرسالة", a.sendButton(true))
        assertTrue(a.sendButton(false).contains("غير متاح"))
    }

    @Test
    fun unreadArabicCounts() {
        assertEquals("لا رسائل غير مقروءة", a.unreadBadge(0))
        assertEquals("رسالة غير مقروءة واحدة", a.unreadBadge(1))
        assertEquals("رسالتان غير مقروءتان", a.unreadBadge(2))
        assertEquals("5 رسائل غير مقروءة", a.unreadBadge(5))
        assertEquals("أكثر من 10 رسائل غير مقروءة", a.unreadBadge(11))
    }

    @Test(expected = IllegalArgumentException::class)
    fun negativeUnreadThrows() {
        a.unreadBadge(-1)
    }
}

class FocusOrderModelTest {

    @Test
    fun navigationAndWrap() {
        val f = FocusOrderModel(wrapAround = true)
        assertTrue(f.setOrder(listOf("a", "b", "c")))
        assertEquals("b", f.next("a"))
        assertEquals("c", f.next("b"))
        assertEquals("a", f.next("c")) // حلقة
        assertEquals("a", f.previous("b"))
        assertEquals("c", f.previous("a"))
    }

    @Test
    fun noWrapStops() {
        val f = FocusOrderModel(wrapAround = false)
        f.setOrder(listOf("a", "b"))
        assertNull(f.next("b"))
        assertNull(f.previous("a"))
    }

    @Test
    fun unknownCurrent() {
        val f = FocusOrderModel()
        f.setOrder(listOf("a", "b"))
        assertEquals("a", f.next("ghost")) // يبدأ من الأول
        assertEquals("b", f.previous("ghost")) // من الأخير
    }

    @Test
    fun dedupeAndBlankFilter() {
        val f = FocusOrderModel()
        assertTrue(f.setOrder(listOf("a", "a", "", "b")))
        assertEquals(2, f.size())
        assertFalse(f.setOrder(emptyList()))
        assertFalse(f.contains("z"))
    }
}
