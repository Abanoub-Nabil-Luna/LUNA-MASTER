package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات مخطط ضغط المرفقات (نظام #21) — JVM خالص بلا صور حقيقية.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*AttachmentCompressionPlanner*"
 */
class AttachmentCompressionPlannerTest {

    private val planner = AttachmentCompressionPlanner()

    private fun image(width: Int, height: Int, mb: Double) =
        AttachmentCompressionPlanner.RawImage(width, height, (mb * 1024 * 1024).toLong())

    // ---------- إرسال كما هو ----------

    @Test
    fun smallImageStaysAsIs() {
        val p = planner.plan(image(800, 600, 1.0))
        assertTrue(p is AttachmentCompressionPlanner.Plan.AsIs)
        assertEquals(1L * 1024 * 1024, (p as AttachmentCompressionPlanner.Plan.AsIs).rawBytes)
    }

    @Test
    fun exactlyAtLimitIsAsIs() {
        val p = planner.plan(image(100, 100, 3.0))
        assertTrue(p is AttachmentCompressionPlanner.Plan.AsIs)
    }

    // ---------- إعادة الضغط ----------

    @Test
    fun oversizedImageGetsRecompressPlan() {
        // صورة 4000x3000 حجمها 6MB: تحتاج تقليصًا.
        val p = planner.plan(image(4000, 3000, 6.0))
        assertTrue(p is AttachmentCompressionPlanner.Plan.Recompress)
        val r = p as AttachmentCompressionPlanner.Plan.Recompress
        assertTrue(r.targetWidth <= 2048 && r.targetHeight <= 2048)
        assertTrue(r.quality in 1..100)
    }

    @Test
    fun planPreservesAspectRatio() {
        val p = planner.plan(image(3200, 1600, 5.0)) as AttachmentCompressionPlanner.Plan.Recompress
        // النسبة 2:1 تُحفظ تقريبًا في الأبعاد المستهدفة.
        assertTrue(Math.abs((p.targetWidth.toDouble() / p.targetHeight) - 2.0) < 0.05)
    }

    @Test
    fun higherQualityPreferredWhenItFits() {
        // صورة أكبر بقليل من الحد: أول خطة (أعلى جودة) قد تكفي.
        val p = planner.plan(image(2200, 2200, 3.5))
        val r = p as AttachmentCompressionPlanner.Plan.Recompress
        assertTrue("أول خطة ناجحة يجب أن تكون أعلى جودة مجدية", r.quality >= 65)
    }

    @Test
    fun hopelessImageFallsBackToLastRung() {
        // 16MP بحجم 300MB (نسبة بايت/بكسل مستحيلة عمليًا): لا تقدير ينجح
        // على أي درجة، فيسقط المخطط لأدنى سلم بعلامة -1 ليحكم الترميز الحقيقي.
        val p = planner.plan(image(4096, 4096, 300.0))
        val r = p as AttachmentCompressionPlanner.Plan.Recompress
        assertEquals(800, r.targetWidth)
        assertEquals(55, r.quality)
        assertEquals(-1L, r.estimatedBytes)
    }

    @Test
    fun fitsEstimateAgreesWithPlan() {
        val p1 = planner.plan(image(4000, 3000, 6.0))
        assertTrue(planner.fitsEstimate(p1))
        val p2 = planner.plan(image(4096, 4096, 300.0))
        assertFalse(planner.fitsEstimate(p2))
    }

    // ---------- تقدير base64 ----------

    @Test
    fun base64ExactForMultipleOfThree() {
        assertEquals(4L, planner.estimatedBase64Bytes(3))
        assertEquals(8L, planner.estimatedBase64Bytes(6))
    }

    @Test
    fun base64AddsPaddingBlock() {
        assertEquals(8L, planner.estimatedBase64Bytes(4))
        assertEquals(4L, planner.estimatedBase64Bytes(1))
    }

    @Test
    fun base64MatchesKnownValue() {
        // 3,000,000 بايت → 4,000,000 بالضبط.
        assertEquals(4_000_000L, planner.estimatedBase64Bytes(3_000_000L))
    }

    // ---------- حدود المدخلات ----------

    @Test
    fun rejectsZeroDimensions() {
        var threw = false
        try { image(0, 100, 1.0) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun rejectsNegativeBytes() {
        var threw = false
        try { image(100, 100, -1.0) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun configRejectsBadLadders() {
        val cases = listOf(
            { c: AttachmentCompressionPlanner.Config -> c.copy(maxRawBytes = 0) },
            { c: AttachmentCompressionPlanner.Config -> c.copy(dimensionLadder = emptyList()) },
            { c: AttachmentCompressionPlanner.Config -> c.copy(qualityLadder = listOf(0)) },
            { c: AttachmentCompressionPlanner.Config -> c.copy(qualityLadder = listOf(101)) },
            { c: AttachmentCompressionPlanner.Config -> c.copy(qualityShrink = 0.05) },
            { c: AttachmentCompressionPlanner.Config -> c.copy(baseOverheadBytes = -1) }
        )
        for (tweak in cases) {
            var threw = false
            try { AttachmentCompressionPlanner.Config().let(tweak) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض إعداد غير منطقي", threw)
        }
    }
}
