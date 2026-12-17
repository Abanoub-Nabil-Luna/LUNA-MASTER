package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ChatComposerModelTest {

    private fun img(bytes: Long = 1000) =
        ChatComposerModel.PickedAttachment("صورة.jpg", "image/jpeg", bytes)

    private fun pdf(bytes: Long = 1000) =
        ChatComposerModel.PickedAttachment("ملف.pdf", "application/pdf", bytes)

    @Test
    fun emptyDraftCannotSend() {
        val c = ChatComposerModel()
        assertEquals(ChatComposerModel.State.DRAFT, c.currentState())
        assertTrue(!c.canSend())
    }

    @Test
    fun textOnlyBecomesReady() {
        val c = ChatComposerModel()
        c.setText("مرحبا")
        assertEquals(ChatComposerModel.State.READY, c.currentState())
        assertTrue(c.canSend())
    }

    @Test
    fun textHardCappedAt4000() {
        val c = ChatComposerModel()
        c.setText("ا".repeat(5000))
        assertEquals(4000, c.currentText().length)
    }

    @Test
    fun attachmentTypeWhitelist() {
        val c = ChatComposerModel()
        val d = c.decideAttachment(
            ChatComposerModel.PickedAttachment("برنامج.apk", "application/vnd.android.package-archive", 100)
        )
        assertTrue(!d.accepted)
        assertTrue(d.reason.contains("غير مدعوم"))
    }

    @Test
    fun oversizedImageRejectedWithArabicReason() {
        val c = ChatComposerModel()
        val d = c.decideAttachment(img(bytes = 4L * 1024 * 1024))
        assertTrue(!d.accepted)
        assertTrue(d.reason.contains("أكبر من الحد"))
        assertTrue(d.reason.contains("ميجابايت"))
    }

    @Test
    fun oversizedPdfUsesFileLimit() {
        val c = ChatComposerModel()
        val ok = c.decideAttachment(pdf(bytes = 6L * 1024 * 1024))
        assertTrue(ok.accepted)
        val bad = c.decideAttachment(pdf(bytes = 8L * 1024 * 1024))
        assertTrue(!bad.accepted)
    }

    @Test
    fun emptyFileRejected() {
        val c = ChatComposerModel()
        val d = c.decideAttachment(img(bytes = 0))
        assertTrue(!d.accepted)
        assertTrue(d.reason.contains("فارغ"))
    }

    @Test
    fun maxFourAttachmentsEnforced() {
        val c = ChatComposerModel()
        repeat(4) { assertNull(c.addAttachment(img())) }
        val d = c.addAttachment(img())
        assertEquals("الحد الأقصى 4 مرفقات في الرسالة الواحدة", d)
    }

    @Test
    fun removeThenAddWorks() {
        val c = ChatComposerModel()
        repeat(4) { c.addAttachment(img()) }
        c.removeAttachment("صورة.jpg")
        assertNull(c.addAttachment(img()))
        assertEquals(4, c.currentAttachments().size)
    }

    @Test
    fun sendingLocksStateAndResetClears() {
        val c = ChatComposerModel()
        c.setText("رسالة")
        assertTrue(c.markSending())
        assertEquals(ChatComposerModel.State.SENDING, c.currentState())
        assertTrue(!c.markSending()) // بلا إرسال مزدوج
        c.markSentOrFailed()
        assertEquals(ChatComposerModel.State.DRAFT, c.currentState())
        assertEquals("", c.currentText())
    }

    @Test
    fun previewFormatsNicely() {
        val c = ChatComposerModel()
        c.setText("نص المعاينة هنا")
        c.addAttachment(img())
        c.addAttachment(pdf())
        assertTrue(c.preview().contains("2 مرفقات"))
        assertTrue(c.preview().contains("•"))
    }

    @Test
    fun previewFlattensNewlines() {
        val c = ChatComposerModel()
        c.setText("سطر1\nسطر2")
        assertTrue(!c.preview().contains('\n'))
    }
}

class CompanionOnboardingModelTest {

    private val m = CompanionOnboardingModel()

    private fun granted() = CompanionOnboardingModel.Inputs(
        notificationPermissionGranted = true,
        pairingCodeValid = true,
        serverReachable = true,
        attachmentsScopeGranted = true,
        notificationsScopeGranted = true,
        wantsAttachments = true,
        wantsNotifications = true
    )

    @Test
    fun allGrantedReachesDone() {
        val steps = m.steps(granted())
        assertTrue(steps.all { it.completed })
        assertEquals(CompanionOnboardingModel.Step.DONE, m.currentStep(granted()))
    }

    @Test
    fun missingPermissionBlocksAtFirstStep() {
        val i = granted().copy(notificationPermissionGranted = false)
        assertEquals(CompanionOnboardingModel.Step.PERMISSIONS, m.currentStep(i))
        val s = m.steps(i).first()
        assertTrue(s.blockedReason!!.contains("إذن الإشعارات"))
    }

    @Test
    fun pairingBlockedAfterPermissions() {
        val i = granted().copy(pairingCodeValid = false)
        assertEquals(CompanionOnboardingModel.Step.PAIRING, m.currentStep(i))
        val s = m.steps(i)[1]
        assertTrue(s.blockedReason!!.contains("6 خانات"))
    }

    @Test
    fun unreachableServerBlocksPairing() {
        val i = granted().copy(serverReachable = false)
        assertEquals(CompanionOnboardingModel.Step.PAIRING, m.currentStep(i))
        val s = m.steps(i)[1]
        assertTrue(s.blockedReason!!.contains("غير مفتوح"))
    }

    @Test
    fun attachmentsScopeNeedsOwnerApproval() {
        val i = granted().copy(attachmentsScopeGranted = false)
        assertEquals(CompanionOnboardingModel.Step.SCOPES, m.currentStep(i))
        val s = m.steps(i)[2]
        assertTrue(s.blockedReason!!.contains("موافقة المالك"))
        assertTrue(s.blockedReason!!.contains("المرفقات"))
    }

    @Test
    fun notificationsScopeNeedsOwnerApproval() {
        val i = granted().copy(notificationsScopeGranted = false)
        val s = m.steps(i)[2]
        assertTrue(s.blockedReason!!.contains("الإشعارات"))
    }

    @Test
    fun scopesSkippableWhenNotWanted() {
        val i = granted().copy(wantsAttachments = false, wantsNotifications = false)
        assertTrue(m.canSkipScopes(i))
        // حتى لو النطاقات غير ممنوحة، لا تعطّل لأنها غير مطلوبة.
        val j = i.copy(attachmentsScopeGranted = false, notificationsScopeGranted = false)
        assertEquals(CompanionOnboardingModel.Step.DONE, m.currentStep(j))
    }

    @Test
    fun summaryCountsCorrectly() {
        val i = granted().copy(notificationPermissionGranted = false)
        val sum = m.summary(i)
        assertTrue(sum.contains("1/5"))
        assertTrue(sum.contains("الأذونات"))
    }

    @Test
    fun verifyStepRequiresPreviousCompletion() {
        // إقران سليم لكن دون نطاقات ممنوحة والمطلوبة → التحقق معطل.
        val i = granted().copy(attachmentsScopeGranted = false)
        val verify = m.steps(i)[3]
        assertTrue(!verify.completed)
        assertTrue(verify.blockedReason!!.contains("الخطوات السابقة"))
    }
}
