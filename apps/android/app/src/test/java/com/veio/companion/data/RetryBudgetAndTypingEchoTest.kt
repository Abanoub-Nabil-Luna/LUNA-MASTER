package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class RetryBudgetModelTest {

    @Test
    fun consumeAndRefill() {
        val b = RetryBudgetModel(capacity = 3, refillPerWindow = 1, windowMs = 1000)
        assertTrue(b.tryConsume(0))
        assertTrue(b.tryConsume(100))
        assertTrue(b.tryConsume(200))
        assertFalse(b.tryConsume(300)) // نفد
        assertEquals(0, b.available(300))
        // نافذة جديدة: تجديد 1
        assertTrue(b.tryConsume(1001))
        assertEquals(0, b.available(1001))
    }

    @Test
    fun windowsRecovery() {
        val b = RetryBudgetModel(capacity = 2, refillPerWindow = 2, windowMs = 1000)
        assertTrue(b.tryConsume(0))
        assertTrue(b.tryConsume(0))
        assertFalse(b.tryConsume(500))
        assertEquals(2, b.available(2000)) // نوافذ مرت → تجديد كامل
    }

    @Test
    fun adminRefillAndBounds() {
        val b = RetryBudgetModel(capacity = 5, refillPerWindow = 1, windowMs = 1000)
        b.tryConsume(0)
        assertEquals(5, b.adminRefill(99)) // سقف السعة
        try {
            RetryBudgetModel(capacity = 0)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
        try {
            RetryBudgetModel(capacity = 5, refillPerWindow = 6)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
    }
}

class TypingEchoModelTest {

    @Test
    fun showExtendHide() {
        val e = TypingEchoModel(minVisibleMs = 500)
        assertTrue(e.show("c1", 0, 2000))
        assertFalse(e.show("c1", 500, 3000)) // تمديد بلا وميض
        assertEquals(listOf("c1"), e.visibleIds())
        assertFalse(e.hide("c1", 400)) // أدنى ظهور لم يتحقق
        assertTrue(e.hide("c1", 600))  // رسالة وصلت → إخفاء
        assertEquals(0, e.visibleIds().size)
    }

    @Test
    fun sweepExpired() {
        val e = TypingEchoModel(minVisibleMs = 100)
        e.show("a", 0, 1000)
        e.show("b", 500, 1000)
        assertTrue(e.sweep(400).isEmpty())
        assertEquals(listOf("a"), e.sweep(1200))
        assertEquals(listOf("b"), e.sweep(1600))
    }

    @Test
    fun capacityEviction() {
        val e = TypingEchoModel(minVisibleMs = 100)
        repeat(20) { i -> e.show("c" + i, i * 10L, 5000) }
        e.show("new", 1000, 5000) // يطرد الأقدم c0
        assertFalse(e.visibleIds().contains("c0"))
        assertTrue(e.visibleIds().contains("new"))
        assertFalse(e.show("", 0, 1000))
        assertFalse(e.show("x", 0, 100)) // ttl أقل من 500
        e.clear()
        assertEquals(0, e.visibleIds().size)
    }
}
