package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentChecksumVerifierTest {

    private val v = AttachmentChecksumVerifier()

    private fun hex(seed: String) = seed.repeat(64 / seed.length) // 64 خانة هكس بسيط

    private val goodA = "a".repeat(64)
    private val goodB = "b".repeat(64)

    @Test
    fun identicalTwiceStable() {
        val r = v.verify(goodA, goodA)
        assertTrue(r.stable)
        assertEquals("aaaaaaaaaaaa", r.display)
        assertTrue(r.reason.contains("مؤكد"))
    }

    @Test
    fun differingReadsUnstable() {
        val r = v.verify(goodA, goodB)
        assertFalse(r.stable)
        assertTrue(r.reason.contains("أعد المحاولة"))
    }

    @Test
    fun invalidFirstRejected() {
        val r = v.verify("zz", goodA)
        assertFalse(r.stable)
        assertTrue(r.reason.contains("أولى"))
    }

    @Test
    fun invalidSecondRejected() {
        val r = v.verify(goodA, "short")
        assertFalse(r.stable)
        assertTrue(r.reason.contains("الثانية"))
    }

    @Test
    fun caseAndWhitespaceNormalized() {
        val upper = goodA.uppercase()
        val spaced = "  " + goodA + "  "
        assertTrue(v.verify(upper, spaced).stable)
    }

    @Test
    fun shortDisplayTwelve() {
        assertEquals(12, v.shortDisplay(goodA).length)
        assertEquals("بصمة غير صالحة", v.shortDisplay("xyz"))
    }

    @Test
    fun serverMatchWorks() {
        assertTrue(v.matchesServer(goodA, goodA))
        assertTrue(v.matchesServer(goodA.uppercase(), goodA))
        assertFalse(v.matchesServer(goodA, goodB))
        assertFalse(v.matchesServer("bad", goodA))
    }

    @Test
    fun hex64Check() {
        assertEquals(64, hex("ab12").length)
    }
}

class NotificationChannelPlannerTest {

    private val p = NotificationChannelPlanner()

    @Test
    fun fiveChannelsPlanned() {
        assertEquals(5, p.plannedChannels().size)
    }

    @Test
    fun idsStableAndUnique() {
        val ids = p.idsAreStableContract()
        assertEquals(listOf("veio_uploads", "veio_messages", "veio_alerts", "veio_digest", "veio_system"), ids)
        assertEquals(ids.size, ids.toSet().size)
    }

    @Test
    fun byIdLookup() {
        assertEquals("حالة رفع المرفقات", p.byId("veio_uploads")!!.label)
        assertNull(p.byId("nope"))
    }

    @Test
    fun priorityMapping() {
        assertEquals("veio_alerts", p.channelForPriority(2).id)
        assertEquals("veio_alerts", p.channelForPriority(3).id)
        assertEquals("veio_messages", p.channelForPriority(1).id)
        assertEquals("veio_digest", p.channelForPriority(0).id)
        assertEquals("veio_digest", p.channelForPriority(-5).id)
    }

    @Test
    fun uploadsChannelImportance() {
        assertEquals(2, p.uploadsChannel().importance)
        assertTrue(p.uploadsChannel().showsBadge)
    }

    @Test
    fun digestNoBadge() {
        val d = p.byId("veio_digest")!!
        assertFalse(d.showsBadge)
        assertEquals(0, d.importance)
    }

    @Test
    fun importanceLabelsArabic() {
        assertTrue(p.importanceLabel(3).contains("عالية"))
        assertTrue(p.importanceLabel(2).contains("فورية"))
        assertTrue(p.importanceLabel(1).contains("درج"))
        assertTrue(p.importanceLabel(0).contains("بلا إزعاج"))
    }

    @Test
    fun labelsNonEmpty() {
        assertTrue(p.plannedChannels().all { it.label.isNotBlank() })
    }
}
