package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentCachePolicyTest {

    @Test
    fun putGetTouch() {
        val c = AttachmentCachePolicy(maxBytes = 1000, maxItems = 10)
        assertTrue(c.put("a", 100, 1))
        assertEquals(100L, c.get("a")?.bytes)
        c.touch("a", 5)
        assertEquals(5L, c.get("a")?.lastUsedMs)
    }

    @Test
    fun evictOldestOnBytes() {
        val c = AttachmentCachePolicy(maxBytes = 250, maxItems = 10)
        c.put("old", 100, 1)
        c.put("mid", 100, 2)
        c.put("new", 100, 3)
        val evicted = c.evict()
        assertEquals(listOf("old"), evicted)
        assertNull(c.get("old"))
        assertEquals(200L, c.totalBytes())
    }

    @Test
    fun pinnedSurvivesEvict() {
        val c = AttachmentCachePolicy(maxBytes = 250, maxItems = 10)
        c.put("old", 100, 1, pinned = true)
        c.put("mid", 100, 2)
        c.put("new", 100, 3)
        val evicted = c.evict()
        assertEquals(listOf("mid"), evicted)
        assertEquals("old", c.get("old")?.id)
    }

    @Test
    fun evictOnItemCount() {
        val c = AttachmentCachePolicy(maxBytes = 100_000, maxItems = 2)
        c.put("a", 10, 1)
        c.put("b", 10, 2)
        c.put("c", 10, 3)
        assertEquals(listOf("a"), c.evict())
        assertEquals(2, c.size())
    }

    @Test
    fun oversizedRejected() {
        val c = AttachmentCachePolicy(maxBytes = 100)
        assertFalse(c.put("big", 200, 1))
        assertFalse(c.put("bad", 0, 1))
        assertFalse(c.put("", 10, 1))
    }

    @Test
    fun remove() {
        val c = AttachmentCachePolicy()
        c.put("a", 10, 1)
        assertTrue(c.remove("a"))
        assertFalse(c.remove("a"))
    }
}

class StorageUsageMeterTest {

    @Test
    fun levels() {
        val m = StorageUsageMeter(warnPercent = 80, criticalPercent = 95)
        assertTrue(m.setQuota(1000))
        m.add("attachments", 500)
        m.add("logs", 300)
        assertEquals("ok", m.level())
        m.add("cache", 100)
        assertEquals("warn", m.level())
        m.add("cache", 150)
        assertEquals("critical", m.level())
        assertEquals(100, m.percent())
    }

    @Test
    fun noQuotaZeroPercent() {
        assertEquals("ok", StorageUsageMeter().level())
        assertEquals(0, StorageUsageMeter().percent())
    }

    @Test
    fun unknownBucketRejected() {
        val m = StorageUsageMeter()
        assertFalse(m.add("nope", 10))
        assertFalse(m.setQuota(0))
        assertFalse(m.add("logs", -5))
    }

    @Test
    fun cleanupCandidatePrefersNonAttachments() {
        val m = StorageUsageMeter()
        m.add("attachments", 900)
        m.add("logs", 50)
        m.add("cache", 10)
        assertEquals("logs", m.cleanupCandidate())
    }

    @Test
    fun snapshot() {
        val m = StorageUsageMeter()
        m.add("attachments", 10)
        m.add("logs", 20)
        assertEquals(mapOf("attachments" to 10L, "logs" to 20L, "cache" to 0L), m.snapshot())
    }
}
