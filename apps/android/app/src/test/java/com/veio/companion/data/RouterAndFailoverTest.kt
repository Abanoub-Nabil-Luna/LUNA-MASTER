package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EndpointLatencyRouterTest {

    private val r = EndpointLatencyRouter()

    @Test
    fun goodQualityFullDose() {
        val d = r.route(EndpointLatencyRouter.Quality.GOOD, 10)
        assertEquals(EndpointLatencyRouter.Dose.FULL, d.dose)
        assertEquals(8, d.maxItemsPerRequest)
    }

    @Test
    fun fairSmallDose() {
        val d = r.route(EndpointLatencyRouter.Quality.FAIR, 10)
        assertEquals(EndpointLatencyRouter.Dose.SMALL, d.dose)
        assertEquals(2, d.maxItemsPerRequest)
    }

    @Test
    fun poorPulseOnly() {
        val d = r.route(EndpointLatencyRouter.Quality.POOR, 10)
        assertEquals(EndpointLatencyRouter.Dose.PULSE_ONLY, d.dose)
        assertEquals(0, d.maxItemsPerRequest)
    }

    @Test
    fun unknownWithQueueProbe() {
        val d = r.route(EndpointLatencyRouter.Quality.UNKNOWN, 3)
        assertEquals(EndpointLatencyRouter.Dose.SMALL, d.dose)
        assertEquals(1, d.maxItemsPerRequest)
        assertTrue(d.reason.contains("تجريبية"))
    }

    @Test
    fun unknownWithoutQueuePulse() {
        val d = r.route(EndpointLatencyRouter.Quality.UNKNOWN, 0)
        assertEquals(EndpointLatencyRouter.Dose.PULSE_ONLY, d.dose)
    }

    @Test
    fun qualityFromAvgThresholds() {
        assertNull(r.qualityFromAvg(null))
        assertEquals(EndpointLatencyRouter.Quality.GOOD, r.qualityFromAvg(100))
        assertEquals(EndpointLatencyRouter.Quality.FAIR, r.qualityFromAvg(300))
        assertEquals(EndpointLatencyRouter.Quality.POOR, r.qualityFromAvg(1000))
    }

    @Test
    fun deferOnlyForPoorSmallQueue() {
        assertTrue(r.shouldDefer(EndpointLatencyRouter.Quality.POOR, 2))
        assertFalse(r.shouldDefer(EndpointLatencyRouter.Quality.POOR, 10))
        assertFalse(r.shouldDefer(EndpointLatencyRouter.Quality.GOOD, 2))
    }
}

class ServerFailoverPlannerTest {

    private fun planner() = ServerFailoverPlanner().apply {
        add(ServerFailoverPlanner.Endpoint("primary", "127.0.0.1:8765", isPrimary = true))
        add(ServerFailoverPlanner.Endpoint("alt", "192.168.1.50:8765", isPrimary = false))
    }

    @Test
    fun addAndActivateFirst() {
        val p = planner()
        assertEquals("primary", p.active()!!.name)
        assertEquals(2, p.all().size)
    }

    @Test
    fun addValidation() {
        val p = ServerFailoverPlanner()
        assertFalse(p.add(ServerFailoverPlanner.Endpoint("", "x", false)))
        assertFalse(p.add(ServerFailoverPlanner.Endpoint("a", "", false)))
        assertTrue(p.add(ServerFailoverPlanner.Endpoint("a", "x", true)))
        assertFalse(p.add(ServerFailoverPlanner.Endpoint("b", "y", true))) // أساس ثانٍ مرفوض
        assertFalse(p.add(ServerFailoverPlanner.Endpoint("a", "z", false))) // اسم مكرر
    }

    @Test
    fun switchAfterThreeFailures() {
        val p = planner()
        var out = p.onFailure()
        assertFalse(out.switched)
        out = p.onFailure()
        assertFalse(out.switched)
        out = p.onFailure()
        assertTrue(out.switched)
        assertEquals("alt", out.activeName)
        assertEquals("alt", p.active()!!.name)
    }

    @Test
    fun autoReturnOnPrimaryRecovery() {
        val p = planner()
        repeat(3) { p.onFailure() }
        assertEquals("alt", p.active()!!.name)
        val out = p.onSuccess()
        assertTrue(out.switched)
        assertEquals("primary", p.active()!!.name)
        assertTrue(out.reason.contains("عودة"))
    }

    @Test
    fun successResetsCounter() {
        val p = planner()
        p.onFailure(); p.onFailure()
        p.onSuccess()
        assertEquals(0, p.failuresSoFar())
    }

    @Test
    fun cycleWhenBothFail() {
        val p = planner()
        repeat(3) { p.onFailure() } // إلى alt
        repeat(3) { p.onFailure() } // إلى primary
        assertEquals("primary", p.active()!!.name)
    }

    @Test
    fun singleEndpointNeverSwitches() {
        val p = ServerFailoverPlanner()
        p.add(ServerFailoverPlanner.Endpoint("only", "x", true))
        val out = p.onFailure()
        assertFalse(out.switched)
        assertEquals("only", out.activeName)
    }
}
