package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class LocalServerContractTest {

    private val c = LocalServerContract()

    @Test
    fun schemaFieldsStrict() {
        assertTrue(c.hasSchema("ping"))
        assertTrue(c.hasSchema("attachment_meta"))
        assertFalse(c.hasSchema("hack"))
        assertTrue(c.validate("ping", mapOf("ts" to "123")).isEmpty())
        assertEquals(listOf("حقل مفقود: ts"), c.validate("ping", emptyMap()))
        val errs = c.validate("ping", mapOf("ts" to "1", "extra" to "x"))
        assertTrue(errs.contains("حقل غير مسموح: extra"))
        assertEquals(listOf("نوع غير معروف: hack"), c.validate("hack", emptyMap()))
    }

    @Test
    fun typeChecks() {
        val good = mapOf("ts" to "999")
        assertTrue(c.validateTypes("ping", good).isEmpty())
        val bad = mapOf("ts" to "abc")
        assertEquals(listOf("قيمة غير رقمية: ts"), c.validateTypes("ping", bad))
        val meta = mapOf("name" to "صورة.jpg", "kind" to "image",
            "bytes" to "1024", "conv_id" to "c1")
        assertTrue(c.validateTypes("attachment_meta", meta).isEmpty())
        val badMeta = meta + ("kind" to "")
        assertTrue(c.validateTypes("attachment_meta", badMeta).isNotEmpty())
    }

    @Test
    fun describe() {
        assertTrue(c.describe("ping")?.startsWith("عقد v1 — ping") == true)
        assertNull(c.describe("nope"))
    }
}

class CompanionPingModelTest {

    @Test
    fun dueAndRecord() {
        val p = CompanionPingModel(1000)
        assertTrue(p.due(0))
        assertTrue(p.recordSuccess(0, 50))
        assertFalse(p.due(500))
        assertTrue(p.due(1000))
        assertFalse(p.recordSuccess(1000, -1)) // RTT سالب مرفوض
        assertEquals(50, p.lastRtt())
    }

    @Test
    fun healthLadder() {
        val p = CompanionPingModel(1000)
        assertEquals(CompanionPingModel.Health.HEALTHY, p.health())
        p.recordFailure(0)
        assertEquals(CompanionPingModel.Health.HEALTHY, p.health())
        p.recordFailure(1000)
        p.recordFailure(2000)
        assertEquals(CompanionPingModel.Health.DEGRADED, p.health())
        p.recordFailure(3000)
        p.recordFailure(4000)
        assertEquals(CompanionPingModel.Health.DOWN, p.health())
        assertEquals(5, p.failures())
        p.recordSuccess(5000, 30) // نجاح يصفّر
        assertEquals(CompanionPingModel.Health.HEALTHY, p.health())
    }

    @Test
    fun avgWindow() {
        val p = CompanionPingModel(1000)
        assertEquals(0, p.avgRttMs())
        repeat(12) { i -> p.recordSuccess(i * 1000L, (i + 1).toLong()) }
        // نافذة العينات محدودة داخليًا؛ نختبر أثرها عبر المتوسط بدل كشف الحالة الخاصة.
        // آخر عشر عينات: 3..12 → المجموع 75 → المتوسط 75/10 = 7
        assertEquals(7, p.avgRttMs())
    }
}
