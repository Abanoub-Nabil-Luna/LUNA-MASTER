package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ScreenLockModelTest {

    @Test
    fun pinRules() {
        val s = ScreenLockModel()
        assertTrue(s.setPin("1234"))
        assertFalse(s.setPin("123"))
        assertFalse(s.setPin("123456789"))
        assertFalse(s.setPin("12a4"))
        assertTrue(s.hasPin())
    }

    @Test
    fun lockUnlock() {
        val s = ScreenLockModel()
        s.setPin("1234")
        assertEquals(ScreenLockModel.State.LOCKED, s.state)
        assertFalse(s.unlock("9999"))
        assertEquals(ScreenLockModel.State.LOCKED, s.state)
        assertTrue(s.unlock("1234"))
        assertEquals(ScreenLockModel.State.UNLOCKED, s.state)
        s.lock()
        assertEquals(ScreenLockModel.State.LOCKED, s.state)
    }

    @Test
    fun backgroundRelock() {
        val s = ScreenLockModel()
        s.setPin("1234")
        s.unlock("1234")
        assertTrue(s.setRelockDelay(10_000))
        assertFalse(s.setRelockDelay(100))
        s.onBackground(1000) // يخفي فورًا
        assertEquals(ScreenLockModel.State.LOCKED, s.state)
        // بدون إخفاء: مهلة فقط — 2000-1000=1ث < 10ث → لا إعادة قفل
        s.unlock("1234")
        s.setHideOnBackground(false)
        s.onBackground(1000)
        assertEquals(ScreenLockModel.State.UNLOCKED, s.state)
        assertFalse(s.shouldRelock(2000))
        assertTrue(s.shouldRelock(11001))
    }
}

class PrivacyShieldModelTest {

    @Test
    fun maskText() {
        val p = PrivacyShieldModel()
        assertEquals("أ*** م**", p.maskText("أحمد محمد"))
        assertEquals("*", p.maskText("أ"))
        assertEquals("", p.maskText("   "))
        assertEquals("م***", p.maskText("ملاحظة"))
    }

    @Test
    fun maskDigits() {
        val p = PrivacyShieldModel()
        assertEquals("رمز ##", p.maskDigits("رمز 25"))
        assertEquals("بلا أرقام", p.maskDigits("بلا أرقام"))
    }

    @Test
    fun attachmentPreviewRules() {
        val p = PrivacyShieldModel()
        p.mode = PrivacyShieldModel.Mode.FULL
        assertTrue(p.showAttachment("image", 100))
        p.mode = PrivacyShieldModel.Mode.PREVIEW
        assertTrue(p.showAttachment("image", 100))
        assertFalse(p.showAttachment("audio", 100))
        assertFalse(p.showAttachment("image", 0))
        p.mode = PrivacyShieldModel.Mode.HIDDEN
        assertFalse(p.showAttachment("image", 100))
    }

    @Test
    fun perContactHide() {
        val p = PrivacyShieldModel()
        p.mode = PrivacyShieldModel.Mode.PREVIEW
        assertTrue(p.addAlwaysHide("boss"))
        assertFalse(p.addAlwaysHide("boss"))
        assertFalse(p.addAlwaysHide(""))
        assertFalse(p.previewAllowed("boss"))
        assertTrue(p.previewAllowed("friend"))
        p.mode = PrivacyShieldModel.Mode.HIDDEN
        assertFalse(p.previewAllowed("friend"))
        assertTrue(p.removeAlwaysHide("boss"))
        assertFalse(p.removeAlwaysHide("boss"))
    }
}
