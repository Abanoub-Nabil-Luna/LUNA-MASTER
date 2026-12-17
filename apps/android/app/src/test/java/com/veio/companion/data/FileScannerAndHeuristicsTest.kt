package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionFileScannerTest {

    private val s = CompanionFileScanner()

    @Test
    fun acceptsPlainImage() {
        val v = s.scan("photo.jpg", 100_000, isHidden = false, isSymlink = false)
        assertTrue(v is CompanionFileScanner.Verdict.Accept)
    }

    @Test
    fun rejectsHidden() {
        val v = s.scan(".secret.png", 100, false, false)
        assertTrue(v is CompanionFileScanner.Verdict.Reject)
        assertEquals("ملف مخفي", (v as CompanionFileScanner.Verdict.Reject).reason)
    }

    @Test
    fun rejectsSymlink() {
        val v = s.scan("link.png", 100, false, true)
        assertTrue(v is CompanionFileScanner.Verdict.Reject)
    }

    @Test
    fun rejectsTooLarge() {
        val v = s.scan("big.pdf", 21L * 1024 * 1024, false, false)
        assertTrue(v is CompanionFileScanner.Verdict.Reject)
    }

    @Test
    fun rejectsExecutableExtension() {
        val v = s.scan("setup.exe", 1_000, false, false)
        assertTrue(v is CompanionFileScanner.Verdict.Reject)
    }

    @Test
    fun rejectsNoExtension() {
        val v = s.scan("README", 10, false, false)
        assertTrue(v is CompanionFileScanner.Verdict.Reject)
    }

    @Test
    fun rejectsPathSeparators() {
        assertTrue(s.scan("a/b.png", 10, false, false) is CompanionFileScanner.Verdict.Reject)
        assertTrue(s.scan("..\\evil.png", 10, false, false) is CompanionFileScanner.Verdict.Reject)
    }

    @Test
    fun allowedListSorted() {
        assertEquals(listOf("csv", "gif", "jpg"), s.allowedList().take(3))
    }
}

class MalwareHeuristicsModelTest {

    private val h = MalwareHeuristicsModel()

    @Test
    fun cleanFileNoRisk() {
        val f = h.assess("report.pdf", 500_000)
        assertEquals(0, f.risk)
        assertTrue(f.reasons.isEmpty())
        assertEquals("لا مؤشرات", h.verdictFor(0))
    }

    @Test
    fun executableHighRisk() {
        val f = h.assess("agent.exe", 999_999)
        assertTrue(f.risk >= 60)
        assertEquals("ارفعع عالٍ: مرفوض", h.verdictFor(f.risk))
    }

    @Test
    fun doubleExtensionDetected() {
        val f = h.assess("invoice.pdf.exe", 999_999)
        assertTrue(f.risk >= 60)
        assertTrue(f.reasons.any { it.contains("امتداد مزدوج") })
    }

    @Test
    fun suspiciousNameMidRisk() {
        val f = h.assess("keygen-tool.txt", 500)
        assertTrue(f.risk in 1..59)
    }

    @Test
    fun riskCapped() {
        val f = h.assess("payload-loader-agent-crack.exe", 5)
        assertEquals(100, f.risk)
    }
}
