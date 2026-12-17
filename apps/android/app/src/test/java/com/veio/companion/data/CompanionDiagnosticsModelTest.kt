package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionDiagnosticsModelTest {

    private val model = CompanionDiagnosticsModel()

    private fun healthy() = CompanionDiagnosticsModel.Snapshot(
        serverReachable = true, circuitState = "CLOSED",
        queuedUploads = 0, failedUploads = 0, retryTokens = 10,
        batteryPercent = 80, chargerPlugged = false,
        bytesSentToday = 1_500_000L, oldestQueueAgeMs = 0L
    )

    @Test
    fun healthySnapshotRendersAllOk() {
        val lines = model.render(healthy(), nowMs = 1000L)
        assertTrue(lines.isNotEmpty())
        assertTrue(lines.none { it.severity == "bad" })
        assertTrue(lines.none { it.severity == "warn" })
    }

    @Test
    fun unreachableServerIsBad() {
        val s = healthy().copy(serverReachable = false)
        val lines = model.render(s, 1000L)
        assertTrue(lines.first().severity == "bad")
        assertTrue(lines.first().text.contains("غير متاح"))
    }

    @Test
    fun failedUploadsReportedAsBad() {
        val s = healthy().copy(failedUploads = 3, queuedUploads = 7)
        val lines = model.render(s, 1000L)
        val queueLine = lines.first { it.text.contains("فاشلة") }
        assertTrue(queueLine.severity == "bad")
        assertTrue(queueLine.text.contains("3"))
    }

    @Test
    fun oldQueueItemWarns() {
        val s = healthy().copy(queuedUploads = 2, oldestQueueAgeMs = 45L * 60 * 1000)
        val lines = model.render(s, 1000L)
        assertTrue(lines.any { it.severity == "warn" && it.text.contains("30 دقيقة") })
    }

    @Test
    fun freshQueueDoesNotWarn() {
        val s = healthy().copy(queuedUploads = 2, oldestQueueAgeMs = 5L * 60 * 1000)
        val lines = model.render(s, 1000L)
        assertTrue(lines.none { it.text.contains("30 دقيقة") })
    }

    @Test
    fun budgetExhaustedWarns() {
        val s = healthy().copy(retryTokens = 0)
        val lines = model.render(s, 1000L)
        assertTrue(lines.any { it.severity == "warn" && it.text.contains("مستنفدة") })
    }

    @Test
    fun criticalBatteryBlocks() {
        val s = healthy().copy(batteryPercent = 8)
        val lines = model.render(s, 1000L)
        assertTrue(lines.any { it.severity == "bad" && it.text.contains("حرجة") })
    }

    @Test
    fun chargerOverridesBatterySeverity() {
        val s = healthy().copy(batteryPercent = 8, chargerPlugged = true)
        val lines = model.render(s, 1000L)
        assertTrue(lines.any { it.severity == "ok" && it.text.contains("الشاحن") })
        assertTrue(lines.none { it.text.contains("حرجة") })
    }

    @Test
    fun highDataUsageWarns() {
        val s = healthy().copy(bytesSentToday = 300L * 1024 * 1024)
        val lines = model.render(s, 1000L)
        assertTrue(lines.any { it.severity == "warn" && it.text.contains("كبيرة") })
    }

    @Test
    fun journalLineIsSingleLineAndInformative() {
        val s = healthy().copy(queuedUploads = 4, failedUploads = 1, batteryPercent = 20)
        val line = model.toJournalLine(s, 1000L)
        assertTrue(line.lines().size == 1)
        assertTrue(line.contains("queue=4"))
        assertTrue(line.contains("failed=1"))
        assertTrue(line.contains("battery=20"))
        assertTrue(line.startsWith("diag=bad"))
    }

    @Test
    fun journalLineSeverityReflectsWorst() {
        assertEquals("diag=ok", model.toJournalLine(healthy(), 1000L).substringBefore(";"))
        val w = healthy().copy(retryTokens = 2)
        assertEquals("diag=warn", model.toJournalLine(w, 1000L).substringBefore(";"))
    }
}
