package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ServerEventStreamParserTest {

    private val p = ServerEventStreamParser()

    @Test
    fun parsesValidLines() {
        val b = p.parse(listOf(
            "{\"type\":\"upload_done\",\"ts\":100}",
            "{\"type\":\"sync\",\"ts\":200}"
        ))
        assertEquals(2, b.events.size)
        assertEquals(0, b.corruptCount)
        assertEquals("upload_done", b.events[0].type)
        assertEquals(200L, b.events[1].tsMs)
    }

    @Test
    fun corruptAndEmptyCounted() {
        val b = p.parse(listOf("", "   ", "not json", "{broken", "{\"type\":\"x\",\"ts\":1}"))
        assertEquals(2, b.emptyCount)
        assertEquals(2, b.corruptCount)
        assertEquals(1, b.events.size)
    }

    @Test
    fun missingTypeOrTsCorrupt() {
        val b = p.parse(listOf(
            "{\"ts\":1}",
            "{\"type\":\"x\":}",
            "{\"type\":\"y\",\"ts\":9}"
        ))
        assertEquals(2, b.corruptCount)
        assertEquals(1, b.events.size)
    }

    @Test
    fun filterTypeWithLimit() {
        val b = p.parse(listOf(
            "{\"type\":\"a\",\"ts\":1}",
            "{\"type\":\"a\",\"ts\":2}",
            "{\"type\":\"a\",\"ts\":3}",
            "{\"type\":\"b\",\"ts\":4}"
        ))
        val filtered = p.filterType(b, "a", limit = 2)
        assertEquals(2, filtered.size)
        assertEquals(1L, filtered[0].tsMs)
    }

    @Test
    fun newestFirst() {
        val b = p.parse(listOf(
            "{\"type\":\"a\",\"ts\":5}",
            "{\"type\":\"a\",\"ts\":50}",
            "{\"type\":\"a\",\"ts\":15}"
        ))
        assertEquals(50L, p.newestFirst(b)[0].tsMs)
    }

    @Test
    fun healthyBatch() {
        val good = p.parse(listOf(
            "{\"type\":\"a\",\"ts\":1}",
            "{\"type\":\"b\",\"ts\":2}"
        ))
        assertTrue(p.isHealthy(good))
        val mostlyCorrupt = p.parse(listOf(
            "x", "y", "z", "w", "{\"type\":\"a\",\"ts\":1}"
        ))
        assertFalse(p.isHealthy(mostlyCorrupt))
        val emptyBatch = p.parse(emptyList())
        assertFalse(p.isHealthy(emptyBatch))
    }

    @Test
    fun extractStringSimpleAndEscaped() {
        assertEquals("مرحبا", p.extractString("{\"msg\":\"مرحبا\"}", "msg"))
        assertEquals("a\"b", p.extractString("{\"msg\":\"a\\\"b\"}", "msg"))
        assertNull(p.extractString("{\"other\":\"x\"}", "msg"))
        assertNull(p.extractString("{\"msg\":123}", "msg"))
    }

    @Test
    fun extractLongNegative() {
        assertEquals(-5L, p.extractLong("{\"d\":-5}", "d"))
        assertEquals(42L, p.extractLong("{\"d\":42,\"e\":1}", "d"))
        assertNull(p.extractLong("{\"d\":\"نص\"}", "d"))
    }
}

class CompanionClockSyncTest {

    private val c = CompanionClockSync()

    @Test
    fun withinFiveMinutesOk() {
        val e = c.estimate(serverTsMs = 1_000_000, deviceNowMs = 1_000_000 + 120_000)
        assertEquals("ok", e.level)
        assertEquals(120_000L, e.skewMs)
        assertTrue(e.reason.contains("دقائق"))
    }

    @Test
    fun fiveToThirtyWarns() {
        val e = c.estimate(1_000_000, 1_000_000 + 10 * 60_000)
        assertEquals("warn", e.level)
        assertTrue(e.reason.contains("10 دقيقة"))
        assertTrue(c.signatureLikelyRejected())
    }

    @Test
    fun overThirtyCritical() {
        val e = c.estimate(1_000_000, 1_000_000 - 45 * 60_000)
        assertEquals("critical", e.level)
        assertTrue(e.reason.contains("عدّل وقت الجهاز"))
    }

    @Test
    fun negativeSkewAlsoDetected() {
        val e = c.estimate(1_000_000, 1_000_000 - 10 * 60_000)
        assertEquals("warn", e.level)
        assertEquals(-600_000L, c.lastSkew())
    }

    @Test
    fun toServerTimeCorrects() {
        c.estimate(1_000_000, 1_000_000 + 600_000)
        assertEquals(940_000L, c.toServerTime(1_000_000))
    }

    @Test
    fun signatureGateTwoMinutes() {
        c.estimate(0, 1 * 60_000)
        assertFalse(c.signatureLikelyRejected())
        c.estimate(0, 3 * 60_000)
        assertTrue(c.signatureLikelyRejected())
    }

    @Test
    fun humanizeHours() {
        val e = c.estimate(0, 90 * 60_000)
        assertTrue(e.reason.contains("ساعة"))
    }
}
