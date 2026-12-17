package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentStorageQuotaClientTest {

    private val q = AttachmentStorageQuotaClient(totalQuotaBytes = 100L * 1024 * 1024)

    @Test
    fun admitWhenSpaceLeft() {
        val u = AttachmentStorageQuotaClient.Usage(pendingUploadsBytes = 10L * 1024 * 1024)
        val a = q.admit(u, 5L * 1024 * 1024)
        assertTrue(a.allowed)
        assertTrue(a.reason.contains("كافية"))
    }

    @Test
    fun rejectWhenFull() {
        val u = AttachmentStorageQuotaClient.Usage(pendingUploadsBytes = 99L * 1024 * 1024)
        val a = q.admit(u, 5L * 1024 * 1024)
        assertFalse(a.allowed)
        assertTrue(a.reason.contains("ممتلئة"))
        assertTrue(a.reason.contains("نظّف"))
    }

    @Test
    fun rejectNonPositive() {
        val a = q.admit(AttachmentStorageQuotaClient.Usage(), 0)
        assertFalse(a.allowed)
        assertTrue(a.reason.contains("غير صالح"))
        assertFalse(q.admit(AttachmentStorageQuotaClient.Usage(), -3).allowed)
    }

    @Test
    fun cleanupSuggestsBiggestCategory() {
        assertEquals("لا شيء للتنظيف",
            q.suggestCleanup(AttachmentStorageQuotaClient.Usage()))
        assertTrue(q.suggestCleanup(AttachmentStorageQuotaClient.Usage(pendingUploadsBytes = 5))
            .contains("الطابور"))
        assertTrue(q.suggestCleanup(AttachmentStorageQuotaClient.Usage(previewsBytes = 5))
            .contains("المعاينات"))
        assertTrue(q.suggestCleanup(AttachmentStorageQuotaClient.Usage(draftsBytes = 5))
            .contains("المسودات"))
    }

    @Test
    fun warnAt75Percent() {
        assertFalse(q.shouldWarn(AttachmentStorageQuotaClient.Usage(pendingUploadsBytes = 70L * 1024 * 1024)))
        assertTrue(q.shouldWarn(AttachmentStorageQuotaClient.Usage(pendingUploadsBytes = 80L * 1024 * 1024)))
    }

    @Test
    fun lineShowsPercent() {
        val l = q.line(AttachmentStorageQuotaClient.Usage(pendingUploadsBytes = 50L * 1024 * 1024))
        assertTrue(l.contains("50%"))
    }
}

class UploadReschedulePolicyTest {

    private val p = UploadReschedulePolicy()

    @Test
    fun firstFailureWithBackNetworkRetriesNow() {
        val d = p.afterFailure(1, networkBack = true)
        assertEquals(UploadReschedulePolicy.Action.RETRY_NOW, d.action)
        assertEquals(0, d.delayMs)
    }

    @Test
    fun secondFailureDoublesDelay() {
        val d = p.afterFailure(2, networkBack = false)
        assertEquals(UploadReschedulePolicy.Action.RETRY_LATER, d.action)
        assertEquals(60_000L, d.delayMs)
        assertTrue(d.reason.contains("دقيقة"))
    }

    @Test
    fun delayCapped() {
        assertEquals(30 * 60_000L, p.computeDelay(20))
    }

    @Test
    fun giveUpAtMaxAttempts() {
        val d = p.afterFailure(p.maxAttempts, networkBack = false)
        assertEquals(UploadReschedulePolicy.Action.GIVE_UP, d.action)
        assertTrue(d.reason.contains("استُنفدت"))
        assertTrue(d.reason.contains("المراجعة اليدوية"))
    }

    @Test
    fun successResets() {
        val d = p.afterSuccess()
        assertEquals(UploadReschedulePolicy.Action.RETRY_NOW, d.action)
        assertTrue(d.reason.contains("صفّر"))
    }

    @Test
    fun humanizeUnits() {
        assertEquals("30 ثانية", p.humanize(30_000))
        assertEquals("5 دقيقة", p.humanize(5 * 60_000))
        assertEquals("2 ساعة", p.humanize(2 * 3_600_000))
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidBaseRejected() {
        UploadReschedulePolicy(baseDelayMs = 0)
    }

    @Test(expected = IllegalArgumentException::class)
    fun capBelowBaseRejected() {
        UploadReschedulePolicy(baseDelayMs = 100, maxDelayMs = 50)
    }
}
