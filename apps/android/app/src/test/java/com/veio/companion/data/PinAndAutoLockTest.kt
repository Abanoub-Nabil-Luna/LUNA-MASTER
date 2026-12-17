package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PinLockModelTest {

    @Test
    fun setAndUnlock() {
        val p = PinLockModel()
        assertTrue(p.setPin("1234", 0))
        assertTrue(p.hasPin())
        assertFalse(p.unlock("9999", 1000))
        assertTrue(p.unlock("1234", 2000))
    }

    @Test
    fun shapeValidation() {
        val p = PinLockModel()
        assertFalse(p.setPin("123", 0))      // قصير
        assertFalse(p.setPin("123456789", 0)) // طويل
        assertFalse(p.setPin("12a4", 0))      // غير أرقام
        assertFalse(p.hasPin())
    }

    @Test
    fun lockoutAfterAttempts() {
        val p = PinLockModel(maxAttempts = 3, baseLockMs = 10_000)
        p.setPin("1234", 0)
        p.unlock("0000", 100)
        p.unlock("0000", 200)
        assertFalse(p.isLocked(300))
        p.unlock("0000", 300) // الثالثة: قفل
        assertTrue(p.isLocked(500))
        assertEquals(9_800, p.lockedForMs(500))
        // حتى الصحيح يُرفض أثناء القفل
        assertFalse(p.unlock("1234", 600))
        // بعد انتهاء القفل يعمل
        assertTrue(p.unlock("1234", 10_500))
    }

    @Test
    fun clearPin() {
        val p = PinLockModel()
        p.setPin("1234", 0)
        assertTrue(p.clearPin())
        assertFalse(p.clearPin())
        assertFalse(p.unlock("1234", 0))
    }

    @Test
    fun noPinUnlocksNothing() {
        val p = PinLockModel()
        assertFalse(p.unlock("1234", 0))
    }
}

class AutoLockTimerTest {

    @Test
    fun locksAfterIdle() {
        val t = AutoLockTimer(idleMs = 60_000)
        t.onTouch(0)
        assertFalse(t.tick(30_000))
        assertTrue(t.tick(60_000))
        assertTrue(t.locked)
        assertEquals(0, t.remainingMs(70_000))
    }

    @Test
    fun touchUnlocksAndExtends() {
        val t = AutoLockTimer(idleMs = 60_000)
        t.onTouch(0)
        assertTrue(t.tick(60_000))
        t.onTouch(70_000)
        assertFalse(t.locked)
        assertEquals(50_000, t.remainingMs(80_000))
    }

    @Test
    fun forceLock() {
        val t = AutoLockTimer()
        t.forceLock()
        assertTrue(t.locked)
        assertTrue(t.tick(1))
    }

    @Test
    fun beforeFirstTouchNeverLocks() {
        val t = AutoLockTimer()
        assertFalse(t.tick(999_999))
        assertEquals(300_000, t.remainingMs(0))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badIdleThrows() {
        AutoLockTimer(idleMs = 100)
    }
}
