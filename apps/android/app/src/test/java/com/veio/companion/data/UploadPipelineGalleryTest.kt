package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات أنبوب الرفع والمعرض (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*AttachmentUploadPipeline*" --tests "*MediaGalleryModel*"
 */
class UploadPipelineGalleryTest {

    private fun intake(w: Int, h: Int, mb: Double, mime: String = "image/jpeg", name: String = "صورة") =
        AttachmentUploadPipeline.Intake(w, h, (mb * 1024 * 1024).toLong(), mime, name)

    // ---------- AttachmentUploadPipeline ----------

    @Test
    fun smallBatchGoesAsIs() {
        val pipeline = AttachmentUploadPipeline()
        val plan = pipeline.planBatch(listOf(intake(800, 600, 1.0)))
        assertTrue(plan.batchAllowed)
        assertEquals(1, plan.stages.size)
        assertEquals(AttachmentUploadPipeline.Action.SEND_AS_IS, plan.stages[0].action)
    }

    @Test
    fun oversizedGetsRecompressAction() {
        val pipeline = AttachmentUploadPipeline()
        val plan = pipeline.planBatch(listOf(intake(4000, 3000, 6.0)))
        assertEquals(AttachmentUploadPipeline.Action.RECOMPRESS, plan.stages[0].action)
        assertTrue(plan.batchAllowed)
    }

    @Test
    fun unsupportedMimeRejectedPerItem() {
        val pipeline = AttachmentUploadPipeline()
        val plan = pipeline.planBatch(listOf(intake(100, 100, 0.5, mime = "application/zip", name = "ملف")))
        assertFalse(plan.batchAllowed)
        assertEquals(1, plan.rejected.size)
        assertTrue(plan.rejected[0].contains("نوع غير مدعوم"))
    }

    @Test
    fun batchOverflowRejectedWholesale() {
        val pipeline = AttachmentUploadPipeline()
        val items = (1..5).map { intake(100, 100, 0.1, name = "ص" + it) }
        val plan = pipeline.planBatch(items)
        assertFalse(plan.batchAllowed)
        assertTrue(plan.rejected[0].contains("أقصى عدد"))
    }

    @Test
    fun emptyBatchRejected() {
        var threw = false
        try { AttachmentUploadPipeline().planBatch(emptyList()) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun badDimensionsGoesToRejected() {
        val pipeline = AttachmentUploadPipeline()
        val plan = pipeline.planBatch(listOf(intake(0, 100, 1.0, name = "معطوب")))
        assertFalse(plan.batchAllowed)
        assertEquals(1, plan.rejected.size)
    }

    @Test
    fun totalB64ReflectsStages() {
        val pipeline = AttachmentUploadPipeline()
        val plan = pipeline.planBatch(listOf(intake(800, 600, 1.0), intake(800, 600, 1.0)))
        val expected = plan.stages.sumOf { it.estimatedB64Bytes }
        assertEquals(expected, plan.totalEstimatedB64Bytes)
        assertTrue(plan.totalEstimatedB64Bytes > 0)
    }

    @Test
    fun maxTotalMatchesServerContract() {
        val pipeline = AttachmentUploadPipeline()
        assertEquals(4L * 4 * 1024 * 1024, pipeline.maxTotalB64())
    }

    @Test
    fun batchPartsUsesThrottle() {
        val pipeline = AttachmentUploadPipeline()
        val plan = pipeline.planBatch(listOf(intake(800, 600, 2.0), intake(800, 600, 2.0)))
        val settings = CompanionSettingsModel.defaults().withLowDataMode(true)
        val parts = pipeline.batchParts(plan, BatteryAwareThrottle(), SyncScheduler.BatteryState.HEALTHY, settings)
        // الدفعة ~5.3MB base64 في وضع بيانات منخفضة (128KB جزء) → أجزاء كثيرة.
        assertTrue(parts > 20)
    }

    @Test
    fun batchPartsRejectsDeniedBatch() {
        val pipeline = AttachmentUploadPipeline()
        val plan = pipeline.planBatch(listOf(intake(100, 100, 0.5, mime = "application/zip")))
        var threw = false
        try {
            pipeline.batchParts(plan, BatteryAwareThrottle(), SyncScheduler.BatteryState.HEALTHY, CompanionSettingsModel.defaults())
        } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    // ---------- MediaGalleryModel ----------

    private fun row(id: String, mime: String = "image/jpeg", size: Long = 100, name: String = "ن") =
        mapOf("id" to id, "mime" to mime, "size" to size, "name" to name)

    @Test
    fun ingestAcceptsWellFormedRows() {
        val gallery = MediaGalleryModel()
        val id1 = "a".repeat(32)
        val id2 = "b".repeat(32)
        val accepted = gallery.ingest(listOf(row(id1), row(id2, size = 250)), 1000L)
        assertEquals(2, accepted)
        assertEquals(2, gallery.count())
        assertEquals(350L, gallery.totalBytes())
    }

    @Test
    fun ingestSkipsGarbageRows() {
        val gallery = MediaGalleryModel()
        val accepted = gallery.ingest(
            listOf(
                row("short-id"),                    // معرف قصير
                row("G".repeat(32)),                // معرف غير hex
                row("c".repeat(32), mime = "application/zip"), // نوع غير مدعوم
                row("d".repeat(32), size = 0),      // حجم غير موجب
                mapOf("id" to ("e".repeat(32))),    // نقص حقول
                row("f".repeat(32), size = 10)      // سليم
            ),
            0L
        )
        assertEquals(1, accepted)
    }

    @Test
    fun pageSortedNewestFirst() {
        val gallery = MediaGalleryModel()
        gallery.ingest(listOf(row("a".repeat(32))), 100)
        gallery.ingest(listOf(row("b".repeat(32))), 300)
        gallery.ingest(listOf(row("c".repeat(32))), 200)
        val page = gallery.page(0)
        assertEquals(listOf("b".repeat(32), "c".repeat(32), "a".repeat(32)), page.map { it.id })
    }

    @Test
    fun pageSizeAndPaging() {
        val tiny = MediaGalleryModel(pageCapacity = 2)
        val rows = (1..5).map { row(String(CharArray(32) { 'a' }) + it.toString().padStart(32, '0')) }
        // معرفات 32 hex: نبنيها صراحة.
        val valid = (0 until 5).map { idx -> row(String(CharArray(32) { if (it == 0) ('a' + idx) else 'a' })) }
        tiny.ingest(valid, 0L)
        assertEquals(2, tiny.page(0).size)
        assertEquals(2, tiny.page(1).size)
        assertEquals(1, tiny.page(2).size)
        assertEquals(0, tiny.page(3).size)
    }

    @Test
    fun mimeFilterPages() {
        val gallery = MediaGalleryModel()
        gallery.ingest(
            listOf(
                row("a".repeat(32), mime = "image/jpeg"),
                row("b".repeat(32), mime = "application/pdf"),
                row("c".repeat(32), mime = "image/png")
            ),
            0L
        )
        assertEquals(1, gallery.count("application/pdf"))
        assertEquals("ب".repeat(0) + "b".repeat(32), gallery.page(0, "application/pdf")[0].id)
    }

    @Test
    fun negativePageRejected() {
        var threw = false
        try { MediaGalleryModel().page(-1) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun maxItemsEvictsOldest() {
        val tiny = MediaGalleryModel(maxItems = 5, pageCapacity = 5)
        repeat(7) { idx -> tiny.ingest(listOf(row(String(CharArray(32) { if (it == 0) ('a' + idx) else '0' }))), idx.toLong()) }
        assertEquals(5, tiny.count())
    }

    @Test
    fun emptyNameDefaults() {
        val gallery = MediaGalleryModel()
        gallery.ingest(listOf(row("a".repeat(32), name = "  ")), 0L)
        assertEquals("مرفق", gallery.page(0)[0].displayName)
    }

    @Test
    fun clearResets() {
        val gallery = MediaGalleryModel()
        gallery.ingest(listOf(row("a".repeat(32))), 0)
        gallery.clear()
        assertEquals(0, gallery.count())
    }

    @Test
    fun configBoundsEnforced() {
        for (bad in listOf(4, 101)) {
            var threw = false
            try { MediaGalleryModel(pageCapacity = bad) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض صفحة " + bad, threw)
        }
    }
}
