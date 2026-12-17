package com.veio.companion.data

/**
 * أنبوب رفع المرفقات المتكامل (نظام #21).
 *
 * يربط مراحل الرحلة في مصفوفة قرارات واحدة قابلة للفحص:
 * اختيار (AttachmentPickerModel) → ضغط (AttachmentCompressionPlanner) →
 * بناء (UploadPayloadBuilder) → طابور (UploadQueue) → إرسال عبر العميل.
 * لا يحمل بايتات: يدير "خططًا" وأحجامًا وحالات، ويمنع تجاوز حد الرسالة
 * (4 مرفقات × حدود الخادم) قبل أي I/O.
 *
 * سقف الدفعة: مجموع base64 المتوقع لكل المرفقات ≤ 4×MAX_IMAGE_B64، ومجموع
 * الخام ≤ 4×3MB — مطابقة لحدود loky_link.py (MAX_BODY_ATTACHMENTS=20MB).
 */
class AttachmentUploadPipeline(
    private val planner: AttachmentCompressionPlanner = AttachmentCompressionPlanner(),
    private val builder: UploadPayloadBuilder = UploadPayloadBuilder()
) {
    /** مرفق مقدم للأنبوب: مواصفات خام (بلا بايتات). */
    data class Intake(
        val width: Int,
        val height: Int,
        val rawBytes: Long,
        val mime: String,
        val displayName: String
    )

    /** نتيجة مرحلة التخطيط لمرفق واحد. */
    data class StagePlan(
        val displayName: String,
        val action: Action,
        val estimatedRawBytes: Long,
        val estimatedB64Bytes: Long
    )

    enum class Action { SEND_AS_IS, RECOMPRESS, REJECT }

    companion object {
        const val MAX_BATCH_BODY_BYTES: Long = 20L * 1024L * 1024L
    }

    /** نتيجة تخطيط الدفعة كاملة. */
    data class BatchPlan(
        val stages: List<StagePlan>,
        val rejected: List<String>,
        val totalEstimatedB64Bytes: Long,
        val batchAllowed: Boolean
    )

    /** تخطيط دفعة كاملة: كل مرفق يُقيَّم ثم يُحسب المجموع. */
    fun planBatch(items: List<Intake>): BatchPlan {
        require(items.isNotEmpty()) { "لا توجد مرفقات في الدفعة." }
        if (items.size > builder.config.maxImages) {
            return BatchPlan(emptyList(), listOf("أقصى عدد مرفقات " + builder.config.maxImages), 0L, false)
        }
        val stages = ArrayList<StagePlan>()
        val rejected = ArrayList<String>()
        var totalB64 = 0L
        for (item in items) {
            try {
                val mimeClean = item.mime.trim().lowercase()
                if (mimeClean !in builder.config.imageMimes) {
                    rejected.add(item.displayName + ": نوع غير مدعوم")
                    continue
                }
                val plan = planner.plan(AttachmentCompressionPlanner.RawImage(item.width, item.height, item.rawBytes))
                val (action, rawEstimate) = when (plan) {
                    is AttachmentCompressionPlanner.Plan.AsIs ->
                        Action.SEND_AS_IS to plan.rawBytes
                    is AttachmentCompressionPlanner.Plan.Recompress ->
                        Action.RECOMPRESS to plan.estimatedBytes
                }
                val b64Estimate = planner.estimatedBase64Bytes(rawEstimate.coerceAtLeast(1))
                stages.add(StagePlan(item.displayName, action, rawEstimate, b64Estimate))
                totalB64 += b64Estimate
            } catch (error: IllegalArgumentException) {
                rejected.add(item.displayName + ": " + (error.message ?: "مدخلات غير صالحة"))
            }
        }
        val batchAllowed = rejected.isEmpty() && totalB64 <= maxTotalB64()
        return BatchPlan(stages, rejected, totalB64, batchAllowed)
    }

    /** السقف المسموح لدفعة كاملة (base64): 4 صور × 4MB مطابق الخادم. */
    fun maxTotalB64(): Long = builder.config.maxImages * builder.config.maxImageB64Bytes

    /** هل الدفعة تكفي لطلب واحد أم تحتاج تقسيمًا حسب الخنق؟ */
    fun batchParts(plan: BatchPlan, throttle: BatteryAwareThrottle, battery: SyncScheduler.BatteryState, settings: CompanionSettingsModel): Int {
        require(plan.batchAllowed) { "الدفعة مرفوضة أصلًا." }
        return throttle.partsFor(plan.totalEstimatedB64Bytes, battery, settings)
    }
}
