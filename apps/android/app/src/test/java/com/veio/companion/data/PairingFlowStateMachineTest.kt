package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات JVM نقية لآلة حالة الاقتران — ساعة محقونة بلا شبكة.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*PairingFlowStateMachineTest*"
 */
class PairingFlowStateMachineTest {

    private fun machine(clock: MutableList<Long> = mutableListOf(0L)): PairingFlowStateMachine =
        PairingFlowStateMachine(cooldownMs = 30_000L, nowMs = { clock[0] })

    // ---------- التطبيع ----------

    @Test
    fun normalize_uppercasesAndStripsSeparators() {
        assertEquals("ABC234", PairingFlowStateMachine.normalizePairCode("abc-2 3/4"))
        assertEquals("XYZ789", PairingFlowStateMachine.normalizePairCode("xyz789"))
    }

    @Test
    fun normalize_dropsExcludedCharacters() {
        // O و0 وI و1 ليست في أبجدية الخادم فتُحذف لا تُخطئ.
        assertEquals("ABD", PairingFlowStateMachine.normalizePairCode("AOB0DI1"))
        assertEquals("23456789", PairingFlowStateMachine.normalizePairCode("23456789"))
    }

    @Test
    fun isValid_lengthAndAlphabet() {
        assertTrue(PairingFlowStateMachine.isValidCode("ABC234"))
        assertTrue(!PairingFlowStateMachine.isValidCode("ABC23"))
        assertTrue(!PairingFlowStateMachine.isValidCode("ABCD34"))
        assertTrue(!PairingFlowStateMachine.isValidCode("ABC2O4"))
    }

    // ---------- الإرسال ----------

    @Test
    fun submit_validMovesToAwaitingWithNormalizedCode() {
        val flow = machine()
        val outcome = flow.submit("abc-234")
        assertEquals(PairingState.AWAITING_RESULT, flow.state)
        assertEquals("ABC234", (outcome.effects[0] as PairingEffect.SubmitCode).normalizedCode)
        assertNull(outcome.material)
    }

    @Test
    fun submit_invalidStaysInEnterWithArabicError() {
        val flow = machine()
        val outcome = flow.submit("ab")
        assertEquals(PairingState.ENTER_CODE, flow.state)
        assertTrue(outcome.effects[0] is PairingEffect.ShowError)
    }

    @Test
    fun submit_whileAwaitingIsRejected() {
        val flow = machine()
        flow.submit("ABC234")
        assertTrue(flow.submit("XYZ789").effects[0] is PairingEffect.ShowError)
        assertEquals(PairingState.AWAITING_RESULT, flow.state)
    }

    @Test
    fun submit_whilePairedIsRejected() {
        val flow = machine()
        flow.submit("ABC234")
        flow.onSuccess("kid", "key")
        assertTrue(flow.submit("XYZ789").effects[0] is PairingEffect.ShowError)
        assertEquals(PairingState.PAIRED, flow.state)
    }

    // ---------- النجاح ----------

    @Test
    fun onSuccess_handsSigningMaterialOnce() {
        val flow = machine()
        flow.submit("ABC234")
        val outcome = flow.onSuccess("k0a1b2c3d4e5", "secret-key")
        assertEquals(PairingState.PAIRED, flow.state)
        assertNotNull(outcome.material)
        assertEquals("k0a1b2c3d4e5", outcome.material?.keyId)
    }

    @Test
    fun onSuccess_blankMaterialReturnsToEnterWithError() {
        val flow = machine()
        flow.submit("ABC234")
        val outcome = flow.onSuccess("", "  ")
        assertEquals(PairingState.ENTER_CODE, flow.state)
        assertTrue(outcome.effects.any { it is PairingEffect.ShowError })
        assertTrue(outcome.effects.any { it is PairingEffect.ResetForm })
        assertNull(outcome.material)
    }

    @Test
    fun onSuccess_outsideAwaitingIsNoop() {
        val flow = machine()
        assertNull(flow.onSuccess("kid", "key").material)
    }

    // ---------- الفشل ----------

    @Test
    fun onFailure_400returnsToEnterWithExpiredCodeMessage() {
        val flow = machine()
        flow.submit("ABC234")
        val outcome = flow.onFailure(400)
        assertEquals(PairingState.ENTER_CODE, flow.state)
        assertTrue((outcome.effects[0] as PairingEffect.ShowError).message.contains("منتهي"))
    }

    @Test
    fun onFailure_403mentionsOwnerLock() {
        val flow = machine()
        flow.submit("ABC234")
        val outcome = flow.onFailure(403)
        assertTrue((outcome.effects[0] as PairingEffect.ShowError).message.contains("مغلق"))
        assertEquals(PairingState.ENTER_CODE, flow.state)
    }

    @Test
    fun onFailure_nullIsNetworkFailure() {
        val flow = machine()
        flow.submit("ABC234")
        val outcome = flow.onFailure(null)
        assertTrue((outcome.effects[0] as PairingEffect.ShowError).message.contains("تعذر الوصول"))
    }

    @Test
    fun onFailure_429imposesCooldownBlockingResubmit() {
        val clock = mutableListOf(1000L)
        val flow = machine(clock)
        flow.submit("ABC234")
        val outcome = flow.onFailure(429)
        assertEquals(PairingState.COOLDOWN, flow.state)
        assertEquals(31_000L, flow.cooldownReadyAtMs())
        // قبل انتهاء المهلة: مرفوض
        clock[0] = 20_000L
        assertTrue(flow.submit("XYZ789").effects[0] is PairingEffect.ShowError)
        // بعد انتهائها: مقبول
        clock[0] = 31_000L
        assertEquals(PairingState.AWAITING_RESULT, flow.submit("XYZ789").effects.let { flow.state })
    }

    @Test
    fun onFailure_outsideAwaitingIsNoop() {
        val flow = machine()
        assertEquals(0, flow.onFailure(429).effects.size)
    }

    // ---------- الإلغاء ----------

    @Test
    fun cancel_whileAwaitingResetsForm() {
        val flow = machine()
        flow.submit("ABC234")
        val outcome = flow.cancel()
        assertEquals(PairingState.ENTER_CODE, flow.state)
        assertEquals(PairingEffect.ResetForm, outcome.effects[0])
    }

    @Test
    fun cancel_outsideAwaitingIsNoop() {
        val flow = machine()
        assertEquals(0, flow.cancel().effects.size)
    }

    // ---------- التهيئة ----------

    @Test
    fun rejectsNegativeCooldown() {
        try {
            PairingFlowStateMachine(cooldownMs = -1L)
            org.junit.Assert.fail("كان يجب رفض مدة الهدوء السالبة")
        } catch (expected: IllegalArgumentException) {
            assertTrue(expected.message!!.isNotBlank())
        }
    }
}
