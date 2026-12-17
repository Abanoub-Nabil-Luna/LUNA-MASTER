package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PushPayloadValidatorTest {

    private val v = PushPayloadValidator()

    private fun ok(at: Long = 1000) = PushPayloadValidator.Payload("whatsapp", "رسالة", "مرحبا", at)

    @Test
    fun validPayloadCleaned() {
        val r = v.validate(ok(), nowMs = 2000)
        assertTrue(r.valid)
        assertEquals("مرحبا", r.cleaned!!.body)
    }

    @Test
    fun unknownSourceRejected() {
        val r = v.validate(ok().copy(source = "spyapp"), nowMs = 2000)
        assertFalse(r.valid)
        assertTrue(r.reason.contains("مغلقة"))
        assertNull(r.cleaned)
    }

    @Test
    fun blankSourceRejected() {
        assertFalse(v.validate(ok().copy(source = ""), 2000).valid)
    }

    @Test
    fun bothEmptyRejected() {
        val r = v.validate(ok().copy(title = "", body = ""), 2000)
        assertFalse(r.valid)
        assertTrue(r.reason.contains("فارغان"))
    }

    @Test
    fun overlongTitleRejected() {
        val r = v.validate(ok().copy(title = "ط".repeat(200)), 2000)
        assertFalse(r.valid)
    }

    @Test
    fun overlongBodyRejected() {
        val r = v.validate(ok().copy(body = "ب".repeat(1000)), 2000)
        assertFalse(r.valid)
    }

    @Test
    fun futureBeyondSkewRejected() {
        assertFalse(v.validate(ok(at = 2000 + 61_000), nowMs = 2000).valid)
    }

    @Test
    fun futureWithinSkewAccepted() {
        assertTrue(v.validate(ok(at = 2000 + 30_000), nowMs = 2000).valid)
    }

    @Test
    fun tooOldRejected() {
        val now = 100L * 60 * 60 * 1000
        assertFalse(v.validate(ok(at = now - 25L * 60 * 60 * 1000), nowMs = now).valid)
    }

    @Test
    fun titleCappedBodyFlattened() {
        val r = v.validate(ok().copy(title = "ع".repeat(100), body = "س1\nس2"), nowMs = 2000)
        assertTrue(r.valid)
        assertEquals(60, r.cleaned!!.title.length)
        assertFalse(r.cleaned.body.contains('\n'))
    }

    @Test
    fun batchFilterCounts() {
        val now = 10_000L
        val batch = listOf(ok(at = now), ok().copy(source = "x"), ok(at = now))
        val (kept, rejected) = v.filterBatch(batch, now)
        assertEquals(2, kept.size)
        assertEquals(1, rejected)
    }
}

class CompanionHandshakeStateTest {

    @Test
    fun fullHappyPath() {
        val h = CompanionHandshakeState()
        assertEquals(CompanionHandshakeState.State.IDLE, h.current())
        h.helloSent(0)
        h.challengeReceived(100)
        h.verified(200)
        assertTrue(h.readyForRequests())
        assertEquals(CompanionHandshakeState.State.VERIFIED, h.current())
    }

    @Test
    fun challengeWithoutHelloRejected() {
        val h = CompanionHandshakeState()
        val s = h.challengeReceived(0)
        assertNull(s.to)
        assertTrue(s.reason.contains("بلا hello"))
        assertEquals(CompanionHandshakeState.State.IDLE, h.current())
    }

    @Test
    fun verifyWithoutChallengeRejected() {
        val h = CompanionHandshakeState()
        h.helloSent(0)
        val s = h.verified(10)
        assertNull(s.to)
        assertTrue(s.reason.contains("بلا تحدي"))
    }

    @Test
    fun helloTimeout() {
        val h = CompanionHandshakeState(timeoutMs = 1000)
        h.helloSent(0)
        val s = h.challengeReceived(1500)
        assertEquals(CompanionHandshakeState.State.TIMED_OUT, s.to)
        assertFalse(h.readyForRequests())
    }

    @Test
    fun challengeTimeout() {
        val h = CompanionHandshakeState(timeoutMs = 1000)
        h.helloSent(0)
        h.challengeReceived(500)
        val s = h.verified(2000)
        assertEquals(CompanionHandshakeState.State.TIMED_OUT, s.to)
    }

    @Test
    fun withinTimeoutSucceeds() {
        val h = CompanionHandshakeState(timeoutMs = 1000)
        h.helloSent(0)
        h.challengeReceived(999)
        h.verified(1999)
        assertTrue(h.readyForRequests())
    }

    @Test
    fun failFromAnyState() {
        val h = CompanionHandshakeState()
        h.helloSent(0)
        val s = h.fail("خطأ شبكة")
        assertEquals(CompanionHandshakeState.State.FAILED, s.to)
        assertEquals("خطأ شبكة", s.reason)
    }

    @Test
    fun failReasonTruncated() {
        val h = CompanionHandshakeState()
        val s = h.fail("س".repeat(300))
        assertEquals(100, s.reason.length)
    }

    @Test
    fun doubleHelloRejected() {
        val h = CompanionHandshakeState()
        h.helloSent(0)
        val s = h.helloSent(10)
        assertNull(s.to)
    }

    @Test
    fun resetToIdle() {
        val h = CompanionHandshakeState()
        h.helloSent(0)
        h.fail("x")
        h.reset()
        assertEquals(CompanionHandshakeState.State.IDLE, h.current())
        assertFalse(h.readyForRequests())
    }
}
