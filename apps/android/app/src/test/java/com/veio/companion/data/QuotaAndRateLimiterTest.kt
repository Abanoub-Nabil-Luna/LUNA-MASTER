package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class QuotaBudgetModelTest {

    @Test
    fun consumePartial() {
        val q = QuotaBudgetModel(1000)
        assertEquals(600, q.consume(600))
        assertEquals(400, q.remaining)
        assertEquals(400, q.consume(600)) // جزئي حتى الحد
        assertTrue(q.isExhausted())
        assertEquals(0, q.consume(100))
    }

    @Test
    fun warnThreshold() {
        val q = QuotaBudgetModel(1000)
        assertTrue(q.setWarnThreshold(50))
        assertFalse(q.setWarnThreshold(5))
        assertFalse(q.shouldWarn())
        q.consume(500)
        assertTrue(q.shouldWarn())
        q.resetDaily()
        assertEquals(0, q.percentUsed())
        assertFalse(q.shouldWarn())
    }

    @Test
    fun percentBounds() {
        val q = QuotaBudgetModel(100)
        q.consume(250) // أكثر من الحد — يُمنح حتى الحد فقط
        assertEquals(100, q.percentUsed())
        assertEquals(100, q.used)
    }
}

class RateLimiterModelTest {

    @Test
    fun slidingWindow() {
        val r = RateLimiterModel(3, 1000)
        assertTrue(r.allow("k", 0))
        assertTrue(r.allow("k", 100))
        assertTrue(r.allow("k", 200))
        assertFalse(r.allow("k", 300)) // 3 في النافذة
        assertEquals(0, r.available("k", 300))
        assertEquals(700, r.retryAfterMs("k", 300))
        assertTrue(r.allow("k", 1001)) // انزلقت النافذة
        assertEquals(1, r.available("k", 1001))
    }

    @Test
    fun perKeyIsolation() {
        val r = RateLimiterModel(2, 1000)
        assertTrue(r.allow("a", 0))
        assertTrue(r.allow("a", 1))
        assertFalse(r.allow("a", 2))
        assertTrue(r.allow("b", 2)) // مفتاح مستقل
        assertFalse(r.allow("", 3))
        assertEquals(2, r.trackedKeys())
        r.resetKey("a")
        assertEquals(1, r.trackedKeys())
        assertTrue(r.allow("a", 5))
    }

    @Test
    fun boundsEnforced() {
        try {
            RateLimiterModel(0, 1000)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
        try {
            RateLimiterModel(5, 50)
            org.junit.Assert.fail("كان يجب أن يرمي")
        } catch (e: IllegalArgumentException) { /* متوقع */ }
    }
}
