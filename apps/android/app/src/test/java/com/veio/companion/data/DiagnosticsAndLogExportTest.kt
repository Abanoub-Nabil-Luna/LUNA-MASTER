package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionDiagnosticsTest {

    @Test
    fun addAndScore() {
        val d = CompanionDiagnostics()
        assertTrue(d.addCheck("perm", CompanionDiagnostics.Result.PASS, "ممنوح"))
        assertTrue(d.addCheck("space", CompanionDiagnostics.Result.WARN, "منخفضة"))
        assertTrue(d.addCheck("batt", CompanionDiagnostics.Result.FAIL, "محفوظ"))
        assertFalse(d.addCheck("perm", CompanionDiagnostics.Result.PASS, "مكرر"))
        assertFalse(d.addCheck("", CompanionDiagnostics.Result.PASS, "فارغ"))
        assertEquals(3, d.all().size)
        // 2+1+0 = 3 من أصل 6
        assertEquals(50, d.score())
        assertEquals(0, CompanionDiagnostics().score())
    }

    @Test
    fun reportAndReset() {
        val d = CompanionDiagnostics()
        d.addCheck("a", CompanionDiagnostics.Result.FAIL, "سبب أ")
        d.addCheck("b", CompanionDiagnostics.Result.PASS, "سليم")
        val rep = d.report()
        assertTrue(rep.contains("فشل: a — سبب أ"))
        assertTrue(rep.contains("درجة التشخيص: 50%"))
        d.reset()
        assertTrue(d.report().contains("لا فشل مسجل"))
    }
}

class LogExporterTest {

    @Test
    fun logAndFilter() {
        val l = LogExporter()
        assertTrue(l.log(1, LogExporter.Level.DEBUG, "sync", "بدأ"))
        assertTrue(l.log(2, LogExporter.Level.WARN, "quota", "قرب الحد"))
        assertTrue(l.log(3, LogExporter.Level.ERROR, "net", "فشل"))
        assertFalse(l.log(4, LogExporter.Level.INFO, "  ", "بلا وسم"))
        assertEquals(3, l.size())
        assertEquals(2, l.since(LogExporter.Level.WARN).size)
        assertEquals(1, l.since(LogExporter.Level.ERROR).size)
    }

    @Test
    fun renderFormat() {
        val l = LogExporter()
        l.log(10, LogExporter.Level.INFO, "app", "مرحبًا")
        val text = l.render()
        assertEquals("[10][INFO] app: مرحبًا", text)
    }

    @Test
    fun scrubSecrets() {
        val l = LogExporter()
        assertEquals("token=[REDACTED]", l.scrub("token=abc123"))
        assertEquals("حقل password=[REDACTED] آخر", l.scrub("حقل password=s3cret آخر"))
        assertEquals("api_key=[REDACTED]", l.scrub("api_key=xyz"))
        assertEquals("نص سليم", l.scrub("نص سليم"))
    }

    @Test
    fun ringBufferCap() {
        val l = LogExporter()
        for (i in 0 until 600) l.log(i.toLong(), LogExporter.Level.INFO, "t", "m" + i)
        assertEquals(500, l.size())
        assertEquals("[100][INFO] t: m100", l.render().split("\n")[0])
    }
}
