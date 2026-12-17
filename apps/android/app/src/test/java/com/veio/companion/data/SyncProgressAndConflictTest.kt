package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SyncProgressModelTest {

    @Test
    fun advanceNoRewind() {
        val p = SyncProgressModel(5)
        assertTrue(p.advance(100))
        assertTrue(p.advance(200))
        assertEquals(2, p.position())
        assertEquals(40, p.percent())
        assertFalse(p.resumeFrom(1))   // تراجع مرفوض
        assertTrue(p.resumeFrom(4))    // أمامي مقبول
        assertEquals(4, p.position())
        assertFalse(p.resumeFrom(9))   // خارج النطاق
        assertTrue(p.advance(300))
        assertTrue(p.advance(400))
        assertFalse(p.advance(500))    // اكتمل
        assertTrue(p.isComplete())
        assertEquals(100, p.percent())
    }

    @Test
    fun avgAndEta() {
        val p = SyncProgressModel(10)
        assertEquals(-1, p.etaMs(0)) // لم يبدأ
        p.advance(1000)
        p.advance(2000)
        p.advance(3000)
        assertEquals(1000, p.avgItemMs())
        assertEquals(7000, p.etaMs(3000))
    }
}

class ConflictResolverModelTest {

    private val r = ConflictResolverModel()

    @Test
    fun identicalAndDeletes() {
        val a = ConflictResolverModel.Side("1", 100, false, "h1")
        assertEquals(ConflictResolverModel.Verdict.KEEP_LOCAL,
            r.resolve(a, a.copy()))
        assertEquals(ConflictResolverModel.Verdict.KEEP_LOCAL,
            r.resolve(a.copy(deleted = true), a.copy(deleted = true)))
    }

    @Test
    fun deleteWins() {
        val live = ConflictResolverModel.Side("1", 200, false, "h1")
        val del = ConflictResolverModel.Side("1", 100, true, "h2")
        assertEquals(ConflictResolverModel.Verdict.KEEP_LOCAL, r.resolve(del, live))
        assertEquals(ConflictResolverModel.Verdict.KEEP_REMOTE, r.resolve(live, del))
    }

    @Test
    fun lastWriteAndTie() {
        val newer = ConflictResolverModel.Side("1", 300, false, "hA")
        val older = ConflictResolverModel.Side("1", 200, false, "hB")
        assertEquals(ConflictResolverModel.Verdict.KEEP_LOCAL, r.resolve(newer, older))
        assertEquals(ConflictResolverModel.Verdict.KEEP_REMOTE, r.resolve(older, newer))
        val tie1 = ConflictResolverModel.Side("1", 300, false, "hA")
        val tie2 = ConflictResolverModel.Side("1", 300, false, "hB")
        assertEquals(ConflictResolverModel.Verdict.NEEDS_REVIEW, r.resolve(tie1, tie2))
        assertEquals("تعادل زمني: يحتاج مراجعة", r.explain(ConflictResolverModel.Verdict.NEEDS_REVIEW))
    }
}
