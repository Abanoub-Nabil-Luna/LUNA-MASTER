package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DeviceTrustLevelsTest {

    @Test
    fun promotionToTrusted() {
        val t = DeviceTrustLevels()
        t.register("d1")
        assertEquals(DeviceTrustLevels.Level.NEW, t.levelOf("d1"))
        t.onSuccess("d1")
        assertEquals(DeviceTrustLevels.Level.REPAIRED, t.levelOf("d1"))
        t.onSuccess("d1")
        t.onSuccess("d1")
        assertEquals(DeviceTrustLevels.Level.TRUSTED, t.levelOf("d1"))
    }

    @Test
    fun blockingAfterFailures() {
        val t = DeviceTrustLevels(maxFailures = 3)
        t.register("d1")
        assertFalse(t.onFailure("d1"))
        assertFalse(t.onFailure("d1"))
        assertTrue(t.onFailure("d1"))
        assertTrue(t.isBlocked("d1"))
        assertFalse(t.canUpload("d1"))
    }

    @Test
    fun unblockBySuccess() {
        val t = DeviceTrustLevels(maxFailures = 1)
        t.register("d1")
        t.onFailure("d1")
        assertTrue(t.isBlocked("d1"))
        t.onSuccess("d1")
        assertEquals(DeviceTrustLevels.Level.REPAIRED, t.levelOf("d1"))
        assertTrue(t.canUpload("d1"))
    }

    @Test
    fun unknownDevice() {
        val t = DeviceTrustLevels()
        assertNull(t.levelOf("ghost"))
        assertFalse(t.canUpload("ghost"))
        assertFalse(t.onSuccess("ghost"))
        assertFalse(t.onFailure("ghost"))
        assertFalse(t.register(""))
    }
}

class CompanionPermissionMatrixTest {

    private val m = CompanionPermissionMatrix()

    @Test
    fun leastPrivilegeDefaults() {
        assertTrue(m.can(DeviceTrustLevels.Level.NEW, CompanionPermissionMatrix.Capability.READ_SYNC))
        assertFalse(m.can(DeviceTrustLevels.Level.NEW, CompanionPermissionMatrix.Capability.UPLOAD_ATTACHMENT))
        assertFalse(m.can(DeviceTrustLevels.Level.NEW, CompanionPermissionMatrix.Capability.DELETE_LOCAL))
    }

    @Test
    fun blockedHasNothing() {
        assertEquals(emptySet<CompanionPermissionMatrix.Capability>(), m.capabilities(DeviceTrustLevels.Level.BLOCKED))
        assertFalse(m.can(DeviceTrustLevels.Level.BLOCKED, CompanionPermissionMatrix.Capability.READ_SYNC))
    }

    @Test
    fun trustedCanDeleteNotManage() {
        assertTrue(m.can(DeviceTrustLevels.Level.TRUSTED, CompanionPermissionMatrix.Capability.DELETE_LOCAL))
        // إدارة الأجهزة لم تمنح لأي مستوى في المصفوفة الحالية
        assertFalse(m.canManage(DeviceTrustLevels.Level.TRUSTED))
    }

    @Test
    fun repairedCanUpload() {
        assertTrue(m.can(DeviceTrustLevels.Level.REPAIRED, CompanionPermissionMatrix.Capability.UPLOAD_ATTACHMENT))
        assertFalse(m.can(DeviceTrustLevels.Level.REPAIRED, CompanionPermissionMatrix.Capability.DELETE_LOCAL))
    }

    @Test
    fun summaryCounts() {
        val s = m.matrixSummary()
        assertEquals(1, s["NEW"])
        assertEquals(2, s["REPAIRED"])
        assertEquals(3, s["TRUSTED"])
        assertEquals(0, s["BLOCKED"])
    }
}
