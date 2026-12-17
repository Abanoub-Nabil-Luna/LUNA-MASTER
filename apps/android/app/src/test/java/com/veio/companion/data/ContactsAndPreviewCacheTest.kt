package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionContactSyncPolicyTest {

    private val p = CompanionContactSyncPolicy()

    @Test
    fun allRequestsDenied() {
        for (r in CompanionContactSyncPolicy.Request.entries) {
            val res = p.respond(r)
            assertFalse("يجب رفض " + r, res.granted)
        }
    }

    @Test
    fun syncAllExplainsDesignDecision() {
        val res = p.respond(CompanionContactSyncPolicy.Request.SYNC_ALL)
        assertTrue(res.reason.contains("لا يرفع"))
    }

    @Test
    fun favoritesAlsoDenied() {
        val res = p.respond(CompanionContactSyncPolicy.Request.SYNC_FAVORITES)
        assertTrue(res.reason.contains("المفضلة"))
    }

    @Test
    fun lookupLocalOnly() {
        val res = p.respond(CompanionContactSyncPolicy.Request.LOOKUP_SINGLE)
        assertTrue(res.reason.contains("محلي"))
    }

    @Test
    fun statementCoversServerToo() {
        val s = p.statement()
        assertTrue(s.contains("محليًا"))
        assertTrue(s.contains("لا يرفعها"))
        assertTrue(s.contains("خادمك المحلي"))
    }

    @Test
    fun legacyBlockReturnsMarker() {
        assertEquals("legacy_contact_sync_blocked", p.blockLegacySync())
    }
}

class MediaPreviewCacheTest {

    private val c = MediaPreviewCache(maxEntries = 3)

    @Test
    fun putAndGet() {
        assertTrue(c.put("k1", 100, 80, 1000).stored)
        val e = c.get("k1", 1100)
        assertEquals(100, e!!.width)
        assertEquals(80, e.height)
    }

    @Test
    fun blankKeyRejected() {
        val r = c.put("", 10, 10, 1000)
        assertFalse(r.stored)
        assertTrue(r.reason.contains("فارغ"))
    }

    @Test
    fun badDimensionsRejected() {
        assertFalse(c.put("k", 0, 10, 1000).stored)
        assertFalse(c.put("k", 10, -1, 1000).stored)
        assertTrue(r(c))
    }

    private fun r(c: MediaPreviewCache): Boolean = c.size() == 0

    @Test
    fun expiryOnGet() {
        c.put("k", 10, 10, 1000)
        val later = 1000 + 7L * 24 * 60 * 60 * 1000 + 1
        assertNull(c.get("k", later))
        assertEquals(0, c.size())
    }

    @Test
    fun clearExpiredCounts() {
        c.put("a", 10, 10, 1000)
        c.put("b", 10, 10, 999_999_000_000)
        val later = 1_000_000_000_000
        assertEquals(1, c.clearExpired(later))
        assertEquals(1, c.size())
    }

    @Test
    fun capEvictsOldest() {
        c.put("a", 1, 1, 1000)
        c.put("b", 1, 1, 2000)
        c.put("c", 1, 1, 3000)
        c.put("d", 1, 1, 4000)
        assertEquals(3, c.size())
        assertNull(c.get("a", 4000))
        assertTrue(c.get("d", 4000) != null)
    }

    @Test
    fun metadataOnlyNeverContent() {
        // العقد: Entry يحمل أبعادًا وزمنًا فقط — بلا حقول محتوى.
        val fields = MediaPreviewCache.Entry::class.java.declaredFields.map { it.name }
        assertTrue(fields.contains("width"))
        assertTrue(fields.contains("height"))
        assertTrue(!fields.contains("bytes"))
        assertTrue(!fields.contains("data"))
    }
}
