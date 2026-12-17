package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ContactPickerModelTest {

    private val p = ContactPickerModel()

    @Test
    fun queryRanking() {
        p.upsert("1", "أحمد", 100, 5)
        p.upsert("2", "أم أحمد", 200, 1)
        p.upsert("3", "سمير", 300, 9)
        val r = p.suggest("أحمد")
        assertEquals(listOf("1", "2"), r.map { it.id }) // بداية الاسم أولًا
    }

    @Test
    fun noQueryRanksByUse() {
        p.upsert("1", "أ", 100, 1)
        p.upsert("2", "ب", 100, 9)
        assertEquals("2", p.suggest(null)[0].id)
        assertEquals("2", p.suggest("")[0].id)
    }

    @Test
    fun mutedExcluded() {
        p.upsert("1", "أ", 100, 5, muted = true)
        p.upsert("2", "ب", 100, 1)
        assertEquals(listOf("2"), p.suggest(null).map { it.id })
        assertEquals(listOf("1"), p.mutedIds())
    }

    @Test
    fun limitApplied() {
        for (i in 1..8) p.upsert(i.toString(), "اسم" + i, 100L * i, i)
        assertEquals(5, p.suggest(null, limit = 5).size)
        assertEquals(3, p.suggest(null, limit = 3).size)
    }

    @Test
    fun invalidUpsert() {
        assertFalse(p.upsert("", "أ", 1, 1))
        assertFalse(p.upsert("1", "", 1, 1))
        assertFalse(p.upsert("1", "أ", 1, -1))
        assertEquals(0, p.size())
    }

    @Test(expected = IllegalArgumentException::class)
    fun badLimitThrows() {
        p.suggest(null, limit = 0)
    }
}

class DelegationModelTest {

    private val d = DelegationModel()

    @Test
    fun grantAndCan() {
        assertTrue(d.grant("g1", "phone", "tablet", "attachments", nowMs = 0, durationMs = 60_000))
        assertTrue(d.can("tablet", "attachments", nowMs = 30_000))
        assertFalse(d.can("tablet", "voice", nowMs = 30_000))
        assertFalse(d.can("tablet", "attachments", nowMs = 61_000))
    }

    @Test
    fun noSelfGrant() {
        assertFalse(d.grant("g", "a", "a", "sync", 0, 60_000))
    }

    @Test
    fun noChaining() {
        assertTrue(d.grant("g1", "phone", "tablet", "sync", 0, 60_000))
        // tablet مفوَّض عليه: لا يستطيع التفويض لغيره
        assertFalse(d.grant("g2", "tablet", "watch", "sync", 1000, 60_000))
    }

    @Test
    fun durationBounds() {
        assertFalse(d.grant("g", "a", "b", "sync", 0, 59_999))
        assertFalse(d.grant("g", "a", "b", "sync", 0, 86_400_001))
        assertTrue(d.grant("g", "a", "b", "sync", 0, 86_400_000))
    }

    @Test
    fun revokeAndCounts() {
        d.grant("g1", "a", "b", "sync", 0, 60_000)
        d.grant("g2", "a", "c", "sync", 0, 60_000)
        assertEquals(2, d.activeCount(10))
        assertTrue(d.revoke("g1"))
        assertFalse(d.revoke("g1"))
        assertEquals(1, d.activeCount(10))
        assertEquals(1, d.grantsFor("b").size)
        assertEquals(0, d.grantsFor("b").filter { !it.revoked }.size)
    }
}
