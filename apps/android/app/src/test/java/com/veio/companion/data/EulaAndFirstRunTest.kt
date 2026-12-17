package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CompanionEulaModelTest {

    @Test
    fun freshNeedsConsent() {
        val e = CompanionEulaModel()
        assertTrue(e.needsConsent(1000))
        assertEquals(0, e.versionAccepted())
    }

    @Test
    fun acceptThenNoConsent() {
        val e = CompanionEulaModel()
        assertTrue(e.accept(2, 1000))
        assertFalse(e.needsConsent(2000))
        assertEquals(2, e.versionAccepted())
    }

    @Test
    fun oldVersionRejected() {
        val e = CompanionEulaModel()
        assertFalse(e.accept(1, 1000))
        assertNull(e.lastAcceptance)
    }

    @Test
    fun futureVersionRejected() {
        val e = CompanionEulaModel()
        assertFalse(e.accept(3, 1000))
    }

    @Test
    fun revokeRestoresConsent() {
        val e = CompanionEulaModel()
        e.accept(2, 1000)
        e.revoke()
        assertTrue(e.needsConsent(2000))
    }

    @Test
    fun summaryTexts() {
        val e = CompanionEulaModel()
        assertTrue(e.summary().contains("غير مقبولة"))
        e.accept(2, 42)
        assertTrue(e.summary().contains("مقبولة"))
    }
}

class FirstRunExplainerTest {

    @Test
    fun startsWithPendingRequired() {
        val f = FirstRunExplainer()
        assertEquals(3, f.pendingRequired().size)
        assertFalse(f.canFinish())
        assertEquals(0, f.progressPercent())
    }

    @Test
    fun optionalDoesNotFinish() {
        val f = FirstRunExplainer()
        f.complete("pair")
        f.complete("notifications")
        assertFalse(f.canFinish())
        assertEquals(0, f.progressPercent())
    }

    @Test
    fun requiredCompleteFinishes() {
        val f = FirstRunExplainer()
        f.complete("eula"); f.complete("permissions"); f.complete("server")
        assertTrue(f.canFinish())
        assertEquals(100, f.progressPercent())
        assertNull(f.nextStep())
    }

    @Test
    fun progressFractional() {
        val f = FirstRunExplainer()
        f.complete("eula")
        assertEquals(33, f.progressPercent())
    }

    @Test
    fun unknownIdFails() {
        assertFalse(FirstRunExplainer().complete("ghost"))
    }

    @Test
    fun optionalFlags() {
        val f = FirstRunExplainer()
        assertTrue(f.isOptional("pair"))
        assertFalse(f.isOptional("eula"))
    }

    @Test
    fun nextStepIsFirstUndone() {
        val f = FirstRunExplainer()
        assertEquals("eula", f.nextStep()!!.id)
        f.complete("eula")
        assertEquals("permissions", f.nextStep()!!.id)
    }
}
