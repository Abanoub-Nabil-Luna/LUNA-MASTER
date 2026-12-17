package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionRestoreValidatorTest {

    private val v = CompanionRestoreValidator()

    @Test
    fun validBackup() {
        val items = listOf("a", "b", "c")
        val b = CompanionRestoreValidator.Backup(1, 1000, items, v.computeChecksum(items))
        assertTrue(v.validate(b) is CompanionRestoreValidator.Result.Valid)
    }

    @Test
    fun badChecksumRejected() {
        val b = CompanionRestoreValidator.Backup(1, 1000, listOf("a"), "deadbeef")
        val r = v.validate(b)
        assertTrue(r is CompanionRestoreValidator.Result.Invalid)
        assertTrue((r as CompanionRestoreValidator.Result.Invalid).reason.contains("بصمة"))
    }

    @Test
    fun badVersionRejected() {
        val items = emptyList<String>()
        val b = CompanionRestoreValidator.Backup(99, 1000, items, v.computeChecksum(items))
        val r = v.validate(b)
        assertTrue((r as CompanionRestoreValidator.Result.Invalid).reason.contains("إصدار"))
    }

    @Test
    fun badTimeRejected() {
        val items = emptyList<String>()
        val b = CompanionRestoreValidator.Backup(1, 0, items, v.computeChecksum(items))
        assertTrue(v.validate(b) is CompanionRestoreValidator.Result.Invalid)
    }

    @Test
    fun deterministicChecksum() {
        assertEquals(v.computeChecksum(listOf("x", "y")), v.computeChecksum(listOf("x", "y")))
        assertTrue(v.computeChecksum(listOf("x")) != v.computeChecksum(listOf("y")))
    }
}

class CompanionTransferCodecTest {

    private val c = CompanionTransferCodec()

    @Test
    fun roundTripPlain() {
        val lines = listOf("سطر أول", "سطر ثانٍ", "third")
        val exported = c.export(lines)
        assertEquals(lines, c.import(exported).lines)
    }

    @Test
    fun roundTripSpecialChars() {
        val lines = listOf("مع|فاصل", "مع\nسطر جديد", "مع\\مائل")
        val exported = c.export(lines)
        assertEquals(lines, c.import(exported).lines)
    }

    @Test
    fun blankLinesSkipped() {
        val r = c.import("سطر\n\n  \nآخر")
        assertEquals(listOf("سطر", "  ", "آخر"), r.lines)
        assertEquals(1, r.skipped)
    }

    @Test
    fun emptyImport() {
        assertEquals(0, c.import("").lines.size)
    }

    @Test(expected = IllegalArgumentException::class)
    fun exportCapEnforced() {
        c.export(List(10_001) { "س$it" })
    }
}
