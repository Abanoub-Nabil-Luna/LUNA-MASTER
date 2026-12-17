package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionEventBusTest {

    private class Collector : CompanionEventBus.Listener {
        val got = mutableListOf<CompanionEventBus.Event>()
        override fun onEvent(e: CompanionEventBus.Event) { got.add(e) }
    }

    @Test
    fun publishReachesAllListeners() {
        val bus = CompanionEventBus()
        val a = Collector(); val b = Collector()
        assertTrue(bus.subscribe(a)); assertTrue(bus.subscribe(b))
        bus.publish(CompanionEventBus.Type.UPLOAD_DONE, 100, "رفع ناجح")
        assertEquals(1, a.got.size); assertEquals(1, b.got.size)
        assertEquals("رفع ناجح", a.got[0].detail)
    }

    @Test
    fun unsubscribeStopsDelivery() {
        val bus = CompanionEventBus()
        val a = Collector()
        bus.subscribe(a)
        bus.unsubscribe(a)
        bus.publish(CompanionEventBus.Type.SYNC_DECIDED, 1, "x")
        assertEquals(0, a.got.size)
    }

    @Test
    fun listenerCapEnforced() {
        val bus = CompanionEventBus(maxListeners = 2)
        assertTrue(bus.subscribe(Collector()))
        assertTrue(bus.subscribe(Collector()))
        assertFalse(bus.subscribe(Collector()))
        assertEquals(2, bus.listenerCount())
    }

    @Test
    fun historyKeepsNewestAndCaps() {
        val bus = CompanionEventBus(maxHistory = 3)
        repeat(5) { bus.publish(CompanionEventBus.Type.SYNC_DECIDED, it.toLong(), "e$it") }
        val hist = bus.recentEvents()
        assertEquals(3, hist.size)
        assertEquals("e2", hist.first().detail)
        assertEquals("e4", hist.last().detail)
    }

    @Test
    fun detailTruncatedTo200() {
        val bus = CompanionEventBus()
        bus.publish(CompanionEventBus.Type.UPLOAD_FAILED, 1, "ط".repeat(500))
        assertEquals(200, bus.recentEvents()[0].detail.length)
    }

    @Test
    fun brokenListenerDoesNotBreakOthers() {
        val bus = CompanionEventBus()
        val bad = object : CompanionEventBus.Listener {
            override fun onEvent(e: CompanionEventBus.Event) { throw RuntimeException("كسر") }
        }
        val good = Collector()
        bus.subscribe(bad); bus.subscribe(good)
        bus.publish(CompanionEventBus.Type.PAIRING_DONE, 5, "تم")
        assertEquals(1, good.got.size)
    }

    @Test
    fun countByTypeAndLastOf() {
        val bus = CompanionEventBus()
        bus.publish(CompanionEventBus.Type.UPLOAD_QUEUED, 1, "a")
        bus.publish(CompanionEventBus.Type.UPLOAD_QUEUED, 2, "b")
        bus.publish(CompanionEventBus.Type.NOTIFICATION_SHOWN, 3, "c")
        assertEquals(2, bus.countByType(CompanionEventBus.Type.UPLOAD_QUEUED))
        assertEquals("b", bus.lastOf(CompanionEventBus.Type.UPLOAD_QUEUED)?.detail)
        assertNull(bus.lastOf(CompanionEventBus.Type.QUOTA_BLOCKED))
    }

    @Test
    fun clearEmptiesHistory() {
        val bus = CompanionEventBus()
        bus.publish(CompanionEventBus.Type.UPLOAD_QUEUED, 1, "a")
        bus.clear()
        assertEquals(0, bus.recentEvents().size)
    }

    @Test
    fun subscriptionDuringPublishSafe() {
        val bus = CompanionEventBus()
        val late = Collector()
        val spawner = object : CompanionEventBus.Listener {
            override fun onEvent(e: CompanionEventBus.Event) {
                if (e.detail == "first") bus.subscribe(late)
            }
        }
        bus.subscribe(spawner)
        bus.publish(CompanionEventBus.Type.SYNC_DECIDED, 1, "first")
        bus.publish(CompanionEventBus.Type.SYNC_DECIDED, 2, "second")
        // المتأخر يسمع الثاني فقط — بلا تعديل قائمة أثناء الدوران.
        assertEquals(1, late.got.size)
        assertEquals("second", late.got[0].detail)
    }
}

class ThrottledJournallerTest {

    @Test
    fun firstWriteAlwaysPasses() {
        val out = mutableListOf<String>()
        val t = ThrottledJournaller(out::add)
        assertTrue(t.log("k", "سطر", 1000))
        assertEquals(1, out.size)
    }

    @Test
    fun sameKeyWithinWindowBlocked() {
        val out = mutableListOf<String>()
        val t = ThrottledJournaller(out::add, windowMs = 10_000)
        assertTrue(t.log("k", "أول", 1000))
        assertFalse(t.log("k", "ثانٍ", 5000))
        assertEquals(1, out.size)
        assertTrue(t.log("k", "ثالث", 11_000))
        assertEquals(2, out.size)
    }

    @Test
    fun differentKeysIndependent() {
        val out = mutableListOf<String>()
        val t = ThrottledJournaller(out::add)
        assertTrue(t.log("a", "1", 1000))
        assertTrue(t.log("b", "2", 1000))
        assertEquals(2, out.size)
    }

    @Test
    fun keyEvictionOldestFirst() {
        val out = mutableListOf<String>()
        val t = ThrottledJournaller(out::add, maxKeys = 2)
        t.log("a", "1", 1000)
        t.log("b", "2", 2000)
        t.log("c", "3", 3000) // يهجر a
        assertEquals(2, t.trackedKeys())
        // a صار غير متعقب → يمر فورًا.
        assertTrue(t.log("a", "1b", 3500))
    }

    @Test
    fun zeroWindowAlwaysBlockedRightAfter() {
        val out = mutableListOf<String>()
        val t = ThrottledJournaller(out::add, windowMs = Long.MAX_VALUE)
        assertTrue(t.log("k", "واحد", 5))
        assertFalse(t.log("k", "اثنان", 6))
    }

    @Test
    fun resetClearsTracking() {
        val out = mutableListOf<String>()
        val t = ThrottledJournaller(out::add, windowMs = Long.MAX_VALUE)
        t.log("k", "واحد", 5)
        t.reset()
        assertTrue(t.log("k", "اثنان", 6))
        assertEquals(2, out.size)
    }

    @Test
    fun longLinesNotTruncatedByJournaller() {
        // القص مسؤولية المصدر (bus يقص 200) — المجمّع يمرر كما هو.
        val out = mutableListOf<String>()
        val t = ThrottledJournaller(out::add)
        val long = "س".repeat(300)
        t.log("k", long, 1)
        assertEquals(300, out[0].length)
    }
}
