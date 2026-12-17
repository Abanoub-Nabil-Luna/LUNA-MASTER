package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class AttachmentThumbnailPlannerTest {

    private val p = AttachmentThumbnailPlanner()

    @Test
    fun smallImageNoScale() {
        val plan = p.plan(100, 80, AttachmentThumbnailPlanner.ThumbSize.MEDIUM)
        assertEquals(100, plan.widthPx)
        assertEquals(80, plan.heightPx)
        assertTrue(!plan.needsScale)
        assertTrue(p.sufficientForGrid(plan))
    }

    @Test
    fun landscapeScalesByWidth() {
        val plan = p.plan(1600, 800, AttachmentThumbnailPlanner.ThumbSize.MEDIUM)
        assertEquals(320, plan.widthPx)
        assertEquals(160, plan.heightPx)
        assertTrue(plan.needsScale)
    }

    @Test
    fun portraitScalesByHeight() {
        val plan = p.plan(800, 1600, AttachmentThumbnailPlanner.ThumbSize.MEDIUM)
        assertEquals(160, plan.widthPx)
        assertEquals(320, plan.heightPx)
    }

    @Test
    fun exactTargetKeepsAsIs() {
        val plan = p.plan(320, 320, AttachmentThumbnailPlanner.ThumbSize.MEDIUM)
        assertTrue(!plan.needsScale)
        assertEquals(320, plan.widthPx)
    }

    @Test
    fun tinyTargetStillPositive() {
        val plan = p.plan(1, 10000, AttachmentThumbnailPlanner.ThumbSize.SMALL)
        assertTrue(plan.widthPx >= 1)
        assertTrue(plan.heightPx >= 1)
    }

    @Test
    fun memoryEstimateIsArgb() {
        val plan = p.plan(100, 100, AttachmentThumbnailPlanner.ThumbSize.SMALL)
        assertEquals(100L * 100 * 4, p.estimatedBytes(plan))
    }

    @Test
    fun describeMentionsScale() {
        val s = p.describe(p.plan(1600, 800, AttachmentThumbnailPlanner.ThumbSize.MEDIUM))
        assertTrue(s.contains("مصغر"))
        val n = p.describe(p.plan(50, 50, AttachmentThumbnailPlanner.ThumbSize.SMALL))
        assertTrue(n.contains("الأصل"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun zeroWidthRejected() {
        p.plan(0, 100, AttachmentThumbnailPlanner.ThumbSize.MEDIUM)
    }

    @Test
    fun sizeTargetsFixed() {
        assertEquals(120, p.targetPx(AttachmentThumbnailPlanner.ThumbSize.SMALL))
        assertEquals(320, p.targetPx(AttachmentThumbnailPlanner.ThumbSize.MEDIUM))
        assertEquals(640, p.targetPx(AttachmentThumbnailPlanner.ThumbSize.LARGE))
    }
}

class CompanionPrivacyRedactorTest {

    private val r = CompanionPrivacyRedactor()

    @Test
    fun phoneRedacted() {
        val out = r.redact("اتصل بي على 0551234567 اليوم")
        assertTrue(out.hits >= 1)
        assertTrue(!out.redacted.contains("0551234567"))
        assertTrue(out.redacted.contains("•"))
    }

    @Test
    fun emailRedacted() {
        val out = r.redact("راسلني على someone@example.com فيسع")
        assertTrue(!out.redacted.contains("someone@example.com"))
        assertTrue(out.hits >= 1)
    }

    @Test
    fun cardNumberRedacted() {
        val out = r.redact("بطاقتي 4111 1111 1111 1111 شكرا")
        assertTrue(!out.redacted.contains("4111"))
        assertTrue(out.hits >= 1)
    }

    @Test
    fun apiKeyRedacted() {
        val out = r.redact("المفتاح sk-live_abcdef1234567890 انتبه")
        assertTrue(!out.redacted.contains("abcdef1234567890"))
    }

    @Test
    fun ibanRedacted() {
        val out = r.redact("الآيبان SA0380000000608010167519")
        assertTrue(!out.redacted.contains("SA0380000000608010167519"))
    }

    @Test
    fun otpNearKeywordRedacted() {
        val out = r.redact("رمز التحقق 483920 صالح لخمس دقائق")
        assertTrue(!out.redacted.contains("483920"))
    }

    @Test
    fun plainNumbersNotFlagged() {
        val out = r.redact("عندي 3 تفاحات و5 برتقالات")
        assertEquals(0, out.hits)
        assertEquals(out.original, out.redacted)
    }

    @Test
    fun safeForSharingEqualsRedacted() {
        val s = r.safeForSharing("أرسل إلى test@mail.com")
        assertTrue(!s.contains("test@mail.com"))
    }

    @Test
    fun redactLinesPreservesCount() {
        val lines = listOf("سطر عادي", "هاتف 0501234567", "سطر آخر")
        val out = r.redactLines(lines)
        assertEquals(3, out.size)
        assertTrue(!out[1].contains("0501234567"))
    }

    @Test
    fun sensitivityCountMatchesHits() {
        assertEquals(0, r.sensitivityCount("نص نظيف تماما"))
        assertTrue(r.sensitivityCount("me@x.com و 0501234567") >= 2)
    }

    @Test
    fun originalAlwaysPreserved() {
        val text = "هاتف 0551234567"
        val out = r.redact(text)
        assertEquals(text, out.original)
    }
}
